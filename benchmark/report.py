#!/usr/bin/env python3
"""Turns results into latest.json, latest.md, badge.json and the README section.

Also usable alone: `python3 benchmark/report.py` rebuilds the files from latest.json.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "results")
README = os.path.join(os.path.dirname(HERE), "README.md")
START, END = "<!-- BENCHMARK:START -->", "<!-- BENCHMARK:END -->"
NR = "not reported"


def money(x):
    return NR if x is None else ("$%.4f" % x if x < 1 else "$%.2f" % x)


def pct(default, best):
    if default is None or best is None or default <= 0:
        return NR
    return "%.0f%%" % (100.0 * (1 - best / default))


def pair(rows, model, case):
    """Return (default_row, best_row) when both configs finished all their calls, else None."""
    d = next((r for r in rows if r["model"] == model and r["case"] == case and r["config"] == "default"), None)
    b = next((r for r in rows if r["model"] == model and r["case"] == case and r["config"] == "best"), None)
    if d and b and d["ok_calls"] and d["ok_calls"] == b["ok_calls"] == d["calls"] == b["calls"]:
        return d, b
    return None


def total(rows):
    costs = [r["cost_usd"] for r in rows]
    return None if (not rows or any(c is None for c in costs)) else sum(costs)


def render(res):
    if res.get("status") == "no run yet" or not res.get("rows"):
        return ("**No benchmark run yet.** The first run happens when the workflow runs on `main` "
                "(or when you run `python3 benchmark/benchmark.py --yes`). This section fills itself in.\n")
    rows, models, cases = res["rows"], res["models"], res["cases"]
    cap = " of a %s cap" % money(res["max_cost_usd"]) if res.get("max_cost_usd") else ""
    out = ["Last run: %s. Spent %s%s. Status: %s." % (res["run_at"], money(res["spent_usd"]), cap, res["status"])]
    if res.get("aborted"):
        out.append("Stopped early: %s. Cases that did not finish are marked %s." % (res["aborted"], NR))
    fetched = res.get("models_fetched_at", "not recorded")
    out += ["", "Model list read from OpenRouter at: %s." % fetched, ""]

    out += ["**Savings per model** (sum of all finished cases, 'best' vs 'default')", "",
            "| Vendor | Model | Default | Best | Saved | Cached share with best |", "|---|---|---|---|---|---|"]
    for m in models:
        pairs = [p for c in cases if (p := pair(rows, m["id"], c["id"]))]
        if not pairs:
            out.append("| %s | `%s` | %s | %s | %s | %s |" % (m["vendor"], m["id"], NR, NR, NR, NR))
            continue
        d, b = total([p[0] for p in pairs]), total([p[1] for p in pairs])
        inp = sum(p[1]["input_tokens"] for p in pairs)
        share = "%.0f%%" % (100.0 * sum(p[1]["cached_tokens"] for p in pairs) / inp) if inp else NR
        out.append("| %s | `%s` | %s | %s | %s | %s |" % (m["vendor"], m["id"], money(d), money(b), pct(d, b), share))

    out += ["", "**Savings per model and case** (percent saved)", "",
            "| Model | " + " | ".join(c["title"] for c in cases) + " |", "|---|" + "---|" * len(cases)]
    for m in models:
        cells = []
        for c in cases:
            p = pair(rows, m["id"], c["id"])
            cells.append(pct(p[0]["cost_usd"], p[1]["cost_usd"]) if p else NR)
        out.append("| `%s` | %s |" % (m["id"], " | ".join(cells)))

    out += ["", "**Savings per provider served** (average cost per call, same model and questions)", "",
            "| Provider | Model | Calls default / best | Avg default | Avg best | Saved |", "|---|---|---|---|---|---|"]
    for r in res.get("provider_rows", []):
        out.append("| %s | `%s` | %d / %d | %s | %s | %s |" % (
            r["provider"], r["model"], r["default_calls"], r["best_calls"],
            money(r["default_avg"]), money(r["best_avg"]), pct(r["default_avg"], r["best_avg"])))
    if not res.get("provider_rows"):
        out.append("| %s | | | | | |" % NR)

    out += ["", "**Cases**", "", "| Case | Questions | Prompt tokens per call (reported) |", "|---|---|---|"]
    for c in cases:
        out.append("| %s | %d | %s |" % (c["title"], c["questions"], c.get("avg_prompt_tokens") or NR))
    out += ["", "**default**: date and time at the top of the prompt, `provider.order` set, no `session_id`.  ",
            "**best**: stable text first, date and question last, `cache_control` where the provider needs it, "
            "`session_id` set, no `provider.order`.", ""]
    if res.get("errors"):
        out += ["Errors during the run: %d (first: %s)" % (len(res["errors"]), res["errors"][0]), ""]
    return "\n".join(out) + "\n"


def badge(res):
    ok = res.get("rows") and res.get("run_at")
    return {"schemaVersion": 1, "label": "last benchmark",
            "message": res["run_at"][:10] if ok else "no run yet", "color": "blue" if ok else "lightgrey"}


def write_all(res, readme=README, out_dir=RESULTS):
    os.makedirs(out_dir, exist_ok=True)
    md = render(res)
    with open(os.path.join(out_dir, "latest.json"), "w") as f:
        json.dump(res, f, indent=2); f.write("\n")
    with open(os.path.join(out_dir, "latest.md"), "w") as f:
        f.write("# Latest benchmark\n\n" + md)
    with open(os.path.join(out_dir, "badge.json"), "w") as f:
        json.dump(badge(res), f); f.write("\n")
    if os.path.exists(readme):
        text = open(readme).read()
        if START in text and END in text:
            text = re.sub(re.escape(START) + r".*?" + re.escape(END),
                          lambda _: START + "\n" + md + END, text, flags=re.S)
            open(readme, "w").write(text)
        else:
            print("README has no benchmark markers, left unchanged.", file=sys.stderr)


if __name__ == "__main__":
    path = os.path.join(RESULTS, "latest.json")
    write_all(json.load(open(path)) if os.path.exists(path) else {"status": "no run yet"})
    print("Rebuilt latest.md, badge.json and the README section.")
