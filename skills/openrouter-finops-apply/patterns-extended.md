# Extended fix patterns (11)

Used by `openrouter-finops-apply` only in **full mode**. Same format and rules as `patterns.md`. Every `<source>`
carries `doc-date`, `doc-date-basis` and `fetched`.

---

<pattern id="P07" fixes="C05,C06" risk="low">
  <name>Choose the cache TTL on purpose (Anthropic)</name>
  <before>Default 5 minutes with gaps of 5 to 60 minutes (every call a cold start), or `ttl: "1h"` on rarely reused prefixes.</before>
  <after>
For gaps longer than 5 minutes and shorter than 1 hour, with real reuse:
```json
{ "cache_control": { "type": "ephemeral", "ttl": "1h" } }
```
For reuse within minutes, keep the default `{ "type": "ephemeral" }`. Decide with `openrouter-finops-simulate` (formulas F07), not by feel.
  </after>
  <verify>`cache_write_tokens` shows up once per hour of sustained use, not on every call. Measure over a day.</verify>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" section="Cache TTL Options" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</pattern>

<pattern id="P08" fixes="C08" risk="low">
  <name>Gemini: stable system prompt, dynamic tail in a later user message</name>
  <before>`cache_control` in the first system message, with dynamic text appended after it in the same message.</before>
  <after>Keep the system message fully stable and put `cache_control` on its stable block. Move the dynamic segment into a later `user` message.</after>
  <verify>The system message is identical across calls; the dynamic data appears only in `user` messages.</verify>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" section="Gemini: System Message Caching Example, note on systemInstruction" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</pattern>

<pattern id="P09" fixes="C07,C05" risk="low">
  <name>OpenAI GPT-5.6 and later: turn caching off for one-shot prompts, or pick a TTL</name>
  <before>One-shot prompts of 1,024 tokens or more with automatic caching (billed as a write at 1.25x input, never read).</before>
  <after>
Turn it off for the request:
```json
{ "model": "<openai model>", "prompt_cache_options": { "mode": "explicit" }, "messages": [ "..." ] }
```
with no `prompt_cache_breakpoint` on any block. Explicit mode disables OpenAI's automatic breakpoints; with none set, the request has no cacheable prefix, so it bills the plain input rate and `cache_write_tokens` reads 0.
To cache deliberately, mark the end of the reusable prefix:
```json
{ "type": "text", "text": "<REUSABLE_PREFIX>", "prompt_cache_breakpoint": { "mode": "explicit", "ttl": "12h" } }
```
`ttl` is `"30m"` (default) or `"12h"`; the 12 hour write is billed higher than the 30 minute one (the doc: 2.5x vs 1.25x input; use the fetched price fields). Only OpenAI GPT-5.6 and newer support explicit caching.
  </after>
  <verify>For the disabled case `cache_write_tokens` is 0. For the cached case: written on the first call, `cached_tokens` greater than 0 afterwards.</verify>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" section="OpenAI: Explicit prompt caching, Disabling prompt caching" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</pattern>

<pattern id="P11" fixes="C15" risk="low">
  <name>Keep the model slug constant inside a conversation</name>
  <before>Turn 1 `vendor/model`, turn 2 `vendor/model:nitro`, or a `~...-latest` alias that can move.</before>
  <after>Choose the model (and any suffix) when the conversation starts and keep it for every turn. Pin a concrete slug instead of an alias if the alias can resolve differently during a conversation.</after>
  <verify>Log the request `model` and the response `model` on every turn (P18); they do not change inside a conversation.</verify>
  <source url="https://openrouter.ai/docs/guides/best-practices/latency-and-performance.md" section="Recipe 3, rule 3" doc-date="2026-11-11" doc-date-basis="last-updated" fetched="2026-12-01"/>
</pattern>

<pattern id="P12" fixes="C16,C34" risk="behavior">
  <name>Tool-heavy agents: keep the provider stable and the prefix small</name>
  <before>Default routing on a tool-calling loop with a large tool list; cache misses in the middle of conversations.</before>
  <after>
Option A, opt out of Auto Exacto (also gives price-sorted routing, see P14 for its trade-offs):
```json
{ "provider": { "sort": "price" } }
```
or append `:floor` to the slug. Option B, keep Auto Exacto and shrink the prefix: register the `openrouter:tool_search` server tool and set `defer_loading: true` on all but the most-used tools, so only loaded tools enter the prefix. The tool_search page documents the exact request shape: https://openrouter.ai/docs/guides/features/server-tools/tool-search.md
  </after>
  <verify>Run a loop of at least 10 tool turns and log `cached_tokens` per turn (P18). Compare the share of turns with hits before and after. Docs conflict on whether Auto Exacto can move the provider: this measurement decides.</verify>
  <source url="https://openrouter.ai/docs/guides/routing/auto-exacto.md" section="Interaction with Prompt Caching; Opting out" doc-date="2026-11-19" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/best-practices/latency-and-performance.md" section="Recipe 3, rule 5" doc-date="2026-11-11" doc-date-basis="last-updated" fetched="2026-12-01"/>
</pattern>

<pattern id="P20" fixes="C17" risk="behavior">
  <name>Change effort mid-conversation without breaking the cache</name>
  <before>Request-level `reasoning.effort` raised for one hard turn and lowered again.</before>
  <after>On the models the doc lists as supporting it, send the change as an item in the conversation history, placed directly before the user turn it applies to, and keep it at the same position in every later request. The shapes differ per API (Responses `configuration_update` item; a content-less system message on Chat Completions and Messages). Read the exact shape in the doc before writing it; do not guess it. Not accepted on the Batch API, with `reasoning.mode: "pro"`, or with Responses `truncation: "auto"`.</after>
  <verify>`cached_tokens` stays high on the turn after an effort change.</verify>
  <source url="https://openrouter.ai/docs/guides/best-practices/reasoning-tokens.md" section="Changing Effort Mid-Conversation" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
</pattern>

<pattern id="P14" fixes="C19,C20,C22" risk="behavior">
  <name>Price-first routing for latency-tolerant traffic</name>
  <before>Default routing (balances effective price, throughput, latency, reliability, quality) on bulk jobs where nobody waits.</before>
  <after>
Pick one:
```json
{ "provider": { "sort": "price" } }
```
or the slug suffix `:floor` (price sort plus flex tier eligibility; flex means lower price and lower processing priority). Add a floor on speed if the jobs still need to finish:
```json
{ "provider": { "sort": "price", "preferred_min_throughput": { "p90": 40 } } }
```
Hard price ceiling (USD per 1M tokens; the request FAILS if no provider is cheaper):
```json
{ "provider": { "max_price": { "prompt": 1, "completion": 2 } } }
```
Across several acceptable models, take the cheapest endpoint anywhere:
```json
{ "models": ["<model-a>", "<model-b>"], "provider": { "sort": { "by": "price", "partition": "none" } } }
```
  </after>
  <verify>Compare cost per task and failure rate before and after for a day (simulate F11, F12). Trade-offs to tell the user: an explicit sort bypasses the new default router and Auto Exacto, so tool-call quality can drop and retries can eat the saving; the announcement measured +6.0% cost for the default router on one sample, which is one data point. `preferred_*` fields only reorder and never block a request; `max_price` can block it. Whether `max_price` compares list or effective price is not documented.</verify>
  <source url="https://openrouter.ai/docs/guides/routing/provider-selection.md" section="Provider Sorting, Floor Price Shortcut, Performance Thresholds, Max Price" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/routing/model-variants/floor.md" doc-date="2026-10-16" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/blog/announcements/how-we-rebuilt-provider-routing/" doc-date="2026-10-28" doc-date-basis="published" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/best-practices/latency-and-performance.md" section="Recipe 2" doc-date="2026-11-11" doc-date-basis="last-updated" fetched="2026-12-01"/>
</pattern>

<pattern id="P15" fixes="C20" risk="behavior">
  <name>Pay for speed only where speed has value</name>
  <before>`:nitro`, `sort: "throughput"` or `service_tier: "priority"` applied to every request.</before>
  <after>Keep `:nitro` or a throughput sort for interactive, user-facing calls. Use a soft bound for the rest, which only reorders: `{ "provider": { "preferred_max_latency": { "p90": 2.5 } } }`. Background calls go to P14 or P17.</after>
  <verify>Interactive paths keep their latency; background paths no longer bill priority rates (service tiers: billing follows the tier that served the request).</verify>
  <source url="https://openrouter.ai/docs/guides/routing/model-variants/nitro.md" doc-date="2026-09-30" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/best-practices/latency-and-performance.md" section="Quick Reference Summary" doc-date="2026-11-11" doc-date-basis="last-updated" fetched="2026-12-01"/>
</pattern>

<pattern id="P16" fixes="C23,C24" risk="behavior">
  <name>Cost-aware fallbacks</name>
  <before>`models` list ends in a dearer model, or a `:free` model followed by a paid one, with no logging of which model answered.</before>
  <after>
Order fallbacks so a fallback is never silently much dearer than the primary, or accept the cost knowingly. To keep a request free, list only `:free` models. Log the response `model` (P18). On the Anthropic Messages API use `fallbacks`:
```json
{ "model": "<primary>", "max_tokens": 1024, "fallbacks": [ { "model": "<fallback>" } ], "messages": [ "..." ] }
```
Each entry takes only `model`; at most 3 entries; do not combine with `models`.
  </after>
  <verify>Alert if the response `model` differs from the primary by more than an expected share of calls.</verify>
  <source url="https://openrouter.ai/docs/guides/routing/model-fallbacks.md" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
</pattern>

<pattern id="P17" fixes="C39,C40" risk="behavior">
  <name>Flex tier and batch for work that can wait</name>
  <before>Overnight or bulk jobs on standard synchronous endpoints.</before>
  <after>
Flex tier, where an endpoint offers it (check the model's endpoint listing for a flex tag):
```json
{ "service_tier": "flex" }
```
or `:floor`. Batch, for work that can wait up to 24 hours: use the model's normal slug in a batch (the model must have a batch variant, otherwise the API returns 400); `completion_window` accepts only `"24h"`. For Anthropic batches sharing a prefix, warm the cache with one sync request or use 1 hour breakpoints, because lines can run concurrently and in any order.
  </after>
  <verify>Check the billed tier in the response and the cost per job. Read the Batch API docs for the exact request shape before writing code: https://openrouter.ai/docs/batch-quickstart.md</verify>
  <source url="https://openrouter.ai/docs/guides/features/service-tiers.md" doc-date="2026-11-19" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/batch-quickstart.md" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" section="Caching in the Batch API" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</pattern>

<pattern id="P21" fixes="C21" risk="behavior">
  <name>Remove the deprecated :extended suffix</name>
  <before>Slug `vendor/model:extended`.</before>
  <after>Use the base slug and pick a model whose standard `context_length` fits the input (listed per model in the models API). No replacement variant exists.</after>
  <verify>The call returns a normal response instead of a no-endpoint error.</verify>
  <source url="https://openrouter.ai/docs/guides/routing/model-variants/extended.md" doc-date="2026-08-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
</pattern>

