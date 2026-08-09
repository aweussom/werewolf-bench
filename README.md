# werewolf-bench

A latency benchmark that isolates one variable: **the thinking knob**.

Replicates the test shape from [How I tried to write an article about
slow Chinese LLMs](https://dev.to/hiper2d/how-i-tried-to-write-an-article-about-slow-chinese-llms-2pfn):
a ~36k-character Werewolf game transcript, and the model under test casts
one end-of-day vote as JSON. Twelve models, five transports, 138 calls,
every arm scored mechanically against a planted wolf.

**The findings are in [RESULTS.md](RESULTS.md).** The short version:
every configuration found the wolf; thinking bought zero accuracy on this
task and all of the latency; three vendors' thinking knobs lie in three
different ways; and one proxy silently drops thinking config altogether.

## Files

- `RESULTS.md` — the tables, the verdict, the caveats. Start here.
- `PLAN.md` — the design, written before the run. Binding.
- `TODONT.md` — approaches that didn't work and why, with measurements.
- `gen_transcript.py` — builds `transcript.txt` + `answer_key.json`
  deterministically (seed 42). The planted wolf's three tells are
  documented in its docstring.
- `bench.py [--smoke] [--only arm1,arm2]` — runs the arms →
  `results.jsonl` (one row per call, raw reply text included for the
  later arms).
- `report.py` — summary table from `results.jsonl`.
- `results.jsonl` / `smoke.jsonl` — every measurement, including the
  mistakes (mislabeled arms are relabeled in RESULTS.md, never deleted).

## Reproducing

You'll need your own keys (`bench.py` reads them from a `keys.ini`
outside the repo — edit `KEYS_INI` at the top) and an Ollama daemon for
the local/cloud arms. Each arm is independent: `--only kimi-k3-or` runs
one arm against whatever credentials you do have.

Caveats that travel with the numbers: one prompt, one scenario, n=3 per
variant. This ranks configurations *on this task*; it does not rank
models. See "The honest part" in RESULTS.md.

MIT license.
