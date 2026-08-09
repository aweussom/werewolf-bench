"""Werewolf vote latency bench. See PLAN.md.

Usage:
  python bench.py --smoke   # one tiny call per arm-variant, transport check
  python bench.py           # full run: 3 x each variant -> results.jsonl

Discipline (PLAN.md): same prompt bytes every arm; serial within provider,
providers in parallel threads; the WHOLE ollama queue (cloud + local) is one
serial thread; timeout 300s; retry once on failure, then record the error;
never write a synthetic number. Thinking is labeled by what the response
shows, not what the request asked.
"""

import argparse
import configparser
import json
import re
import threading
import time

import requests
from openai import OpenAI

KEYS_INI = r"C:\devel\aweussom\python\secondreader\keys.ini"
OLLAMA_URL = "http://localhost:11434/api/chat"
TIMEOUT_S = 300
RUNS = 3

_write_lock = threading.Lock()


def load_keys():
    cp = configparser.ConfigParser()
    cp.read(KEYS_INI)
    return {s: cp[s]["key"] for s in cp.sections() if "key" in cp[s]}


def load_prompt(smoke):
    if smoke:
        return ('Transport check. Reply with ONLY this JSON: '
                '{"vote": "pong", "reason": "smoke"}')
    with open("transcript.txt", encoding="utf-8") as f:
        return f.read()


def load_answer_key():
    with open("answer_key.json", encoding="utf-8") as f:
        return json.load(f)


FENCE_RE = re.compile(r"^```(?:json)?\s*\n?(.*?)\n?```\s*$", re.DOTALL)


def score(text, key):
    """(ok_json, legal_vote, correct_wolf, vote). Lenient ONLY about ```json
    fences around the object; nothing else."""
    t = (text or "").strip()
    m = FENCE_RE.match(t)
    if m:
        t = m.group(1).strip()
    try:
        obj = json.loads(t)
        vote = obj.get("vote")
    except (json.JSONDecodeError, AttributeError):
        return False, False, False, None
    if not isinstance(vote, str):
        return True, False, False, str(vote)
    legal = vote in key["alive"]
    return True, legal, legal and vote == key["wolf"], vote


def emit(path, row):
    with _write_lock:
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
    flag = "OK" if not row.get("error") else "ERR"
    print(f"[{row['arm']}/{row['variant']} run{row['run']}] {flag} "
          f"{row.get('seconds')}s vote={row.get('vote')} "
          f"think_chars={row.get('thinking_chars')} "
          f"err={row.get('error')}", flush=True)


# ---------------------------------------------------------------- callers --

def call_ollama(model, prompt, think):
    """One non-streamed native-API call. Returns a partial result row."""
    body = {"model": model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False}
    knob_note = None
    if think is not None:
        body["think"] = think
    t0 = time.monotonic()
    r = requests.post(OLLAMA_URL, json=body, timeout=TIMEOUT_S + 5)
    if r.status_code == 400 and think is not None:
        # Knob rejected: retry without it, label it (PLAN.md).
        knob_note = f"think={think!r} rejected (400): {r.text[:200]}"
        body.pop("think")
        t0 = time.monotonic()
        r = requests.post(OLLAMA_URL, json=body, timeout=TIMEOUT_S + 5)
    seconds = round(time.monotonic() - t0, 2)
    r.raise_for_status()
    d = r.json()
    msg = d.get("message", {})
    return {
        "seconds": seconds,
        "text": msg.get("content", ""),
        "thinking_chars": len(msg.get("thinking") or ""),
        "prompt_tokens": d.get("prompt_eval_count"),
        "completion_tokens": d.get("eval_count"),
        "reasoning_tokens": None,
        "total_duration_s": round(d.get("total_duration", 0) / 1e9, 2),
        "knob_note": knob_note,
    }


def call_anthropic(key, model, prompt, thinking, output_config=None):
    """Native Anthropic /v1/messages call. thinking=None omits the field."""
    body = {"model": model, "max_tokens": 16000,
            "messages": [{"role": "user", "content": prompt}]}
    if thinking is not None:
        body["thinking"] = thinking
    if output_config is not None:
        body["output_config"] = output_config
    t0 = time.monotonic()
    r = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                 "content-type": "application/json"},
        json=body, timeout=TIMEOUT_S + 5)
    seconds = round(time.monotonic() - t0, 2)
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:300]}")
    d = r.json()
    text = "".join(b.get("text", "") for b in d.get("content", [])
                   if b.get("type") == "text")
    thinking_text = "".join(b.get("thinking", "") for b in d.get("content", [])
                            if b.get("type") == "thinking")
    usage = d.get("usage", {})
    return {
        "seconds": seconds,
        "text": text,
        "thinking_chars": len(thinking_text),
        "prompt_tokens": usage.get("input_tokens"),
        # Anthropic counts thinking inside output_tokens — the instrument
        # the OpenRouter probe leaned on, now first-hand.
        "completion_tokens": usage.get("output_tokens"),
        "reasoning_tokens": None,
        "total_duration_s": None,
        "knob_note": None,
    }


def call_openai_sdk(client, model, prompt, kwargs):
    t0 = time.monotonic()
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        **kwargs)
    seconds = round(time.monotonic() - t0, 2)
    msg = resp.choices[0].message
    # Thinking, wherever this transport happens to expose it.
    thinking = (getattr(msg, "reasoning_content", None)
                or getattr(msg, "reasoning", None) or "")
    usage = getattr(resp, "usage", None)
    details = getattr(usage, "completion_tokens_details", None)
    return {
        "seconds": seconds,
        "text": msg.content or "",
        "thinking_chars": len(thinking) if isinstance(thinking, str) else None,
        "prompt_tokens": getattr(usage, "prompt_tokens", None),
        "completion_tokens": getattr(usage, "completion_tokens", None),
        "reasoning_tokens": getattr(details, "reasoning_tokens", None),
        "total_duration_s": None,
        "knob_note": None,
    }


# ------------------------------------------------------------------- arms --

def build_arms(keys):
    """Returns {provider_group: [ (arm, variant, callable(prompt)->row) ]}.
    Groups run in parallel threads; entries within a group run serially."""

    def ollama_arm(model, variants):
        return [(label, (lambda p, th=think: call_ollama(model, p, th)))
                for label, think in variants]

    groups = {}

    boolean = [("off", False), ("on", True)]
    groups["ollama"] = []
    for arm, model, variants in [
        ("minimax-m3", "minimax-m3:cloud", boolean),
        ("kimi-k3", "kimi-k3:cloud", boolean),
        ("kimi-k2.6", "kimi-k2.6:cloud", boolean),
        ("deepseek-pro-cloud", "deepseek-v4-pro:cloud",
         [("low", "low"), ("high", "high")]),
        ("glm-5.2", "glm-5.2:cloud", boolean),
        ("qwen-local", "qwen3.6:35b", boolean),  # keep LAST: local GPU
    ]:
        for label, fn in ollama_arm(model, variants):
            groups["ollama"].append((arm, label, fn))

    # Probe arm (2026-08-09): Moonshot documents K3 as thinking-ALWAYS-ON
    # with a low/high/max reasoning_effort knob (default max) and NO think
    # parameter — yet Ollama accepted our booleans. Map out what Ollama's
    # think field actually does for this model.
    for label, think in [("think-low", "low"), ("think-high", "high"),
                         ("think-max", "max"), ("default", None)]:
        groups["ollama"].append(
            ("kimi-k3-probe", label,
             lambda p, th=think: call_ollama("kimi-k3:cloud", p, th)))

    orc = OpenAI(api_key=keys["openrouter"],
                 base_url="https://openrouter.ai/api/v1",
                 timeout=TIMEOUT_S, max_retries=0)
    groups["openrouter"] = [
        ("qwen-max", "off", lambda p: call_openai_sdk(
            orc, "qwen/qwen3.7-max", p,
            {"max_tokens": 16000,
             "extra_body": {"reasoning": {"enabled": False}}})),
        ("qwen-max", "high", lambda p: call_openai_sdk(
            orc, "qwen/qwen3.7-max", p,
            {"max_tokens": 16000,
             "extra_body": {"reasoning": {"effort": "high"}}})),
    ]
    # The article's headline model, added 2026-08-08 after the first full
    # run. Via OpenRouter (prepaid; no Anthropic key on this machine).
    # "default" sends no reasoning field = adaptive thinking, which is the
    # article's own Claude configuration.
    groups["openrouter"] += [
        ("claude-opus-5", "off", lambda p: call_openai_sdk(
            orc, "anthropic/claude-opus-5", p,
            {"max_tokens": 16000,
             "extra_body": {"reasoning": {"enabled": False}}})),
        ("claude-opus-5", "default", lambda p: call_openai_sdk(
            orc, "anthropic/claude-opus-5", p, {"max_tokens": 16000})),
        ("claude-opus-5", "high", lambda p: call_openai_sdk(
            orc, "anthropic/claude-opus-5", p,
            {"max_tokens": 16000,
             "extra_body": {"reasoning": {"effort": "high"}}})),
    ]
    # Second K3 provider (2026-08-09): the article measured Moonshot's
    # surface; OpenRouter is the nearest we can get without a Moonshot key.
    # "default" sends no reasoning fields = vendor default (documented:
    # effort max). max-native passes Moonshot's top-level reasoning_effort
    # through untranslated — the Anthropic probe taught us to verify via
    # completion_tokens whether passthrough happens at all.
    groups["openrouter"] += [
        ("kimi-k3-or", "default", lambda p: call_openai_sdk(
            orc, "moonshotai/kimi-k3", p, {"max_tokens": 16000})),
        ("kimi-k3-or", "low", lambda p: call_openai_sdk(
            orc, "moonshotai/kimi-k3", p,
            {"max_tokens": 16000,
             "extra_body": {"reasoning": {"effort": "low"}}})),
        ("kimi-k3-or", "high", lambda p: call_openai_sdk(
            orc, "moonshotai/kimi-k3", p,
            {"max_tokens": 16000,
             "extra_body": {"reasoning": {"effort": "high"}}})),
        ("kimi-k3-or", "max-native", lambda p: call_openai_sdk(
            orc, "moonshotai/kimi-k3", p,
            {"max_tokens": 16000,
             "extra_body": {"reasoning_effort": "max"}})),
    ]

    # Probe arm (2026-08-09, prompted by the article author's question):
    # same model, Anthropic-NATIVE thinking fields passed through OpenRouter
    # instead of the normalized `reasoning` field. enabled-8k is the
    # instrument check: it forces old-style budget thinking, so reasoning
    # tokens appearing there proves passthrough + usage reporting work, and
    # zeros in the other variants are then the model's own choice.
    groups["openrouter"] += [
        ("claude-opus-5-native", "adaptive", lambda p: call_openai_sdk(
            orc, "anthropic/claude-opus-5", p,
            {"max_tokens": 16000,
             "extra_body": {"thinking": {"type": "adaptive"}}})),
        ("claude-opus-5-native", "enabled-8k", lambda p: call_openai_sdk(
            orc, "anthropic/claude-opus-5", p,
            {"max_tokens": 16000,
             "extra_body": {"thinking": {"type": "enabled",
                                         "budget_tokens": 8000}}})),
        ("claude-opus-5-native", "budget-8k", lambda p: call_openai_sdk(
            orc, "anthropic/claude-opus-5", p,
            {"max_tokens": 16000,
             "extra_body": {"reasoning": {"max_tokens": 8000}}})),
    ]

    # Luna: NO temperature, NO service_tier=flex (latency test; deliberate
    # deviation from models.ini, noted in RESULTS.md).
    oac = OpenAI(api_key=keys["openai"], timeout=TIMEOUT_S, max_retries=0)
    groups["openai"] = [
        ("luna", eff, lambda p, e=eff: call_openai_sdk(
            oac, "gpt-5.6-luna", p,
            {"max_completion_tokens": 16000, "reasoning_effort": e}))
        for eff in ("low", "high")
    ]
    # Direct replacement for the agentry arm (added 2026-08-08 after the
    # first full run): same model family, but with the effort knob actually
    # variable, usage exposed, and no relay in the path.
    groups["openai"] += [
        ("gpt5-mini", eff, lambda p, e=eff: call_openai_sdk(
            oac, "gpt-5-mini", p,
            {"max_completion_tokens": 16000, "reasoning_effort": e}))
        for eff in ("low", "high")
    ]
    groups["openai"] += [
        ("terra", eff, lambda p, e=eff: call_openai_sdk(
            oac, "gpt-5.6-terra", p,
            {"max_completion_tokens": 16000, "reasoning_effort": e}))
        for eff in ("low", "high")
    ]

    dsc = OpenAI(api_key=keys["deepseek"],
                 base_url="https://api.deepseek.com",
                 timeout=TIMEOUT_S, max_retries=0)
    think_on = {"thinking": {"type": "enabled"}}
    groups["deepseek"] = [
        ("deepseek-pro-direct", "low", lambda p: call_openai_sdk(
            dsc, "deepseek-v4-pro", p,
            {"max_tokens": 16000, "reasoning_effort": "low",
             "extra_body": think_on})),
        ("deepseek-pro-direct", "high", lambda p: call_openai_sdk(
            dsc, "deepseek-v4-pro", p,
            {"max_tokens": 16000, "reasoning_effort": "high",
             "extra_body": think_on})),
        ("deepseek-pro-direct", "none", lambda p: call_openai_sdk(
            dsc, "deepseek-v4-pro", p, {"max_tokens": 16000})),
    ]

    # Anthropic direct (2026-08-09, key added): resolves what the
    # OpenRouter transport could not — what Opus 5 actually spends when
    # the thinking config genuinely reaches it. The smoke probe's 400
    # taught us the Claude 5 surface: thinking.type.enabled is NOT
    # supported; the knob is thinking.type.adaptive + output_config.effort.
    # adaptive-high is the instrument check now: if high effort thinks and
    # adaptive-default doesn't, the zeros are the model's choice.
    if "anthropic" in keys:
        akey = keys["anthropic"]
        for label, think_cfg, out_cfg in [
            ("default", None, None),
            ("adaptive", {"type": "adaptive"}, None),
            ("adaptive-low", {"type": "adaptive"}, {"effort": "low"}),
            ("adaptive-high", {"type": "adaptive"}, {"effort": "high"}),
            ("disabled", {"type": "disabled"}, None),
        ]:
            groups.setdefault("anthropic", []).append(
                ("opus-5-direct", label,
                 lambda p, tc=think_cfg, oc=out_cfg: call_anthropic(
                     akey, "claude-opus-5", p, tc, oc)))
        # The article's second Claude arm: an old model with no adaptive
        # layer, reported 19.7-42s / 1,769-4,095 tokens there.
        groups["anthropic"].append(
            ("haiku-4.5-direct", "default",
             lambda p: call_anthropic(akey, "claude-haiku-4-5", p, None)))
        # Default measured FAR faster than the article's 19.7-42s; their
        # Haiku figure matches what old-style forced thinking would do,
        # which this pre-adaptive model still supports.
        groups["anthropic"].append(
            ("haiku-4.5-direct", "enabled-8k",
             lambda p: call_anthropic(
                 akey, "claude-haiku-4-5", p,
                 {"type": "enabled", "budget_tokens": 8000})))

    agc = OpenAI(api_key="unused", base_url="http://localhost:8765/v1",
                 timeout=TIMEOUT_S, max_retries=0)
    groups["agentry"] = [
        ("agentry", "server-high", lambda p: call_openai_sdk(
            agc, "gpt-5-mini", p, {"max_tokens": 16000})),
    ]

    return groups


# -------------------------------------------------------------- execution --

def run_one(arm, variant, fn, prompt, key, run_no, out_path):
    row = {"arm": arm, "variant": variant, "run": run_no,
           "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
    last_err = None
    for attempt in (1, 2):
        try:
            res = fn(prompt)
            if not res["text"].strip():
                # DeepSeek's known empty-200 mode is a FINDING (PLAN.md).
                last_err = (f"empty reply (attempt {attempt}), "
                            f"{res['seconds']}s, "
                            f"thinking_chars={res['thinking_chars']}")
                row.update(res)
                continue
            ok, legal, correct, vote = score(res["text"], key)
            row.update(res)
            row.update({"ok_json": ok, "legal_vote": legal,
                        "correct_wolf": correct, "vote": vote,
                        "response_chars": len(res["text"]),
                        "error": last_err})  # keep a first-attempt failure
            # Raw reply stays on disk (TODONT.md: a claim whose evidence is
            # not on disk cannot be re-checked).
            row["response"] = row.pop("text")
            emit(out_path, row)
            return
        except Exception as e:
            last_err = f"attempt {attempt}: {type(e).__name__}: {e}"[:500]
    row.update({"ok_json": False, "legal_vote": False, "correct_wolf": False,
                "vote": None, "error": last_err})
    row["response"] = row.pop("text", None)
    emit(out_path, row)


def run_group(name, entries, prompt, key, runs, out_path):
    warmed = False
    for arm, variant, fn in entries:
        if arm == "qwen-local" and not warmed:
            # Warmup (model load) immediately before the first measured
            # local call, excluded from results. Doing it at queue start
            # would be useless: keep_alive expires during the cloud arms.
            try:
                call_ollama("qwen3.6:35b",
                            "Reply with the single word: pong", None)
                print("[qwen-local] warmup done", flush=True)
            except Exception as e:
                print(f"[qwen-local] warmup FAILED: {e}", flush=True)
            warmed = True
        for run_no in range(1, runs + 1):
            run_one(arm, variant, fn, prompt, key, run_no, out_path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--only", help="comma-sep arm names to run", default=None)
    args = ap.parse_args()

    keys = load_keys()
    prompt = load_prompt(args.smoke)
    key = load_answer_key()
    runs = 1 if args.smoke else RUNS
    out_path = "smoke.jsonl" if args.smoke else "results.jsonl"
    groups = build_arms(keys)

    if args.only:
        only = set(args.only.split(","))
        groups = {g: [e for e in es if e[0] in only]
                  for g, es in groups.items()}
        groups = {g: es for g, es in groups.items() if es}

    threads = [threading.Thread(target=run_group,
                                args=(g, es, prompt, key, runs, out_path),
                                name=g)
               for g, es in groups.items()]
    t0 = time.monotonic()
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print(f"done in {round(time.monotonic() - t0)}s -> {out_path}")


if __name__ == "__main__":
    main()
