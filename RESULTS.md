# RESULTS — werewolf-bench

Run 2026-08-08, evening. One prompt (`transcript.txt`, 36,281 chars, ~8.9k
tokens by every backend's own count), 3 runs per variant, all non-streamed,
timeout 300s, wall clock measured around the HTTP call. First pass: 20
arm-variants, 60 calls. Addendum later the same evening, same prompt bytes:
gpt-5-mini direct and gpt-5.6-terra (replacing the agentry relay arm as the
Western comparators) and claude-opus-5 via OpenRouter — 7 more variants, 21
calls, 81 total. Probe 2026-08-09, prompted by the article author's
question about `{type:'adaptive'}`: 3 more claude variants sending
Anthropic-native thinking fields through OpenRouter, 9 calls, 90 total.
K3 probe, also 2026-08-09: Moonshot documents K3 thinking as always-on
with a low/high/max effort knob (default max) and no think parameter, so
the original boolean arms were mislabeled — 8 more variants (Ollama string
levels + OpenRouter as a second provider), 24 calls, 114 total.
Anthropic-direct probe, 2026-08-09 (key added): claude-opus-5 through its
own API on five thinking configs, plus claude-haiku-4-5 (the article's
second Claude arm) at default and old-style forced thinking — 24 more
calls, 138 total. Addendum rows in results.jsonl store the raw reply text;
the first 60 do not (see TODONT.md). Providers ran in parallel threads;
everything through the local Ollama daemon (cloud and local alike) ran
strictly serial. Scoring was mechanical: valid JSON (lenient only about
```json fences), vote is an alive player, vote is the planted wolf
(Grimshaw). Zero timeouts, zero errors, zero empty replies.

## The table

Sorted by median wall-clock seconds. "thinking" is the *measured* median
thinking chars in the response — never what the request asked for.

| arm | variant | median s | min–max s | JSON | wolf | thinking (med chars) | reasoning tok (med) |
|---|---|---:|---:|---|---|---:|---:|
| qwen-local | off | 0.6 | 0.6–2.0 | 3/3 | 3/3 | 0 | – |
| luna | low | 1.8 | 1.5–2.5 | 3/3 | 3/3 | 0 | 27 |
| glm-5.2 | off | 1.9 | 1.6–3.2 | 3/3 | 3/3 | 0 | – |
| qwen-max | off | 2.2 | 2.0–2.9 | 3/3 | 3/3 | 0 | 0 |
| kimi-k3 | off | 2.2 | 1.9–2.8 | 3/3 | 3/3 | 0 | – |
| haiku-4.5-direct | default | 2.4 | 2.3–2.8 | 6/6 | 6/6 | 0 | – |
| luna | high | 2.5 | 2.2–4.0 | 3/3 | 3/3 | 0 | 134 |
| kimi-k2.6 | off | 2.9 | 1.6–10.1 | 2/3 | 2/3 | 0 | – |
| kimi-k3-probe | think-low | 3.0 | 2.7–3.0 | 3/3 | 3/3 | 178 | – |
| kimi-k3-or | low | 3.2 | 3.0–9.1 | 3/3 | 3/3 | 175 | 44 |
| terra | low | 3.2 | 3.0–4.1 | 3/3 | 3/3 | 0 | 112 |
| terra | high | 3.5 | 3.3–4.5 | 3/3 | 3/3 | 0 | 158 |
| opus-5-direct | adaptive-low | 4.1 | 3.6–5.1 | 3/3 | 3/3 | 0 | – |
| opus-5-direct | default | 4.8 | 4.3–4.8 | 3/3 | 3/3 | 0 | – |
| opus-5-direct | adaptive | 4.9 | 4.6–5.8 | 3/3 | 3/3 | 0 | – |
| opus-5-direct | disabled | 4.9 | 4.8–5.3 | 3/3 | 3/3 | 0 | – |
| claude-opus-5 | off | 4.9 | 4.5–5.1 | 3/3 | 3/3 | 0 | 0 |
| opus-5-direct | adaptive-high | 5.1 | 5.0–6.1 | 3/3 | 3/3 | 0 | – |
| claude-opus-5 | default | 5.1 | 5.1–6.0 | 3/3 | 3/3 | 0 | 0 |
| claude-opus-5-native | adaptive* | 5.1 | 4.6–16.2 | 3/3 | 3/3 | 0 | 0 |
| gpt5-mini | low | 5.3 | 4.7–6.4 | 3/3 | 3/3 | 0 (not exposed) | 256 |
| claude-opus-5 | high* | 5.3 | 4.1–6.8 | 3/3 | 3/3 | 0 | 0 |
| claude-opus-5-native | budget-8k* | 5.4 | 5.2–5.6 | 3/3 | 3/3 | 0 | 0 |
| claude-opus-5-native | enabled-8k* | 5.6 | 4.2–8.6 | 3/3 | 3/3 | 0 | 0 |
| kimi-k3-or | max-native | 9.8 | 7.3–27.3 | 3/3 | 3/3 | 4,111 | 1,046 |
| glm-5.2 | on | 10.1 | 8.8–12.2 | 3/3 | 3/3 | 3,556 | – |
| minimax-m3 | off* | 10.3 | 7.3–18.3 | 3/3 | 3/3 | 4,904 | – |
| qwen-local | on | 10.4 | 8.3–11.2 | 3/3 | 3/3 | 9,107 | – |
| kimi-k3-probe | think-high | 10.6 | 9.0–44.8 | 3/3 | 3/3 | 2,591 | – |
| minimax-m3 | on | 14.7 | 7.8–15.9 | 3/3 | 3/3 | 10,096 | – |
| kimi-k3-or | high | 16.4 | 6.6–33.8 | 3/3 | 3/3 | 5,485 | 1,377 |
| kimi-k3-or | default | 17.8 | 7.8–23.0 | 3/3 | 3/3 | 7,078 | 1,795 |
| haiku-4.5-direct | enabled-8k | 18.3 | 14.4–22.2 | 3/3 | 3/3 | 2,743 | – |
| deepseek-pro-cloud | high* | 19.0 | 12.5–21.6 | 3/3 | 3/3 | 9,594 | – |
| kimi-k3-probe | default | 19.4 | 17.6–48.0 | 3/3 | 3/3 | 5,481 | – |
| qwen-max | high | 21.2 | 15.9–22.6 | 3/3 | 3/3 | 4,363 | 1,192 |
| kimi-k3-probe | think-max | 22.1 | 21.1–40.3 | 3/3 | 3/3 | 5,900 | – |
| kimi-k3 | on | 23.6 | 19.8–44.7 | 3/3 | 3/3 | 5,324 | – |
| deepseek-pro-cloud | low* | 25.6 | 22.3–35.8 | 3/3 | 3/3 | 16,141 | – |
| agentry | server-high | 38.0 | 37.8–50.5 | 3/3 | 3/3 | 0 (not exposed) | – |
| kimi-k2.6 | on | 50.8 | 20.0–57.7 | 3/3 | 3/3 | 26,240 | – |
| deepseek-pro-direct | none* | 54.8 | 52.3–57.7 | 3/3 | 3/3 | 12,748 | 3,182 |
| gpt5-mini | high | 84.9 | 59.4–100.6 | 3/3 | 3/3 | 0 (not exposed) | 5,376 |
| deepseek-pro-direct | high* | 88.9 | 56.8–99.7 | 3/3 | 3/3 | 20,538 | 5,077 |
| deepseek-pro-direct | low* | 97.5 | 95.1–149.9 | 3/3 | 3/3 | 20,521 | 5,040 |

Arms marked `*` are ones where the thinking knob demonstrably did not do
what it was asked — see "The knobs lie" below.

## Verdict on the hypothesis

**Supported, and by more than expected.** The hypothesis (PLAN.md,
2026-08-08): the article's 25–34s "slow Chinese models" numbers are
dominated by reasoning budget, not serving speed, and the vote task works
fine with thinking off.

- **Every arm found the wolf.** 80/81 runs (59/60 first pass, 21/21
  addendum) produced valid JSON naming Grimshaw — including every
  genuinely-thinking-free run, 0.6s (local qwen) to 5.3s (claude/high,
  0 reasoning tokens). Thinking bought *zero* additional accuracy on this
  task; there was no accuracy left to buy.
- **The falsification criterion was not met.** It would have required
  thinking-off arms to produce invalid JSON or miss the wolf
  *systematically*. The single failure in 81: kimi-k2.6/off run 2 ignored
  the JSON-only instruction and wrote 3,882 chars of prose analysis. (The
  running session observed that the prose also fingered Grimshaw, but
  bench.py stores only response_chars, not the text — that observation is
  no longer verifiable and should be read accordingly.) 1 format miss in
  30 non-thinking runs is a real but non-systematic cost; k3 went 3/3.
- **The article's numbers reproduce only with thinking on.** Same models,
  thinking on vs off, against the article's reported latencies:
  - kimi-k3 (article's exact K3 model): **23.6s on / 2.2s off** — article
    said 29–34s. The 2026-08-09 probe sharpened this: Moonshot's actual
    knob is `reasoning_effort` low/high/max (default max, no off switch),
    and at default/max our medians were 17.8–22.1s across two transports
    (single runs up to 48s) — the article's range is what default effort
    looks like. At the vendor-sanctioned `low`, K3 votes in ~3s, 6/6
    correct on both transports. The 2.2s "off" is an Ollama-only mode
    that Moonshot's own API cannot produce (see below).
  - qwen3.7-max via OpenRouter (article had 3.8 Max): **21.2s high / 2.2s
    off** — article said 25–27s with thinking capped at 1,024.
  - minimax-m3 (article's exact model): **14.7s on / 10.3s "off"** — but
    "off" still thought 4,904 chars median, see below. Article said 25–30s.
  - deepseek-v4-pro via Ollama Cloud (article's exact model, different
    host): **19.0–25.6s** — article said 14–22s direct.
  - claude-opus-5 via OpenRouter (article's exact headline model, added in
    the addendum): **5.1s median at default (adaptive)** — article said
    5.9–7.8s. Replicated, and it spent *zero* reasoning tokens doing it.
    Confirmed first-hand 2026-08-09 on Anthropic's own API: 4.1–5.1s
    medians and zero thinking blocks across all five configs, including
    `thinking.type.adaptive` with `output_config.effort: high`.
  - claude-haiku-4-5 (the article's second Claude arm, "too old" for
    adaptive; they reported 19.7–42s at 1,769–4,095 tokens): **default
    2.4s / 0 thinking, 6/6 correct**; with old-style forced thinking
    (`enabled`, budget 8k) **18.3s median at 1,183–2,113 output tokens**
    — squarely in the article's range. Their Haiku number was the forced
    knob, not the model's age.

  So the 3–15x latency spread the article attributed to the models is,
  on this task, almost entirely the thinking budget — plus, for DeepSeek,
  the host (below).

## The knobs lie (label by measured behaviour, always)

- **minimax-m3 `think:false` does not turn thinking off.** Accepted
  without error, and every "off" run still emitted 4.6–9.9k chars of
  thinking. "Off" here means "thinks somewhat less", 10.3s vs 14.7s. This
  is the smoke-test finding from PLAN.md, now confirmed at full prompt
  size. MiniMax cannot be run thinking-free through this transport.
- **deepseek-v4-pro via Ollama Cloud has the knob inverted or ignored:**
  `think:"low"` produced MORE thinking than `think:"high"` (16.1k vs 9.6k
  median chars) and was slower (25.6s vs 19.0s). Both accepted without
  error. Whatever that field controls there, it is not effort.
- **deepseek-v4-pro direct thinks no matter what.** With
  `reasoning_effort` low, high, or no thinking fields at all, it emitted
  12.7–20.5k chars of reasoning. The documented low-vs-high knob moved
  effectively nothing (5,040 vs 5,077 median reasoning tokens); omitting
  everything cut it roughly in half but nowhere near off.
- **Luna's knob is real but the model barely uses it:** 27 reasoning
  tokens at low, 134 at high, ~2s either way. That is the same adaptive
  behaviour the article measured on Claude (220–387 tokens total), and it
  is what "thinking when the task deserves it" looks like. Terra is the
  same shape: 112 vs 158 median reasoning tokens, 3.2s vs 3.5s.
- **gpt-5-mini's knob is real and enormous:** 256 reasoning tokens and
  5.3s at low; 4,096–6,464 tokens and 59–101s at high. Same family as
  luna/terra, but the small model pinned high out-thinks every Chinese
  arm's wall clock. Effort pinning, not provenance, makes a model slow.
- **claude-opus-5 spent 0 reasoning tokens in every variant** — off,
  default, and effort=high alike (4.9/5.1/5.3s medians; usage reports
  reasoning_tokens=0). The 2026-08-09 probe (prompted by the article
  author asking whether we used native `{type:'adaptive'}`) resolved the
  ambiguity: passing Anthropic-native `thinking: {type: adaptive}` and
  even a FORCED `{type: enabled, budget_tokens: 8000}` through OpenRouter
  changed nothing — 138–284 completion tokens on the full prompt, 21 on
  the smoke prompt, identical to the no-thinking profile. Anthropic bills
  thinking as output tokens, so hidden reasoning would inflate
  completion_tokens; it didn't. Forced-enabled on Anthropic's own API
  essentially always emits a thinking block, so the parsimonious reading
  was that OpenRouter never forwarded the config. The 2026-08-09 direct
  probe settled it on both ends. (1) Anthropic's API **rejects**
  `thinking.type.enabled` for Opus 5 outright ("Use thinking.type.adaptive
  and output_config.effort") — so OpenRouter's HTTP 200 on that config
  proves it transformed or dropped it rather than passing it through.
  (2) With the real Claude 5 knob applied first-hand — adaptive plus
  effort low/high, plus default and disabled — **Opus 5 emitted zero
  thinking blocks in all 15 runs** (4.1–5.1s medians, 107–226 output
  tokens, 15/15 correct). The zeros were the model's genuine adaptive
  choice after all, now measured on the vendor's own surface instead of
  inferred. The `*` on the OpenRouter claude rows still stands: that
  transport's knob never verifiably reached the model.
- **kimi-k3's boolean knob was the wrong trigger — ours, not Ollama's,
  but the docs had to tell us** (probe 2026-08-09). Moonshot documents K3
  as thinking-always-on with top-level `reasoning_effort` low/high/max,
  default max, and NO think parameter. Ollama nonetheless accepts
  booleans AND strings: string levels map onto the vendor knob (low →
  ~180 chars / 3.0s; max → 5.9k / 22.1s; no field → 5.5k / 19.4s ≈ max,
  matching the vendor default), while `think:false` produces genuinely
  zero thinking — a mode that does not exist on Moonshot's surface,
  presumably a template-level forced-empty think block against the open
  weights. The 2.2s/0-chars rows are real measurements of a
  configuration only Ollama offers. OpenRouter (`moonshotai/kimi-k3`)
  agreed with Ollama on everything the vendor supports: default ≈
  max-native (17.8/9.8s medians), effort low ≈ 3.2s, and it forwards the
  knob faithfully (unlike for Anthropic). Run-to-run spread at
  default/max effort is huge on both transports (7–48s) — effort sets a
  ceiling, and the model varies wildly beneath it.
- Honorable mentions: glm-5.2, kimi-k2.6, qwen-max and local qwen3.6 all
  honored thinking-off cleanly (0 chars). kimi-k3 is struck from this
  list — its "off" worked, but the mode is Ollama's invention, not the
  vendor's knob (see above). kimi-k2.6 remains legitimate: Moonshot
  documents `thinking.type: disabled` for K2.6, so an off switch really
  exists for that model.

## Host ≠ model

The one clean cross-host pair: **deepseek-v4-pro on Ollama Cloud vs
api.deepseek.com, same model id, same prompt, same evening.** Cloud:
19.0–25.6s. Direct: 54.8–97.5s — with *comparable* thinking volume the
direct API is roughly 2.5–3x slower per token (50–61 tok/s across all nine
direct runs vs 117–167 on cloud, recomputed 2026-08-08 from
completion_tokens/seconds in results.jsonl). The article measured official
APIs; had it measured this model on
the other host it would have told a different story. Any per-model latency
claim that does not name the host is underspecified.

## Also observed

- Wall clock tracks completion tokens near-linearly within an arm; the
  run-to-run latency spread (e.g. minimax off 7.3–18.3s) is the model
  choosing different thinking lengths per run, not network noise.
- agentry (gpt-5-mini, server fixed at reasoning=high) took 38–50s and
  exposed no usage. The addendum explains it: the same model direct on
  api.openai.com at effort=high took 59–101s spending ~4–6.5k reasoning
  tokens, and 5.3s at low. agentry's latency was the pinned knob all
  along; the arm is superseded by gpt5-mini and kept only as data.
- The predicted DeepSeek empty-reply failure mode (models.ini,
  2026-08-03: high effort + tight output cap → HTTP 200, empty body) did
  **not** appear: 16k output headroom left room for both the ~20k chars
  of reasoning and the answer. Consistent with the budget-exhaustion
  explanation rather than a flaky backend.

## Caveats

- **Not the article's models where stated:** kimi-k2.6 stands in beside
  the exact kimi-k3 (which became available on Ollama Cloud today and was
  added mid-plan); qwen3.7-max stands in for the article's 3.8 Max.
  minimax-m3, kimi-k3 and deepseek-v4-pro are the article's exact model
  ids.
- **The Claude arm goes via OpenRouter, not Anthropic's own API** (no
  Anthropic key on this machine). That adds a proxy hop and means the
  reasoning-config caveat above cannot be resolved here. The article's
  5.9–7.8s Claude 5 Opus baseline still replicated (5.1s median default),
  but on a different transport than the article used.
- **One prompt, one scenario, n=3.** This ranks configurations *on this
  task*; it does not rank models. The task turned out easy enough that
  every configuration solves it — which is itself the finding, but a
  harder scenario could genuinely need thinking, and this bench would not
  see that.
- **Prompt caching.** Runs 2–3 of each variant repeat identical prompt
  bytes, and at least local qwen visibly reused prefill state (0.56s for a
  9.1k-token prompt). Medians may flatter warm-cache latency; the min
  values especially. Run-1 (cold-ish) values are in results.jsonl.
- **Shared paths:** all Ollama Cloud arms share one daemon, one login and
  one network path (run serially to avoid queueing artifacts); OpenRouter
  adds its own proxy hop to qwen-max.
- Luna deliberately ran WITHOUT `service_tier=flex` (models.ini's default
  for it) because flex can queue and this is a latency test.
- deepseek-pro-cloud runs were billed to the flat-rate Ollama subscription;
  kimi-k3 to the $5 "Extra Usage" balance (a few cents used); DeepSeek
  direct spent well under $0.10 of the ~$5.64 wallet; the nine
  claude-opus-5 calls roughly $0.50 of the prepaid OpenRouter balance
  ($5/M in, ~9k tokens per call).

## What would change this verdict

A scenario where thinking-off arms drop below ~90% correct while
thinking-on arms hold — e.g. a wolf with tells requiring multi-step
elimination rather than pattern-matching three planted contradictions. The
generator (`gen_transcript.py`) makes that a one-evening experiment: add a
second scenario with subtler tells and re-run. Until measured, the claim
stays scoped: *this* task, and plausibly the article's similar one, does
not need thinking.
