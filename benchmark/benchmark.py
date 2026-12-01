#!/usr/bin/env python3
"""Cost benchmark: 4 flagship models x 3 cases x 2 configs ('default' and 'best').

  python3 benchmark/benchmark.py                          dry run: picks models, prints the cost estimate, sends nothing
  OPENROUTER_API_KEY=... python3 benchmark/benchmark.py --yes --max-cost 5    real run (costs money)
"""
import argparse, glob, json, math, os, sys, uuid, xml.etree.ElementTree as ET
from datetime import datetime
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import report

API = "https://openrouter.ai/api/v1"
HERE = os.path.dirname(os.path.abspath(__file__))
FIRST_PARTY = {"anthropic": "anthropic", "openai": "openai", "google": "google-ai-studio", "deepseek": "deepseek"}
CACHE_CONTROL_VENDORS = {"anthropic"}  # the others cache by themselves
SKIP_WORDS = ("vision", "exp", "preview", "image", "audio", "tts", "embed", "free", "search")
EFFORTS = ["none", "minimal", "low", "medium", "high", "xhigh", "max"]
DEFAULTS = {"window_days": 120, "price_tier": 0.5}


def get(url):
    with urlopen(Request(url, headers={"Accept": "application/json"}), timeout=30) as r:
        return json.loads(r.read().decode())


def per_m(x):
    return "$%.4g" % (float(x) * 1e6)


# ---------- models ----------
def pick_flagship(models, vendor, window_days, tier):
    """Newest model in the vendor's top price tier (see benchmark/README.md)."""
    ok = []
    for m in models:
        price = float(m["pricing"].get("prompt") or 0)
        name = m["id"].split("/", 1)[-1]
        if (m["id"].startswith(vendor + "/") and ":" not in m["id"] and "~" not in m["id"]
                and m["architecture"].get("output_modalities") == ["text"] and price > 0
                and not any(w in name for w in SKIP_WORDS)):
            ok.append((m, price))
    if not ok:
        return None
    newest = max(m["created"] for m, _ in ok)
    recent = [(m, p) for m, p in ok if m["created"] >= newest - window_days * 86400]
    top = max(p for _, p in recent)
    tier_models = [(m, p) for m, p in recent if p >= tier * top]
    return sorted(tier_models, key=lambda t: (-(t[0]["created"] // 86400), t[0]["id"].endswith("-pro"), -t[0]["created"], t[0]["id"]))[0][0]


def reasoning_setting(m):
    r = m.get("reasoning")
    if not r:
        return None, 120
    efforts = r.get("supported_efforts") or []
    if not r.get("mandatory") and "none" in efforts:
        return "none", 120
    low = [e for e in EFFORTS if e in efforts and e != "none"]
    return (low[0] if low else None), (1500 if r.get("mandatory") else 120)


def load_models_config(path):
    cfg = {"vendors": {v: {"pin": None, "order": None} for v in FIRST_PARTY}, **DEFAULTS}
    if os.path.exists(path):
        try:
            cfg.update(json.load(open(path)))
        except ValueError as e:
            sys.exit("models.json is not valid JSON: %s" % e)
    if set(cfg["vendors"]) != set(FIRST_PARTY):
        sys.exit("models.json: vendors must be exactly %s" % ", ".join(FIRST_PARTY))
    return cfg


def choose_models(cfg):
    fetched = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")
    try:
        models = get(API + "/models")["data"]
    except (URLError, HTTPError, ValueError) as e:
        sys.exit("Could not read %s/models (%s). The model list is free but needs network." % (API, e))
    by_id = {m["id"]: m for m in models}
    chosen = []
    for vendor, v in cfg["vendors"].items():
        pin = v.get("pin")
        if pin and pin not in by_id:
            sys.exit("models.json: pin %r for %s is not in the OpenRouter models list." % (pin, vendor))
        m = by_id[pin] if pin else pick_flagship(models, vendor, cfg["window_days"], cfg["price_tier"])
        if m is None:
            sys.exit("No text model found for vendor %s." % vendor)
        order = v.get("order") or provider_order(m["id"], vendor)
        effort, max_tokens = reasoning_setting(m)
        chosen.append({"vendor": vendor, "id": m["id"], "pinned": bool(pin), "created": m["created"],
                       "pricing": {k: m["pricing"].get(k) for k in ("prompt", "completion", "input_cache_read", "input_cache_write")},
                       "reasoning_effort": effort, "max_tokens": max_tokens, "order": order})
    return chosen, fetched


def provider_order(model_id, vendor):
    """The 'default' config pins the lab's own endpoint first and one more provider second."""
    try:
        eps = get("%s/models/%s/endpoints" % (API, model_id))["data"]["endpoints"]
        bases = list(dict.fromkeys(e["tag"].split("/")[0] for e in eps))
    except (URLError, HTTPError, ValueError, KeyError):
        bases = []
    first = FIRST_PARTY[vendor]
    return [first] + sorted(b for b in bases if b != first)[:1]


# ---------- cases ----------
def load_cases(folder):
    cases = []
    for path in sorted(glob.glob(os.path.join(folder, "*.xml"))):
        root = ET.parse(path).getroot()
        qs = [(q.text or "").strip() for q in root.findall("./questions/q") if (q.text or "").strip()]
        tools = (root.findtext("tools") or "").strip()
        case = {"id": root.get("id"), "title": root.get("title"), "system": (root.findtext("system") or "").strip(),
                "context": (root.findtext("context") or "").strip(), "tools": json.loads(tools) if tools else None,
                "questions": qs}
        if not (case["id"] and case["title"] and case["system"] and qs):
            sys.exit("%s needs id, title, <system> and at least one <q>." % path)
        cases.append(case)
    if not cases:
        sys.exit("No case files found in %s" % folder)
    return cases


def stable_text(case):
    return case["system"] + ("\n\n" + case["context"] if case["context"] else "")


def make_body(model, case, question, config, run_id):
    now = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")
    if config == "default":
        messages = [{"role": "system", "content": "Current date and time: %s\n\n%s" % (now, stable_text(case))},
                    {"role": "user", "content": question}]
        extra = {"provider": {"order": model["order"]}}
    else:
        block = {"type": "text", "text": "[benchmark run %s]\n%s" % (run_id, stable_text(case))}
        if model["vendor"] in CACHE_CONTROL_VENDORS:
            block["cache_control"] = {"type": "ephemeral"}
        messages = [{"role": "system", "content": [block]},
                    {"role": "user", "content": "%s\n\n[Current date and time: %s]" % (question, now)}]
        extra = {"session_id": "finops-bench-%s-%s" % (run_id, case["id"])}
    body = {"model": model["id"], "messages": messages, "max_tokens": model["max_tokens"], **extra}
    if case["tools"]:
        body["tools"] = case["tools"]
    if model["reasoning_effort"]:
        body["reasoning"] = {"effort": model["reasoning_effort"]}
    return body


# ---------- cost ----------
def est_tokens(body, chars_per_token):
    return math.ceil(len(json.dumps(body)) / chars_per_token)


def call_cost_max(model, body):
    p = model["pricing"]
    in_price = max(float(p["prompt"]), float(p.get("input_cache_write") or 0))
    return est_tokens(body, 2.5) * 1.05 * in_price + model["max_tokens"] * float(p["completion"])


def call_cost_expected(model, body, config, first):
    p = {k: float(v or 0) for k, v in model["pricing"].items()}
    n = est_tokens(body, 2.85)
    out = (150 if model["max_tokens"] > 200 else 40) * p["completion"]
    if config == "default" or not p["input_cache_read"]:
        return n * p["prompt"] + out
    if first:
        return n * max(p["prompt"], p["input_cache_write"]) + out
    return n * 0.95 * p["input_cache_read"] + n * 0.05 * p["prompt"] + out


def estimate(models, cases, run_id):
    rows, tmax, texp = [], 0.0, 0.0
    for case in cases:
        for m in models:
            cmax = cexp = 0.0
            for config in ("default", "best"):
                for i, q in enumerate(case["questions"]):
                    body = make_body(m, case, q, config, run_id)
                    cmax += call_cost_max(m, body)
                    cexp += call_cost_expected(m, body, config, i == 0)
            rows.append((case["id"], m["id"], len(case["questions"]) * 2, est_tokens(body, 2.85), cmax, cexp))
            tmax, texp = tmax + cmax, texp + cexp
    return rows, tmax, texp


# ---------- real calls ----------
def post(body, key):
    headers = {"Authorization": "Bearer " + key, "Content-Type": "application/json", "X-OpenRouter-Metadata": "enabled",
               "X-Title": "openrouter-finops benchmark"}
    req = Request(API + "/chat/completions", data=json.dumps(body).encode(), headers=headers)
    with urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode())


def provider_of(resp):
    eps = ((resp.get("openrouter_metadata") or {}).get("endpoints") or {}).get("available") or []
    for e in eps:
        if e.get("selected") and e.get("provider"):
            return e["provider"]
    return resp.get("provider") or "not reported"


def run(models, cases, key, cap, run_id):
    rows, prov, errors, spent, aborted = [], {}, [], 0.0, None
    for case in cases:
        for m in models:
            for config in ("default", "best"):
                row = {"vendor": m["vendor"], "model": m["id"], "case": case["id"], "config": config, "calls": 0,
                       "ok_calls": 0, "input_tokens": 0, "cached_tokens": 0, "cache_write_tokens": 0, "cost_usd": 0.0}
                rows.append(row)
                for q in case["questions"]:
                    body = make_body(m, case, q, config, run_id)
                    if spent + call_cost_max(m, body) > cap:
                        aborted = "next call could pass the cap of %s (spent %s)" % (report.money(cap), report.money(spent))
                        return rows, prov, errors, spent, aborted
                    row["calls"] += 1
                    try:
                        resp = post(body, key)
                        u, d = resp["usage"], resp["usage"].get("prompt_tokens_details") or {}
                    except HTTPError as e:
                        errors.append("%s %s %s: HTTP %s %s" % (m["id"], case["id"], config, e.code, e.read().decode()[:120]))
                        if e.code in (401, 402):
                            return rows, prov, errors, spent, "HTTP %s from the API" % e.code
                        continue
                    except (URLError, KeyError, ValueError) as e:
                        errors.append("%s %s %s: %s" % (m["id"], case["id"], config, e))
                        continue
                    row["ok_calls"] += 1
                    row["input_tokens"] += u.get("prompt_tokens", 0)
                    row["cached_tokens"] += d.get("cached_tokens") or 0
                    row["cache_write_tokens"] += d.get("cache_write_tokens") or 0
                    if u.get("cost") is None or row["cost_usd"] is None:
                        row["cost_usd"] = None
                    else:
                        row["cost_usd"] += u["cost"]
                        spent += u["cost"]
                    pr = prov.setdefault((m["id"], provider_of(resp)), {"default": [0, 0.0], "best": [0, 0.0]})[config]
                    pr[0] += 1
                    pr[1] += u.get("cost") or 0.0
                print("  %-34s %-20s %-8s %d/%d ok, spent so far %s" % (m["id"], case["id"], config, row["ok_calls"], row["calls"], report.money(spent)))
    return rows, prov, errors, spent, aborted


def provider_rows(prov):
    out = []
    for (model, provider), c in sorted(prov.items()):
        (dn, dc), (bn, bc) = c["default"], c["best"]
        out.append({"provider": provider, "model": model, "default_calls": dn, "best_calls": bn,
                    "default_avg": dc / dn if dn else None, "best_avg": bc / bn if bn else None})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--yes", action="store_true", help="really send the requests (costs money)")
    ap.add_argument("--max-cost", type=float, default=5.0, help="stop before spending more than this many USD (default 5)")
    ap.add_argument("--write-models", action="store_true", help="save the picked models into benchmark/models.json")
    ap.add_argument("--models-file", default=os.path.join(HERE, "models.json"))
    args = ap.parse_args()

    cfg = load_models_config(args.models_file)
    models, fetched = choose_models(cfg)
    cases = load_cases(os.path.join(HERE, "cases"))
    run_id = uuid.uuid4().hex[:8]

    print("Models picked at %s (prices per 1M tokens: in / out / cache read / cache write)" % fetched)
    for m in models:
        p = m["pricing"]
        print("  %-10s %-32s %s / %s / %s / %s  effort=%s max_tokens=%d order=%s%s" % (
            m["vendor"], m["id"], per_m(p["prompt"]), per_m(p["completion"]), per_m(p["input_cache_read"] or 0),
            per_m(p["input_cache_write"] or 0), m["reasoning_effort"] or "default", m["max_tokens"], m["order"],
            " (pinned)" if m["pinned"] else ""))
    if args.write_models:
        cfg["last_picked"] = {"fetched_at": fetched, "models": {m["vendor"]: m["id"] for m in models},
                              "order": {m["vendor"]: m["order"] for m in models}}
        json.dump(cfg, open(args.models_file, "w"), indent=2)
        open(args.models_file, "a").write("\n")
        print("Wrote", args.models_file)

    rows, tmax, texp = estimate(models, cases, run_id)
    ncalls = sum(r[2] for r in rows)
    print("\nPlan: %d models x %d cases x 2 configs = %d calls" % (len(models), len(cases), ncalls))
    print("  %-22s %-32s %5s %9s %11s %12s" % ("case", "model", "calls", "~tok/call", "max cost", "expected"))
    for case, model, n, tok, cmax, cexp in rows:
        print("  %-22s %-32s %5d %9d %11s %12s" % (case, model, n, tok, report.money(cmax), report.money(cexp)))
    print("  Estimated MAX for the full matrix: %s   expected (rough): %s   cap: %s" % (
        report.money(tmax), report.money(texp), report.money(args.max_cost)))
    if tmax > args.max_cost:
        print("  Note: the max estimate is above the cap. The run stops before the first call that could pass the cap.")

    if not args.yes:
        m, c = models[0], cases[0]
        for config in ("default", "best"):
            body = make_body(m, c, c["questions"][0], config, run_id)
            for msg in body["messages"]:
                if isinstance(msg["content"], str):
                    msg["content"] = msg["content"][:70] + " ...(%d chars)" % len(msg["content"])
                else:
                    for blk in msg["content"]:
                        blk["text"] = blk["text"][:70] + " ...(%d chars)" % len(blk["text"])
            body.pop("tools", None)
            print("\nPreview of the '%s' request (%s, case %s):\n%s" % (config, m["id"], c["id"], json.dumps(body, indent=2)))
        print("\nDry run only, nothing was sent. Add --yes (and OPENROUTER_API_KEY) to run for real.")
        return
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        sys.exit("Set OPENROUTER_API_KEY first.")

    print("\nRunning (run id %s)..." % run_id)
    rows, prov, errors, spent, aborted = run(models, cases, key, args.max_cost, run_id)
    avg = {}
    for r in rows:
        if r["config"] == "default" and r["ok_calls"]:
            a = avg.setdefault(r["case"], [0, 0])
            a[0] += r["input_tokens"]; a[1] += r["ok_calls"]
    res = {"status": "partial" if aborted or errors else "complete",
           "run_at": datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z (UTC%z)"),
           "models_fetched_at": fetched, "max_cost_usd": args.max_cost, "spent_usd": spent, "aborted": aborted,
           "models": [{k: m[k] for k in ("vendor", "id", "pricing", "reasoning_effort", "max_tokens", "order")} for m in models],
           "cases": [{"id": c["id"], "title": c["title"], "questions": len(c["questions"]),
                      "avg_prompt_tokens": round(avg[c["id"]][0] / avg[c["id"]][1]) if c["id"] in avg else None} for c in cases],
           "rows": rows, "provider_rows": provider_rows(prov), "errors": errors}
    if any(r["ok_calls"] for r in rows):
        report.write_all(res)
        print("\nWrote benchmark/results/latest.json, latest.md, badge.json and updated the README section.")
    else:
        print("\nNo call succeeded, results not written.")
    for e in errors[:5]:
        print("  error:", e)
    print(report.render(res))


if __name__ == "__main__":
    main()
