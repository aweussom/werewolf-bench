"""results.jsonl -> RESULTS.md table (verdict prose is written by hand).

Groups rows by (arm, variant), sorts by median wall-clock seconds. A row
with error and no seconds counts as a failure, not a number.
"""

import json
from statistics import median


def fmt(x):
    return "-" if x is None else (f"{x:g}" if isinstance(x, (int, float)) else str(x))


def load(path="results.jsonl"):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def summarize(rows):
    groups = {}
    for r in rows:
        groups.setdefault((r["arm"], r["variant"]), []).append(r)
    out = []
    for (arm, variant), rs in groups.items():
        ok = [r for r in rs if not r.get("error") or r.get("ok_json")]
        secs = sorted(r["seconds"] for r in rs if r.get("seconds") is not None)
        think = [r["thinking_chars"] for r in rs
                 if r.get("thinking_chars") is not None]
        rtok = [r["reasoning_tokens"] for r in rs
                if r.get("reasoning_tokens") is not None]
        out.append({
            "arm": arm, "variant": variant, "n": len(rs),
            "median_s": round(median(secs), 1) if secs else None,
            "min_s": round(secs[0], 1) if secs else None,
            "max_s": round(secs[-1], 1) if secs else None,
            "json_ok": sum(1 for r in rs if r.get("ok_json")),
            "wolf": sum(1 for r in rs if r.get("correct_wolf")),
            "votes": [r.get("vote") for r in rs],
            "think_med": round(median(think)) if think else None,
            "rtok_med": round(median(rtok)) if rtok else None,
            "errors": [r["error"] for r in rs if r.get("error")],
        })
    out.sort(key=lambda g: (g["median_s"] is None, g["median_s"] or 0))
    return out


def table(groups):
    lines = [
        "| arm | variant | median s | min-max s | JSON | wolf | votes | thinking (med chars) | reasoning tok (med) |",
        "|---|---|---:|---:|---|---|---|---:|---:|",
    ]
    for g in groups:
        rng = (f"{fmt(g['min_s'])}-{fmt(g['max_s'])}"
               if g["min_s"] is not None else "-")
        votes = ", ".join(str(v) for v in g["votes"])
        lines.append(
            f"| {g['arm']} | {g['variant']} | {fmt(g['median_s'])} | {rng} "
            f"| {g['json_ok']}/{g['n']} | {g['wolf']}/{g['n']} | {votes} "
            f"| {fmt(g['think_med'])} | {fmt(g['rtok_med'])} |")
    return "\n".join(lines)


if __name__ == "__main__":
    groups = summarize(load())
    print(table(groups))
    errs = [(g["arm"], g["variant"], e) for g in groups for e in g["errors"]]
    if errs:
        print("\nErrors recorded:")
        for arm, variant, e in errs:
            print(f"  {arm}/{variant}: {e}")
