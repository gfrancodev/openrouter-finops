# Extended checks (34)

Used by `openrouter-finops-audit` only in **full mode**. Core checks are in `checks.md`. Same format, same ids, same
rules for `severity`, `basis`, `fix`, `detect`, and for the `doc-date`, `doc-date-basis` and `fetched` attributes on every
`<source>` and `<claim>`. Fix ids may point to `../openrouter-finops-apply/patterns-extended.md`.

Report a finding only with `file:line` evidence you actually read.

---

<check id="C03" area="cache" severity="medium" basis="derived">
  <detect>Prompt parts assembled non-deterministically before the stable portion ends: shuffled or randomly sampled few-shot examples, retrieved chunks ordered by score ahead of static instructions, unordered maps serialized into the prompt, per-call random seeds or nonces in text.</detect>
  <why>Follows from byte-identical-prefix matching (C01, C02). The docs do not list these cases; they are applications of the same rule.</why>
  <fix>P01, P03</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/latency-and-performance.md" doc-date="2026-11-11" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C04" area="cache" severity="info" basis="doc">
  <detect>A cache marker or an expectation of caching on a prefix shorter than the model's minimum cacheable size. Estimate the prefix tokens from the text size.</detect>
  <why>"Prompts shorter than these minimums will not be cached." Minimums in the docs: Anthropic 512, 1,024, 2,048 or 4,096 tokens depending on the model (the doc lists the models); OpenAI 1,024; Gemini 2.5 Flash 1,024 and Gemini 2.5 Pro 4,096. Short prompts get no discount and no write charge, so effort spent on them is wasted, and projected savings are zero.</why>
  <fix>None. Remove the expectation from any savings estimate, or lengthen the stable prefix only if it is useful content.</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C05" area="cache" severity="high" basis="doc+derived">
  <detect>Typical gap between calls on the same prefix longer than the provider's cache lifetime: Anthropic 5 minutes by default; Gemini explicit 5 minutes (doc: the TTL does not update); Gemini implicit 3-5 minutes on average; OpenAI explicit 30 minutes; Alibaba 5 minutes. Evidence: schedulers, cron intervals, queue consumers, human think time, sleep or backoff between calls.</detect>
  <why>Every call becomes a cold start. Where a write costs more than input (Anthropic 1.25x in the docs), this is MORE expensive than not caching (formulas F04). Where writes are free, it is only a missed saving.</why>
  <fix>P07 (longer TTL where offered), or batch calls that share a prefix closer together, or drop the cache marker if reuse is rare (P09 for OpenAI).</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C06" area="cache" severity="medium" basis="doc+derived">
  <detect>Anthropic cache with `"ttl": "1h"` on traffic that is NOT reused within the hour, or the default 5 minute TTL on traffic with gaps of 5 to 60 minutes.</detect>
  <why>The 1 hour write costs 2x input vs 1.25x for 5 minutes. It pays only when the longer life avoids repeated writes (formulas F07). Use the fetched write fields, not these multipliers.</why>
  <fix>P07</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" section="Cache TTL Options" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C07" area="cache" severity="medium" basis="doc">
  <detect>Prompts of 1,024 tokens or more sent to OpenAI GPT-5.6 or later that are sent only once (one-shot jobs, unique documents, batch lines with unique prefixes) with automatic caching left on.</detect>
  <why>"GPT-5.6 and later bill cache writes at 1.25x the input price whether or not the cached prefix is ever read again, so a prompt of 1024 tokens or more that is only sent once costs more with caching on than off." The doc explains how to turn it off per request. Models before GPT-5.6 have no write charge.</why>
  <fix>P09</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" section="OpenAI, Disabling prompt caching" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C08" area="cache" severity="medium" basis="doc">
  <detect>Gemini model with `cache_control` in the first system or developer message, followed by dynamic text in that same message.</detect>
  <why>"cache_control inside the first system or developer message can cache the normalized system prompt, but it cannot preserve an uncached dynamic tail inside that same message." Cached Gemini content treats the system instruction as immutable. Only the last breakpoint is used for Gemini.</why>
  <fix>P08</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" section="Google Gemini" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C11" area="cache" severity="low" basis="doc">
  <detect>More than four explicit Anthropic `cache_control` breakpoints in one request.</detect>
  <why>"There is a limit of four explicit breakpoints." The doc recommends reserving breakpoints for large bodies of text. (Gemini has no limit but uses only the last one.)</why>
  <fix>P06</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C12" area="cache" severity="medium" basis="doc">
  <detect>Responses API calls (`/api/v1/responses`) that put Anthropic-style per-block `cache_control` inside `input` items, or expect a per-breakpoint `ttl`.</detect>
  <why>"Anthropic-style per-block cache_control inside input items is not exposed through the Responses API." Use top-level `cache_control` (automatic caching), or OpenAI's per-block `prompt_cache_breakpoint`, which OpenRouter converts to a default `cache_control` breakpoint on Anthropic or Google. `prompt_cache_breakpoint` has no TTL toward Anthropic or Google. For a TTL, use Chat Completions or the Anthropic Messages API.</why>
  <fix>P05, P06</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" section="Anthropic Claude notes, OpenAI explicit caching notes" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C15" area="routing" severity="medium" basis="doc">
  <detect>The model slug or a variant suffix changing within one conversation: switching models per turn, adding or dropping `:nitro`, `:floor` or `:exacto` between turns, a `~vendor/name-latest` alias that can resolve differently.</detect>
  <why>Latency doc: "Changing from `~anthropic/claude-sonnet-latest` to `~anthropic/claude-sonnet-latest:nitro` mid-conversation invalidates the sticky key." Sticky routing is tracked per account, per model and per conversation. A different model has a different cache anyway.</why>
  <fix>P11</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/latency-and-performance.md" section="Recipe 3, rule 3" doc-date="2026-11-11" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C16" area="routing" severity="medium" basis="doc">
  <detect>Tool-calling agent loops with large tool definitions, default routing (no explicit sort), no price sort or `:floor`.</detect>
  <why>Auto Exacto runs by default on tool-calling requests and "may deprioritize that pinned provider mid-session", which "can cause cache misses mid-conversation". The docs conflict on whether stickiness holds, see the conflict element. Verify with `cached_tokens` across a long tool loop. Options in the Auto Exacto doc: opt out with `sort: "price"` or `:floor`, or shrink the cached prefix with Tool Search (`defer_loading: true`).</why>
  <conflict topic="auto-exacto-vs-sticky-routing">
    <claim url="https://openrouter.ai/docs/guides/routing/provider-selection.md" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01">Follow-up requests in a conversation stay with the same provider while its prompt cache is warm.</claim>
    <claim url="https://openrouter.ai/blog/announcements/how-we-rebuilt-provider-routing/" doc-date="2026-10-28" doc-date-basis="published" fetched="2026-12-01">Same stickiness statement (announcement of 28 Oct 2026).</claim>
    <claim url="https://openrouter.ai/docs/guides/routing/auto-exacto.md" doc-date="2026-11-19" doc-date-basis="last-updated" fetched="2026-12-01">Auto Exacto may deprioritize the pinned provider mid-session on tool-calling requests.</claim>
    <claim url="https://openrouter.ai/docs/guides/best-practices/latency-and-performance.md" doc-date="2026-11-11" doc-date-basis="last-updated" fetched="2026-12-01">Auto Exacto can also change providers mid-session on tool-calling requests, overriding sticky routing.</claim>
    <newest>provider-selection.md (doc-date 2026-11-25) is the newest of the four, and it does not mention the Auto Exacto exception.</newest>
    <handling>Warn the user that the newest page is silent on the exception. Treat Auto Exacto as able to move a tool-calling session, and verify with `cached_tokens` across a long tool loop.</handling>
  </conflict>
  <fix>P12</fix>
  <source url="https://openrouter.ai/docs/guides/routing/auto-exacto.md" section="Interaction with Prompt Caching" doc-date="2026-11-19" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/best-practices/latency-and-performance.md" doc-date="2026-11-11" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C17" area="routing" severity="medium" basis="doc">
  <detect>`reasoning.effort` (or `output_config.effort` on the Messages API) changed between turns of one conversation, for example high for a hard turn and low afterwards.</detect>
  <why>"Request-level effort applies to the whole conversation, so raising it for one hard turn and lowering it again on the next changes the request prefix and invalidates the prompt cache." Some models accept an effort change as an item in the conversation history instead, which keeps the cache warm (the doc lists the supported models and says support is per model and growing).</why>
  <fix>P20</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/reasoning-tokens.md" section="Changing Effort Mid-Conversation" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C18" area="routing" severity="low" basis="doc">
  <detect>`only` with a single provider, long `ignore` lists, or account-wide allowed or ignored providers narrowing the pool.</detect>
  <why>Docs warn that allowing only some providers or ignoring several "may significantly reduce fallback options and limit request recovery". Fewer candidates also means less room for price competition. If an account-wide allowed list is set, the request-level `only` narrows within it, and no match means a 404.</why>
  <fix>P10</fix>
  <source url="https://openrouter.ai/docs/guides/routing/provider-selection.md" section="Allowing Only Specific Providers, Ignoring Providers" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>


## Area: price routing and variants

<check id="C19" area="routing-cost" severity="info" basis="doc">
  <detect>Cost-sensitive, latency-tolerant traffic (batch-like jobs, background agents, bulk classification) on default routing.</detect>
  <why>Since the 28 Oct 2026 announcement, default routing balances effective price, throughput, TTFT, rate limits, reliability and quality, not price alone. OpenRouter's own experiment (open-source models, one week) measured cost per request +6.0% with faster and more reliable service. For jobs where speed does not matter, an explicit price sort restores price-only routing. Trade-off: it bypasses the quality signals, and it bypasses Auto Exacto for tool calls (C16), so retries can eat the saving (formulas F12).</why>
  <fix>P14</fix>
  <source url="https://openrouter.ai/blog/announcements/how-we-rebuilt-provider-routing/" doc-date="2026-10-28" doc-date-basis="published" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/routing/provider-selection.md" section="Default Routing" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C20" area="routing-cost" severity="medium" basis="doc">
  <detect>`:nitro` suffix, `provider.sort` of `throughput` or `latency`, `service_tier` of `priority` or `fast`, or a workspace default tier of priority, on traffic where nobody waits for the answer.</detect>
  <why>`:nitro` sorts by throughput and admits priority tier endpoints, and a request served by a priority endpoint "is charged that endpoint's priority pricing". Billing follows the tier that actually served the request. Use it only where latency has value.</why>
  <fix>P14, P15</fix>
  <source url="https://openrouter.ai/docs/guides/routing/model-variants/nitro.md" doc-date="2026-09-30" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/features/service-tiers.md" doc-date="2026-11-19" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C21" area="correctness" severity="high" basis="doc">
  <detect>A model slug ending in `:extended`.</detect>
  <why>"The `:extended` variant is deprecated and no model on OpenRouter currently offers it. Requests to a model:extended slug have no endpoints to route to and will fail." Failing calls may be retried or fall back to a dearer model.</why>
  <fix>P21</fix>
  <source url="https://openrouter.ai/docs/guides/routing/model-variants/extended.md" doc-date="2026-08-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C22" area="routing-cost" severity="info" basis="doc">
  <detect>`:exacto` on workloads that do not call tools, or on cost-driven bulk traffic.</detect>
  <why>Exacto is quality-first provider sorting for tool-calling reliability, "for quality-sensitive, agentic workflows where tool-calling accuracy and reliability matter more than raw cost efficiency". Standard routing "primarily favors lower-cost providers" (the doc's wording, from before the October 2026 routing change; see C19). An explicit price, throughput or latency sort takes precedence over it. Auto Exacto already applies on tool-calling requests, so the suffix is only needed when you want it explicit.</why>
  <fix>P14</fix>
  <source url="https://openrouter.ai/docs/guides/routing/model-variants/exacto.md" doc-date="2026-11-19" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C23" area="routing-cost" severity="medium" basis="doc">
  <detect>`models` arrays (or `fallbacks` on the Messages API) where a fallback is a dearer model than the primary, a `:free` model followed by a paid one, or fallbacks used to hide repeated failures.</detect>
  <why>"Requests are priced using the model that was ultimately used." A `:free` model followed by a paid model bills the paid price on fallback. Any error can trigger the fallback: context length validation, moderation flags, rate limits, downtime. A silent switch to a dearer model is a cost event, and a model switch is a cold cache (C15).</why>
  <fix>P16</fix>
  <source url="https://openrouter.ai/docs/guides/routing/model-fallbacks.md" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C24" area="correctness" severity="low" basis="doc">
  <detect>Anthropic Messages API (`/api/v1/messages`) calls using `fallbacks` that carry per-attempt overrides (`max_tokens`, `thinking`, `speed`, `output_config`), more than 3 entries, or both `fallbacks` and `models`.</detect>
  <why>Each `fallbacks` entry accepts only `model`; per-attempt overrides are rejected with 400; at most 3 entries; combining with `models` returns 400. A failing request wastes a round trip and may hide the intended fallback.</why>
  <fix>P16</fix>
  <source url="https://openrouter.ai/docs/guides/routing/model-fallbacks.md" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C25" area="routing-cost" severity="info" basis="doc">
  <detect>`require_parameters: true`, `data_collection: "deny"`, `zdr: true`, `quantizations`, account-level ZDR or allowlists, guardrail provider lists.</detect>
  <why>Each filter shrinks the set of eligible endpoints, which can remove the cheapest ones. They are often required, so do not remove them. Note them as a cost driver and check the price spread (pricing skill, step S5). BYOK does not exempt an endpoint from `data_collection` or ZDR rules.</why>
  <fix>None by default. Report as context.</fix>
  <source url="https://openrouter.ai/docs/guides/routing/provider-selection.md" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/overview/auth/byok.md" section="BYOK with Data Policies" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C26" area="routing-cost" severity="info" basis="doc">
  <detect>Mixed traffic (easy and hard requests) all sent to one top-tier model, with no router in use.</detect>
  <why>Routers pick the model per request using live price, cache status and benchmark results and "don't add a routing fee": you pay the serving model's price. `openrouter/auto` for mixed traffic, `openrouter/auto-code` for coding agents; compare routers on https://openrouter.ai/benchmarks/routers. This is an opportunity, not a defect: routers change the model between requests, which interacts with caching (sticky routing reuses the resolved model on a best-effort basis), and they can be restricted by guardrails, ZDR, provider restrictions, BYOK keys and model lists. `X-OpenRouter-Metadata: enabled` shows which model served and why.</why>
  <fix>None automatic. Suggest a trial with measurement.</fix>
  <source url="https://openrouter.ai/docs/guides/routing/routers/overview.md" doc-date="2026-11-18" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C27" area="opportunity" severity="info" basis="derived">
  <detect>Direct calls to a model provider's own API (for example OpenAI, Anthropic or Google endpoints) in a project that could use OpenRouter.</detect>
  <why>Possible benefits supported by the docs: automatic failover between providers and models, one place for spend caps and budgets, provider choice for models hosted by several providers, sticky routing for caches. The docs read here do not show that OpenRouter is cheaper than calling the provider directly, and do not cover credit purchase fees. Never state a saving for the switch itself.</why>
  <fix>None automatic. Offer a price comparison for the specific models (pricing skill) and let the user decide.</fix>
  <source url="https://openrouter.ai/docs/guides/routing/model-fallbacks.md" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/best-practices/capping-shared-agent-keys.md" doc-date="2026-11-11" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C30" area="reasoning" severity="low" basis="doc">
  <detect>`reasoning.exclude: true` (or `include_reasoning: false`) used as a cost measure.</detect>
  <why>"The model will still use reasoning, but it won't be returned in the response. The tokens are still billed." It does not save money. `exclude` is honored on Chat Completions only.</why>
  <fix>P13 (use effort or max_tokens to reduce spend)</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/reasoning-tokens.md" section="Excluding Reasoning Tokens" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C31" area="correctness" severity="low" basis="doc">
  <detect>`effort: "none"` or `enabled: false` sent to a model whose `reasoning.mandatory` is true; an effort value not in `reasoning.supported_efforts`.</detect>
  <why>The doc: for mandatory models that you should "not send `effort: "none"`" because the model rejects it. An unsupported effort on a model that takes per-item updates is rejected with 400. Failed calls are wasted time and retries.</why>
  <fix>P13</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/reasoning-tokens.md" section="Discovering per-model reasoning options" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C32" area="reasoning" severity="low" basis="doc">
  <detect>Large fixed reasoning budgets (`reasoning.max_tokens` in the tens of thousands) or `effort: "high"`, `"xhigh"` or `"max"` on every call; Gemini 3 and newer models with `reasoning.max_tokens` used as if it were a hard limit; `reasoning.mode: "pro"` by default.</detect>
  <why>The effort percentages allocate part of the output limit (max and xhigh about 95%, high 80%, medium 50%, low 20%, minimal 10%). For Anthropic the budget is capped at 128,000 and floored at 1,024. For Gemini 3 and newer, Google decides token use from `thinkingLevel`, so `max_tokens` gives no precise control. Pro mode bills at the same per-token rate but "typically consumes more tokens".</why>
  <fix>P13</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/reasoning-tokens.md" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C33" area="reasoning" severity="low" basis="doc">
  <detect>`x-anthropic-beta: interleaved-thinking-2025-05-14` enabled on cost-sensitive tool loops.</detect>
  <why>Tool calling doc: "Interleaved thinking increases token usage and response latency. Consider your budget and performance requirements when enabling this feature." The provider-selection doc also warns beta features may change or be deprecated.</why>
  <fix>None automatic. Ask whether the quality gain is needed.</fix>
  <source url="https://openrouter.ai/docs/guides/features/tool-calling-best-practices.md" doc-date="2026-12-01" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/routing/provider-selection.md" section="Anthropic Beta Features" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C34" area="tools" severity="medium" basis="doc">
  <detect>Agents registering many tools (the docs' example is 80 or more) and sending all definitions on every turn.</detect>
  <why>Agent harnesses "send 20,000 to 90,000+ input tokens per turn, often dominated by tool definitions". That prefix is paid on every cold start. The latency doc recommends the `openrouter:tool_search` server tool with `defer_loading: true` on all but the most-used tools so only loaded tools enter the prefix.</why>
  <fix>P12</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/latency-and-performance.md" section="Recipe 3, rule 5" doc-date="2026-11-11" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>


## Area: BYOK, keys and spend caps (mostly account settings, not code)

<check id="C35" area="byok" severity="medium" basis="doc">
  <detect>BYOK in use (provider keys added to OpenRouter), or code and docs that mention "bring your own key".</detect>
  <why>The fee is 5% of what the same model and provider would cost on OpenRouter, deducted from credits. The free allowance is plan-dependent and measured in list-price inference cost (Pay-as-you-go: $25,000 per month). By default, when your key fails or the model is outside the key's model filter, OpenRouter falls back to its own shared capacity and spends credits. A key can be set to never use shared capacity.</why>
  <fix>P19 (settings checklist, no code)</fix>
  <source url="https://openrouter.ai/docs/guides/overview/auth/byok.md" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C37" area="caps" severity="high" basis="doc">
  <detect>Shared agent keys created as workspace-owned keys (no creator), relying on member guardrails for limits.</detect>
  <why>"A workspace-owned key has no creator, so no member guardrail is ever looked up for it." Controls that do apply: the workspace default guardrail, a guardrail assigned directly to the key, the workspace budget, and the key's own credit limit.</why>
  <fix>P19</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/capping-shared-agent-keys.md" section="Why a Shared Key Looks Uncapped" doc-date="2026-11-11" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C38" area="caps" severity="low" basis="doc">
  <detect>Several teams with separate budget needs sharing one workspace.</detect>
  <why>"There is no way today to give two teams inside the same workspace separate pooled budgets." Use one workspace per team.</why>
  <fix>P19</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/capping-shared-agent-keys.md" doc-date="2026-11-11" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>


## Area: opportunities (no defect)

<check id="C39" area="opportunity" severity="info" basis="doc">
  <detect>Background or offline work (nightly jobs, bulk enrichment) running synchronously on standard tier.</detect>
  <why>Flex tier is "lower price; lower processing priority", requested with `service_tier: "flex"` or by `:floor` where a flex endpoint wins on price. Billing follows the tier that actually served the request. Check the model's listed endpoints for a flex tag.</why>
  <fix>P17</fix>
  <source url="https://openrouter.ai/docs/guides/features/service-tiers.md" doc-date="2026-11-19" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/routing/model-variants/floor.md" doc-date="2026-10-16" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C40" area="opportunity" severity="info" basis="observed">
  <detect>Work that can wait up to 24 hours and runs on standard endpoints, on models that have a `:batch` entry.</detect>
  <why>`:batch` entries exist in the live API with their own price fields; for several models checked on 2026-12-01 they were half the standard price (not for all; see formulas F13). The Batch API accepts `completion_window` of `24h` only, one model and one endpoint per batch, and a model without a batch variant returns 400.</why>
  <fix>P17</fix>
  <source url="https://openrouter.ai/docs/batch-quickstart.md" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>


## Area: observability (you cannot fix what you do not measure)

<check id="C41" area="observability" severity="medium" basis="doc">
  <detect>No log of the response `model` field and the provider that served each call.</detect>
  <why>Fallbacks and routers change the serving model, and billing follows "the model that was ultimately used, which will be returned in the model attribute of the response body". Without it a fallback to a dearer model is invisible.</why>
  <fix>P18</fix>
  <source url="https://openrouter.ai/docs/guides/routing/model-fallbacks.md" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/routing/routers/overview.md" doc-date="2026-11-18" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C43" area="observability" severity="medium" basis="doc">
  <detect>Reasoning models used without logging reasoning tokens (`usage.completion_tokens_details.reasoning_tokens` on Chat Completions, `usage.output_tokens_details.reasoning_tokens` on Responses).</detect>
  <why>Reasoning tokens are billed as output and can dominate the bill. They are also the signal for the incomplete-answer failure in C28.</why>
  <fix>P18</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/reasoning-tokens.md" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C44" area="observability" severity="low" basis="doc">
  <detect>`session_id` or `x-session-id` not used to group the requests of one agent session (also helps stickiness, C14).</detect>
  <why>OpenRouter groups requests by `session_id` in the Sessions view of the Logs page, across chat and Responses (body or header) and, for embeddings, reranking, speech and video, via the `x-session-id` header only. Grouping makes per-session cost visible.</why>
  <fix>P04</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" section="Grouping requests across modalities" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

---

## Not checked, and why

- Private endpoints: an Enterprise add-on. They matter for cost only through BYOK and routing: with `allow_fallbacks: false` and a non-empty `order`, private endpoints stay eligible even when not listed. Without `order`, `allow_fallbacks: false` keeps only the top-ranked endpoint. Mention it when a project uses both.
  <source url="https://openrouter.ai/docs/guides/routing/private-endpoints.md" doc-date="2026-11-20" doc-date-basis="last-updated" fetched="2026-12-01"/>
- Uptime: informational. OpenRouter tracks response times, error rates and availability per provider and routes on that; customizing provider selection keeps automatic fallback. The page gives no rule to check.
  <source url="https://openrouter.ai/docs/guides/best-practices/uptime-optimization.md" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
