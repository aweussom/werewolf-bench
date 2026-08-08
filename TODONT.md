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

## Warming up the local model at the start of the Ollama queue

**Tried:** first draft of `bench.py` warmed `qwen3.6:35b` before the cloud
arms ran.
**Verdict:** useless — caught before the full run.
**Why not:** the cloud arms take tens of minutes serially and Ollama's
default `keep_alive` is 5 minutes, so the model would be unloaded again
before its first measured call. Warm up immediately before the first
measured local call instead.
