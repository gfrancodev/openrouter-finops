<h1 align="center">openrouter-finops</h1>

<p align="center">Find what makes your OpenRouter bill bigger than it should be, price it with live data, and fix it.</p>

<p align="center">
  <a href="https://skills.sh/gfrancodev/openrouter-finops"><img alt="skills.sh" src="https://skills.sh/b/gfrancodev/openrouter-finops?style=for-the-badge" height="28"></a>
  <a href="LICENSE"><img alt="license: MIT" src="https://img.shields.io/badge/license-MIT-blue?style=for-the-badge&labelColor=000000" height="28"></a>
  <a href="https://www.python.org/downloads/"><img alt="python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-3776AB?style=for-the-badge&logo=python&logoColor=white&labelColor=000000" height="28"></a>
  <a href="https://github.com/gfrancodev/openrouter-finops/actions/workflows/benchmark.yml"><img alt="benchmark" src="https://img.shields.io/github/actions/workflow/status/gfrancodev/openrouter-finops/benchmark.yml?branch=main&label=benchmark&style=for-the-badge&labelColor=000000" height="28"></a>
</p>

If you call LLMs through [OpenRouter](https://openrouter.ai), a large system prompt and tool list is billed again on every turn unless the cache hits. A date at the top of the prompt, or a `provider.order` list that breaks sticky routing, is enough to miss it. Prices also move, so a figure you remembered last month is already wrong. A key with no limit turns that into a surprise bill.

One real snapshot: on 2026-12-01 at 17:36 (America/Sao_Paulo), the endpoints listed for `thinkingmachines/inkling-2-mini` ranged from $0.02625 to $0.15 per 1M input tokens, a 5.7x spread. That is list price, and it was already out of date the next day.

## Install

```bash
npx skills add gfrancodev/openrouter-finops
```

That installs the four skills into the current project. Add `-g` to install them for every project. Cursor, Claude Code and the other agents the [skills CLI](https://github.com/vercel-labs/skills) supports pick up a folder with a `SKILL.md`.

```bash
# One skill, one agent
npx skills add gfrancodev/openrouter-finops --skill openrouter-finops-audit -a cursor

# See what the repo ships, without installing
npx skills add gfrancodev/openrouter-finops --list
```

Then ask, in your own words:

- "Audit my project for OpenRouter cost leaks"
- "What does anthropic/claude-haiku-5.5 cost right now, including cache read and write?"
- "Simulate savings for a 200k prefix, 1000 calls/day"
- "Apply the audit findings" (you will see each diff and approve it before anything is written)

Core mode is the default. Ask for "full mode" when you want the longer lists.

## Skills

Usual order: audit, then simulate, then apply.

| Skill | What it does |
| --- | --- |
| [audit](skills/openrouter-finops-audit/SKILL.md) | Read-only scan for what breaks prompt caching or wastes tokens. Ten core checks; full mode runs 34 more. Every finding has `file:line` evidence. It never edits the project. |
| [pricing](skills/openrouter-finops-pricing/SKILL.md) | Current OpenRouter prices for models and providers, fetched at run time. USD per 1M tokens, stamped with the fetch time. A missing field is "not listed", never zero. |
| [simulate](skills/openrouter-finops-simulate/SKILL.md) | Cost without a cache, with a warm cache, and in the worst case, with the formula and the substituted numbers. |
| [apply](skills/openrouter-finops-apply/SKILL.md) | Turns audit findings into diffs and waits for a yes before writing anything, then checks the change against real usage fields. |

## Benchmark

A workflow measures whether the fix saves money. On every change to the skills or the benchmark it takes the current flagship of Anthropic, OpenAI, Google and DeepSeek, runs three cases (support Q&A over a long manual, an agent with a large tool list, a long codebase with follow-up questions), and compares two request shapes. All case content is fictional.

<!-- BENCHMARK:START -->
Last run: 2026-12-02 00:02 UTC (UTC+0000). Spent $3.31 of a $5.00 cap. Status: complete.

Model list read from OpenRouter at: 2026-12-01 23:55:02 +0000.

**Savings per model** (sum of all finished cases, 'best' vs 'default')

| Vendor | Model | Default | Best | Saved | Cached share with best |
|---|---|---|---|---|---|
| anthropic | `anthropic/claude-fable-5.2` | $1.15 | $0.3542 | 69% | 82% |
| openai | `openai/gpt-6.2-astra` | $0.8216 | $0.1955 | 76% | 82% |
| google | `google/gemini-4-neon` | $0.3576 | $0.3563 | 0% | 0% |
| deepseek | `deepseek/deepseek-v4-pro-0813` | $0.0617 | $0.0146 | 76% | 82% |

**Savings per model and case** (percent saved)

| Model | Support Q&A over a long manual | Agent with a large stable tool list | Long codebase context with follow-up questions |
|---|---|---|---|
| `anthropic/claude-fable-5.2` | 74% | 68% | 67% |
| `openai/gpt-6.2-astra` | 77% | 76% | 75% |
| `google/gemini-4-neon` | -0% | -0% | 1% |
| `deepseek/deepseek-v4-pro-0813` | 78% | 75% | 76% |

**Savings per provider served** (average cost per call, same model and questions)

| Provider | Model | Calls default / best | Avg default | Avg best | Saved |
|---|---|---|---|---|---|
| Anthropic | `anthropic/claude-fable-5.2` | 18 / 18 | $0.0640 | $0.0197 | 69% |
| DeepSeek | `deepseek/deepseek-v4-pro-0813` | 18 / 18 | $0.0034 | $0.0008 | 76% |
| Google | `google/gemini-4-neon` | 0 / 18 | not reported | $0.0198 | not reported |
| Google AI Studio | `google/gemini-4-neon` | 18 / 0 | $0.0199 | not reported | not reported |
| OpenAI | `openai/gpt-6.2-astra` | 18 / 18 | $0.0456 | $0.0109 | 76% |

**Cases**

| Case | Questions | Prompt tokens per call (reported) |
|---|---|---|
| Support Q&A over a long manual | 6 | 6031 |
| Agent with a large stable tool list | 6 | 4703 |
| Long codebase context with follow-up questions | 6 | 5755 |

**default**: date and time at the top of the prompt, `provider.order` set, no `session_id`.  
**best**: stable text first, date and question last, `cache_control` where the provider needs it, `session_id` set, no `provider.order`.

<!-- BENCHMARK:END -->

Run it yourself (Python 3.9 or later, no install). The dry run sends nothing and prints the picked models, their prices and the estimated cost:

```bash
python3 benchmark/benchmark.py                              # dry run, free
export OPENROUTER_API_KEY=...                               # your shell only; never written to disk
python3 benchmark/benchmark.py --yes --max-cost 5           # live run, stops before spending more than $5
```

How the models are picked, the cases, and the workflow secret are in [benchmark/README.md](benchmark/README.md).

## License

This project is licensed under the [MIT License](LICENSE).
