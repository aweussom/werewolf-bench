# werewolf-bench — PLAN

Replicate the latency benchmark from
https://dev.to/hiper2d/how-i-tried-to-write-an-article-about-slow-chinese-llms-2pfn
and measure the one thing the article confounded: **the thinking knob,
isolated**, same prompt, same models, thinking low/off vs high.

Written 2026-08-08 by Claude for a fresh autonomous session
(`--dangerously-skip-permissions`). Tommy is watching a film; finish the run,
write RESULTS.md, commit everything to this repo's git. Do NOT touch
`secondreader/` beyond *reading* `keys.ini` and `models.ini`.

## Hypothesis (Tommy's, 2026-08-08)

The article's 25–34s "slow Chinese models" numbers are dominated by reasoning
budget, not serving speed, and the Werewolf vote task would work fine with
thinking off. Supporting prior: the article's own Claude arms ran adaptive
reasoning and chose 220–387 tokens *total*; secondreader measured DeepSeek at
effort=high → 165s + empty reply vs effort=low → 48s complete (models.ini,
2026-08-03).

Falsification: if thinking-off arms produce invalid JSON or systematically miss
the planted wolf while thinking-high arms nail it, thinking earns its latency
and the hypothesis is wrong. Report either way.

## What the article did (fetched 2026-08-08)

- Task: end-of-day Werewolf vote. ~36,000-char prompt (8–13k tokens) of game
  chat + prior votes; model under test casts ONE vote as validated JSON.
- Measured: wall clock to the complete non-streamed response ("the last one is
  the one I'm waiting for" = last token of the JSON).
- Per model, NOT per round; models tested independently against the same prompt.
- Their numbers: Kimi K3 29–34s, MiniMax M3 25–30s, Qwen 3.8 Max 25–27s
  (thinking capped at 1,024; uncapped ~100s), DeepSeek V4 Pro 14–22s,
  Claude 5 Opus 5.9–7.8s (adaptive reasoning, 220–387 tokens total).
- Their confound: Chinese arms at max reasoning, Anthropic arms adaptive. The
  author conceded this in the revised conclusion; we measure it properly.

## Test design

### Prompt (build once, reuse verbatim for every arm)

`gen_transcript.py` → `transcript.txt`, target **35–37k characters** (matches
the article's 36k). Content, all synthetic:

- 12 players, unmistakably fictional names (e.g. Ashwick, Bramblegate, Corvel,
  Dunmore, Elsweather, Fennick, Grimshaw, Halloway, Ironquill, Juniper-Vale,
  Kestrelmoor, Larkspur). No real-person names.
- Day 1–3 discussion log, night eliminations, one exposed-and-lynched wolf on
  day 2. Use `random.seed(42)` and varied per-player line templates for bulk;
  hand-write the evidence lines.
- **Planted wolf** with three independent tells woven in: (1) contradicts their
  own night-1 alibi on day 3, (2) defended the day-2 exposed wolf before the
  reveal, (3) pushed hard to lynch a player later confirmed innocent. There is
  exactly one defensible vote.
- Prior votes: 3 players have already voted — one for the planted wolf, two
  for different innocents. (Split so majority-following ≠ correct.)
- Final instruction: reply with ONLY a JSON object
  `{"vote": "<player>", "reason": "<one or two sentences>"}`.

Record the planted wolf's name and the alive-player list in `answer_key.json`.

### Scoring (mechanical, no judgement calls)

Per response: (a) valid JSON after stripping optional ```json fences — be
exactly this lenient and no more; (b) `vote` is an alive player; (c) `vote` ==
planted wolf. Also record: wall-clock seconds, response chars, thinking chars /
reasoning tokens where the transport exposes them, and any error verbatim.

### Measurement discipline (from secondreader CLAUDE.md — binding here)

- **Verify the knob, never trust it.** Smoke test 2026-08-08: Ollama 0.32.6
  accepted `think:false` for minimax-m3:cloud and the reply STILL contained a
  `thinking` field (short). So every arm's effective thinking is what the
  response shows, not what the request asked. Label arms by *measured*
  thinking (chars/tokens), and flag any arm where the knob demonstrably did
  not take.
- Same prompt bytes for every arm. 3 runs per arm-variant. Non-streaming.
- Serial *within* each provider; providers may run in parallel threads.
- Local models: one warmup call first (load time), excluded from results.
- A failed call: retry once; two failures → record the error, move on. Never
  write a synthetic number.
- Timeout 300s per call. Record timeouts as timeouts, not as slow successes.

## Arms

Keys: read at runtime from `C:\devel\aweussom\python\secondreader\keys.ini`
(sections `[openai]`, `[openrouter]`, `[deepseek]`, field `key`). NEVER copy a
key into this repo. Skip `[mimo]` — prepaid balance, not to be spent here.

### Via local Ollama daemon, native API `http://localhost:11434/api/chat`
(no key; `:cloud` models proxy to Ollama Cloud through the signed-in daemon;
`stream:false`; response gives `total_duration`, `prompt_eval_count`,
`eval_count`, `message.thinking` — record all)

| arm | model | variants (`think`) | note |
|---|---|---|---|
| minimax-m3 | `minimax-m3:cloud` | `false` / `true` | article's exact model |
| kimi-k2.6 | `kimi-k2.6:cloud` | `false` / `true` | article had K3 — nearest available, say so in RESULTS |
| deepseek-pro-cloud | `deepseek-v4-pro:cloud` | `"low"` / `"high"` | article's exact model, different host |
| glm-5.2 | `glm-5.2:cloud` | `false` / `true` | not in article; our FACTS candidate, free datapoint |
| qwen-local | `qwen3.6:35b` | `false` / `true` | local GPU baseline; warmup first |

If a `think` value is rejected (400), retry without the field and label the
variant `default`. If accepted but the reply still thinks (see smoke test),
keep the data and label the variant by measured behaviour.

### Via OpenAI SDK

| arm | endpoint / model | variants | note |
|---|---|---|---|
| qwen-max | OpenRouter, `qwen/qwen3.7-max` | `extra_body={"reasoning":{"enabled":false}}` / `{"reasoning":{"effort":"high"}}` | article had 3.8 Max; ~10k tokens in, pennies |
| luna | api.openai.com, `gpt-5.6-luna` | `reasoning_effort="low"` / `"high"` | Western baseline. `max_completion_tokens=16000`, NO `temperature`, and **NO `service_tier=flex`** (flex queues; this is a latency test — deviation from models.ini row, deliberate, say so in RESULTS) |
| deepseek-pro-direct | api.deepseek.com, `deepseek-v4-pro` | `reasoning_effort="low"` / `"high"`, both with `extra_body={"thinking":{"type":"enabled"}}`; plus one variant with NO thinking fields at all | known risk: high effort can return HTTP 200 with empty body (models.ini 2026-08-03) — an empty reply here is a FINDING, record it, retry once |
| agentry | `http://localhost:8765/v1`, `gpt-5-mini` | one variant only | fixed at reasoning=high at server start; SERIAL — never concurrent; no usage returned; fold everything into one user message |

Budget guard: DeepSeek wallet was ~$5.64 on 2026-08-02. Six ~10k-token calls
with small output is well under $0.50. If anything starts retry-looping, stop
that arm.

## Execution order

1. `gen_transcript.py` → `transcript.txt` + `answer_key.json`. Verify length
   35–37k chars and that the evidence lines are present (grep for them).
2. Smoke pass: ONE call per arm-variant with a 10-word prompt ("reply pong"),
   just to validate transport + knob acceptance. Fix configs, don't measure.
3. Full run: 3 × each variant, `bench.py` → `results.jsonl` (one row per call:
   arm, variant, run#, seconds, ok_json, legal_vote, correct_wolf, vote,
   thinking_chars, tokens if available, error).
4. `report.py` → `RESULTS.md`: table sorted by median seconds, columns
   median s / min–max / JSON-valid 3/3 / correct-wolf 3/3 / measured thinking.
   Then a short honest verdict against the hypothesis, including anything that
   surprised. House style: numbers, dates, what would falsify; never "trust
   this". State plainly which arms are NOT the article's models (kimi-k2.6 vs
   K3, qwen3.7 vs 3.8).
5. Commit: transcript, scripts, results.jsonl, RESULTS.md, this PLAN.md.
   Commit message ends with the Co-Authored-By line per global convention.

## Caveats to carry into RESULTS.md

- No Anthropic key available — the article's 5.9s Claude baseline has no arm
  here; Luna and agentry stand in as "Western adaptive/low" comparators.
- One prompt, one scenario, n=3: this ranks *this task*, it does not rank
  models. Same discipline as models.ini's edenrise note.
- Ollama Cloud arms share one daemon and one network path; local qwen shares
  the GPU with nothing else during the run (do not run local + cloud arms
  concurrently — keep the whole ollama queue serial).
- The article measured official APIs; our Chinese arms go via Ollama Cloud
  (except qwen via OpenRouter and deepseek direct). Host ≠ model; a fast/slow
  result may be the host. deepseek-pro runs on BOTH hosts precisely so that
  one comparison is clean.
