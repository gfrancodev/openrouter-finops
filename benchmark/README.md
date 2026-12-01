# Benchmark

Compares two request shapes on the same questions, for the current flagship model of four vendors, over three cases. Python 3.9 or later, standard library only.

## Files

- `benchmark.py`: picks the models, builds the requests, runs them, writes the results.
- `report.py`: turns the results into `results/latest.md`, `results/latest.json`, `results/badge.json` and the README section.
- `cases/*.xml`: the three cases. Each has a `<system>` text, an optional `<context>` (a long document or code), an optional `<tools>` list (JSON) and a few `<q>` questions. All content is fictional and labeled so.
- `models.json`: small config. `pin` forces one model id for a vendor, `order` forces the provider list used by `default`. `last_picked` records the last dry run (`--write-models`).
- `results/`: written by the workflow on a live run (`latest.md`, `latest.json`, `badge.json`). It is not kept in the tree beforehand. The workflow's first matrix run replaces the README section with the full tables.

## The two configs

| | default | best |
|---|---|---|
| Prompt order | date and time first, then the stable text | stable text first, date and question last |
| `provider.order` | set (lab's own endpoint, then one more) | not set |
| `session_id` | not set | set |
| `cache_control` | none | on the stable block, for vendors that need it (Anthropic). OpenAI, Google and DeepSeek cache by themselves. |

The `best` prompt starts with a per-run id, so one run never reads the cache written by an earlier run.

## How the models are picked

At run time, from the free `GET /api/v1/models`. For each vendor: text-only models, no `:` variant, no alias, no vision, preview or free ones, created within 120 days of that vendor's newest model. Of those, keep the ones priced at least half of the dearest, then take the newest (a plain model wins over its `-pro` sibling). Set `pin` in `models.json` to override. The ids that really ran are written in `results/latest.md`.

## Cost

Run the dry run first: it prints the picked models with their prices, a per-case estimate, the maximum cost of the full matrix and a rough expected cost. `--max-cost` (default 5) stops the run before any call that could pass it. Models with mandatory reasoning use the lowest effort and a larger `max_tokens`, which raises the maximum but rarely the real cost.

Provider served comes from the response (`X-OpenRouter-Metadata` header, then the `provider` field). If neither is present the table says "not reported".

## Workflow

`.github/workflows/benchmark.yml` runs on pushes to `main` that touch `skills/**` or `benchmark/**` (not `benchmark/results/**`), and by hand with a `max_cost` input (default 5). It needs the repository secret `OPENROUTER_API_KEY`, and then commits `README.md` and `benchmark/results/` with `[skip ci]`. Pull requests only run the cheap lint job. If `main` is protected, allow the Actions bot to push, or run the workflow on a branch.

## Badges

The README badge row points at `gfrancodev/openrouter-finops`. Shields badges use `style=for-the-badge` and `labelColor=000000`, height 28. The skills.sh badge is `https://skills.sh/b/gfrancodev/openrouter-finops?style=for-the-badge`.
