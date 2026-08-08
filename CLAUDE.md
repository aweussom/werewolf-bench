# werewolf-bench — how to work on this

One-shot latency benchmark. PLAN.md is the design and is binding; RESULTS.md
is the outcome. Read TODONT.md before proposing anything structural.

## Invariants

1. **Same prompt bytes for every arm.** `transcript.txt` is generated once by
   `gen_transcript.py` (seeded, deterministic). If you change the generator,
   every existing number in results.jsonl is void — regenerate NOTHING unless
   you intend to re-run the whole bench.
2. **Never trust a thinking knob; label arms by measured thinking** (chars in
   the response). See TODONT.md for the minimax-m3 evidence.
3. **Never write a synthetic number.** A failed call is an error row; a
   timeout is a timeout, not a slow success.
4. Serial within a provider; the whole Ollama queue (cloud AND local) is one
   serial thread. Providers run in parallel.
5. Keys are read at runtime from `../python/secondreader/keys.ini`. Never
   copy a key into this repo.

## Files

- `gen_transcript.py` → `transcript.txt` + `answer_key.json` (planted wolf:
  see answer_key, three tells documented in the generator docstring)
- `bench.py [--smoke] [--only arm1,arm2]` → `results.jsonl` / `smoke.jsonl`
- `report.py` → summary table on stdout (RESULTS.md prose is hand-written)
