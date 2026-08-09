# TODONT — werewolf-bench

Things tried that did not work, or work but are not worth doing.
Format: what was tried, the verdict, why not (with the measurement).

## Trusting the Ollama `think` knob

**Tried:** `think: false` on `minimax-m3:cloud` (smoke passes 2026-08-08,
both in secondreader and again in this repo's `bench.py --smoke`).
**Verdict:** the request is accepted but the reply still contains a
`thinking` field (242 chars on a 10-word prompt).
**Why not:** the knob is advisory for this model. Every arm must be
labeled by *measured* thinking chars in the response, never by what the
request asked. `deepseek-pro-direct` similarly emitted ~200–250 thinking
chars on the smoke prompt in ALL variants, including the one that sent no
thinking fields at all.

**Update 2026-08-08 (full run, 36k-char prompt):** worse than advisory.
Three distinct failure modes measured, n=3 each (RESULTS.md):
- minimax-m3 `think:false` still thought 4.6–9.9k chars per run;
- deepseek-v4-pro:cloud had the knob *inverted* — `think:"low"` produced
  more thinking than `think:"high"` (16.1k vs 9.6k median chars) and was
  slower (25.6s vs 19.0s), both accepted without error;
- deepseek-v4-pro direct thought 12.7–20.5k chars with effort low, high,
  or no thinking fields at all (low vs high: 5,040 vs 5,077 reasoning
  tokens — the documented knob moved nothing).
Models that DID honor thinking-off cleanly: glm-5.2, kimi-k3, kimi-k2.6,
qwen3.7-max, local qwen3.6:35b.

## Storing response_chars instead of the response

**Tried:** `bench.py` records `response_chars` and the parsed vote, but not
the raw reply text.
**Verdict:** enough for the table, not enough for the prose. RESULTS.md
originally claimed the one malformed reply (kimi-k2.6/off run 2) "also
fingered Grimshaw" — true when observed in-session, unverifiable the
morning after, and caught on re-check 2026-08-08. The claim is now marked
as such in RESULTS.md.
**Why not:** a claim whose evidence is not on disk cannot be re-checked,
which means it will be re-run instead — the exact cost dating is meant to
avoid. 60 replies at ~1–4k chars is ~200 KB; store them. If this bench is
ever re-run, add a `response` field (or a `replies/` dir) first.

## Sending boolean `think` to kimi-k3 and calling the arms on/off

**Tried:** first full run (2026-08-08) labeled kimi-k3 arms `off`
(`think:false`) and `on` (`think:true`), by analogy with the other Ollama
arms.
**Verdict:** wrong trigger, mislabeled arms — caught 2026-08-09 after
reading Moonshot's docs (platform.kimi.ai, Kimi-K3 GitHub README).
**Why not:** K3 has NO think parameter and thinking cannot be disabled;
the vendor knob is top-level `reasoning_effort` low/high/max, default
max. Ollama silently accepts booleans anyway: `true` lands near the
default/max region and `false` force-suppresses thinking entirely — a
mode Moonshot's own API cannot produce (0 chars measured, presumably a
template-level empty think block against the open weights). The probe
(string levels on Ollama + `moonshotai/kimi-k3` on OpenRouter, 24 calls,
24/24 correct) mapped the real knob: low ≈ 3s on both transports, max ≈
default ≈ 17.8–22.1s medians. Lesson: a transport accepting a knob
proves nothing about the vendor's control surface — check the vendor's
docs BEFORE labeling arms, not after. (Ollama's own thinking docs don't
mention K3 at all; the vendor docs are the authority.)

## Measuring Anthropic thinking behaviour through OpenRouter

**Tried:** claude-opus-5 via OpenRouter with the normalized `reasoning`
field (enabled:false / effort:high), then a probe (2026-08-09) with
Anthropic-native `thinking: {type: adaptive}` and a forced
`{type: enabled, budget_tokens: 8000}` passed as extra body.
**Verdict:** cannot be done. Every combination was accepted silently and
produced zero reasoning tokens and a completion_tokens profile identical
to no-thinking (21 tokens on the smoke prompt, 138–284 on the full one,
across all nine probe calls).
**Why not:** Anthropic bills thinking as output tokens, so real thinking
inflates completion_tokens even if the text is hidden — it never did, and
forced-enabled on Anthropic's own API essentially always thinks. So
OpenRouter drops the thinking config on the floor for this model rather
than rejecting it. The completion_tokens tell is the useful instrument:
use it before trusting any proxy's reasoning knob.

**Update 2026-08-09 (Anthropic key added, direct probe run):** resolved.
Anthropic's own API 400s on `thinking.type.enabled` for Opus 5 — the
Claude 5 surface is `thinking.type.adaptive` + `output_config.effort` —
so OpenRouter's HTTP 200 on `enabled` proves it transformed or dropped
the field rather than forwarding it. Measured first-hand, Opus 5 spends
zero thinking on this task in every config (default / adaptive /
adaptive+effort low / adaptive+effort high / disabled, 15/15 correct,
4.1–5.1s medians): the OpenRouter zeros were the model's real adaptive
choice, reached by an untrustworthy route. Both halves of the original
verdict survive: don't measure vendor knobs through a proxy, and expect
per-generation surface changes (haiku-4.5 still takes `enabled` +
budget; opus-5 rejects it).

## Using agentry as the Western small-model comparator

**Tried:** an `agentry` arm (local relay on :8765, gpt-5-mini, reasoning
fixed at high server-side) in the first full run, 2026-08-08.
**Verdict:** works, but the numbers are unattributable — superseded the
same evening by a direct `gpt5-mini` arm on api.openai.com.
**Why not:** the relay exposes no usage, the effort knob cannot be
varied, and the relay's own overhead is unknown, so its 38–50s could not
be decomposed. The direct arm decomposed it immediately: 5.3s at
effort=low vs 59–101s at high (~4–6.5k reasoning tokens) — the latency
was the pinned knob, not the relay or the model. The agentry rows stay in
results.jsonl as data; don't add relay arms to a latency bench again.

## Warming up the local model at the start of the Ollama queue

**Tried:** first draft of `bench.py` warmed `qwen3.6:35b` before the cloud
arms ran.
**Verdict:** useless — caught before the full run.
**Why not:** the cloud arms take tens of minutes serially and Ollama's
default `keep_alive` is 5 minutes, so the model would be unloaded again
before its first measured call. Warm up immediately before the first
measured local call instead.
