# Extended formulas (6)

Used by `openrouter-finops-simulate` only in **full mode**. Symbols and rules are the ones in `formulas.md`. Every
`<source>` and `<claim>` carries `doc-date`, `doc-date-basis` and `fetched`.
---

<formula id="F07" basis="derived">
  <name>Anthropic 5 minute vs 1 hour TTL</name>
  <expression>
    For k calls in one hour, each carrying prefix P, with gaps between calls longer than 5 minutes but shorter than 1 hour:
      5m TTL:  cost = k x P x w5                    (every call is a cold start)
      1h TTL:  cost = P x w1h + (k - 1) x P x r     (one write, then reads, if the 1 hour cache is not evicted)
      no cache: cost = k x P x in
    With gaps shorter than 5 minutes, compare 5m: P x w5 + (k - 1) x P x r (if reads keep the cache alive; see F05 note) against 1h as above.
    Choose the cheapest. 1h wins over 5m when P x w1h + (k - 1) x P x r < k x P x w5, i.e. k > (w1h - r) / (w5 - r).
  </expression>
  <notes>
    Source for the TTL options and the 1.25x and 2x write prices: https://openrouter.ai/docs/guides/best-practices/prompt-caching.md ("Cache TTL Options").
    The doc says the 1 hour TTL "can save money over extended sessions by avoiding repeated cache writes".
    Batch jobs: lines in one batch can run concurrently and in any order, so a cache written by one line may not be visible to another. The doc recommends 1h breakpoints on a shared prefix, reused across batches, or warming the cache with a sync request first.
  </notes>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" section="Cache TTL Options" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</formula>

<formula id="F10" basis="doc+derived">
  <name>BYOK (bring your own provider key)</name>
  <expression>
    openrouter_fee_month = 0.05 x max(0, list_price_cost_of_BYOK_traffic_month - free_allowance)
    total_byok_month     = provider_bill_at_your_own_contract_prices + openrouter_fee_month
  </expression>
  <notes>
    Doc: "The cost of using custom provider keys on OpenRouter is 5% of what the same model/provider would cost normally on OpenRouter", deducted from OpenRouter credits. The free allowance is plan-dependent and "measured by list-price inference cost, not request count": Pay-as-you-go includes $25,000 per month; Enterprise allowances are custom. Read as: the first $25,000 per month of list-price inference through BYOK carries no fee. That reading of "free allowance" is derived; confirm on https://openrouter.ai/pricing.
    - The fee base is the OpenRouter list-price equivalent, not your negotiated price.
    - A BYOK key does not change which endpoints you may route to or your data policies.
    - Shared capacity fallback: by default, when your key fails or the model is outside the key's model filter, OpenRouter falls back to its own endpoints and spends OpenRouter credits. The key can be set to never fall back.
    - By default BYOK spend does NOT count toward guardrail budgets, workspace budgets or key limits. Turn on `include_byok_in_budgets` (guardrail, workspace) and `include_byok_in_limit` (key) or the caps do not see it.
    - Regional endpoints (for example `amazon-bedrock/us`) carry a provider premium. The global API skips them for closed-weight models unless you target them with `provider.order` or `provider.only`. A prioritized BYOK key bills that premium to your own provider account.
  </notes>
  <source url="https://openrouter.ai/docs/guides/overview/auth/byok.md" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</formula>

<formula id="F11" basis="doc+derived">
  <name>Routing variants, sorting and provider spread</name>
  <expression>
    default routing      : provider chosen by effective price, throughput, TTFT, rate limits, reliability, quality (no fixed cost formula)
    :floor / sort price  : cost_call = price of the cheapest eligible endpoint (list), :floor also admits flex tier endpoints
    :nitro / sort throughput : cost_call = price of the fastest endpoint, :nitro also admits priority tier endpoints at priority rates
    service_tier         : billed at the rate of the tier that actually served the request
    spread               = highest endpoint prompt price / lowest endpoint prompt price   (from the endpoints source)
    saving_floor_vs_default (upper bound) = (price_of_endpoint_default_would_pick - price_of_cheapest_endpoint) x tokens
  </expression>
  <notes>
    - The default router does not sort by list price. In its 28 Oct 2026 announcement OpenRouter reports a one week switchback experiment over a sample of open-source models: cost per 1,000 requests $1.25 (legacy price-only) vs $1.32 (new default), +6.0% (95% interval 5.1% to 7.0%), with TTFT p50 -16.9%, throughput p50 +16.3%, 429 rate -46%. Applies to that sample, so treat 6% as one data point, not a rule. https://openrouter.ai/blog/announcements/how-we-rebuilt-provider-routing/
    - Price-only routing is still available: `provider.sort: "price"`, the `:floor` suffix, or a default sort of price in account settings. Any explicit sort bypasses the new router (announcement FAQ; provider selection doc).
    - `:floor` is `sort: "price"` plus flex tier eligibility. Flex is "lower price; lower processing priority" (service tiers doc). Billing follows the tier that actually served the request. https://openrouter.ai/docs/guides/routing/model-variants/floor.md
    - `:nitro` is `sort: "throughput"` plus priority tier eligibility. A request served by a priority endpoint is billed at the priority rate. https://openrouter.ai/docs/guides/routing/model-variants/nitro.md
    - `:exacto` is quality-first provider sorting for tool-calling reliability, "when you care more about tool-calling reliability than default routing"; it is described as useful where accuracy matters "more than raw cost efficiency". An explicit sort by price, throughput or latency takes precedence over it. https://openrouter.ai/docs/guides/routing/model-variants/exacto.md
    - Auto Exacto runs by default on tool-calling requests. Explicit price sorting (`sort: "price"`, `:floor`, or an account default sort of price) bypasses it. https://openrouter.ai/docs/guides/routing/auto-exacto.md
    - `:extended` is deprecated; no model offers it and requests fail. https://openrouter.ai/docs/guides/routing/model-variants/extended.md
    - Price-sorting can drop the quality signals the default router uses, so a cheaper endpoint can cost more per good answer (F12). Never present a price sort as a pure saving.
    - Routers (`openrouter/auto` and others) add no routing fee: you pay the serving model's price. Judge-backed Switchyard requests also bill a separate judge call. https://openrouter.ai/docs/guides/routing/routers/overview.md
    - `provider.max_price` is in USD per 1M tokens (example in the doc: `{"prompt": 1, "completion": 2}` means at most $1/M prompt and $2/M completion). Unlike `preferred_max_latency` and `preferred_min_throughput`, which only reorder, `max_price` can make the request fail when no endpoint qualifies. The doc does not say whether it is compared with list price or effective price. https://openrouter.ai/docs/guides/routing/provider-selection.md
    - Model fallbacks are billed at the model that actually served the request. A `:free` model followed by a paid model bills the paid price if it falls back. Fallbacks trigger on any error: context length validation, moderation, rate limits, downtime. https://openrouter.ai/docs/guides/routing/model-fallbacks.md
  </notes>
  <conflict topic="what-standard-routing-optimizes">
    <claim url="https://openrouter.ai/docs/guides/routing/model-variants/exacto.md" doc-date="2026-11-19" doc-date-basis="last-updated" fetched="2026-12-01">Standard routing primarily favors lower-cost providers; Exacto prefers providers with stronger tool-calling signals.</claim>
    <claim url="https://openrouter.ai/docs/guides/routing/provider-selection.md" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01">Default routing ranks by effective price, throughput, TTFT, rate limits, reliability and quality.</claim>
    <newest>provider-selection.md (doc-date 2026-11-25) is newer than exacto.md (doc-date 2026-11-19) and than the announcement (doc-date 2026-10-28).</newest>
    <handling>Use the newest description: default routing weighs effective price with throughput, TTFT, rate limits, reliability and quality. Treat the exacto page's "primarily favors lower-cost providers" as a loose description, and say so when you quote it.</handling>
  </conflict>
  <source url="https://openrouter.ai/docs/guides/routing/provider-selection.md" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/routing/model-variants/floor.md" doc-date="2026-10-16" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/routing/model-variants/nitro.md" doc-date="2026-09-30" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/routing/model-variants/exacto.md" doc-date="2026-11-19" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/routing/auto-exacto.md" doc-date="2026-11-19" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/routing/model-variants/extended.md" doc-date="2026-08-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/routing/routers/overview.md" doc-date="2026-11-18" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/routing/model-fallbacks.md" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/blog/announcements/how-we-rebuilt-provider-routing/" doc-date="2026-10-28" doc-date-basis="published" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/features/service-tiers.md" doc-date="2026-11-19" doc-date-basis="last-updated" fetched="2026-12-01"/>
</formula>

<formula id="F12" basis="doc+derived">
  <name>Retries: cost per good answer</name>
  <expression>
    tries_per_good_answer = 1 / (1 - f)          (f = share of tries that fail or return unusable output)
    cost_per_good_answer  = cost_per_try x tries_per_good_answer
  </expression>
  <notes>
    The announcement uses the same idea: "If 1 in 5 tries fails, you pay for 1.25 tries per good answer." Use it to compare a cheaper but less reliable endpoint against a dearer one. `f` can come from the model page's Tool Call Error Rate (tool-calling doc) or from the project's own logs. https://openrouter.ai/docs/guides/features/tool-calling-best-practices.md
    A cache-aware reminder: a retry that lands on a different provider is a cold start (F05).
  </notes>
  <source url="https://openrouter.ai/blog/announcements/how-we-rebuilt-provider-routing/" doc-date="2026-10-28" doc-date-basis="published" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/features/tool-calling-best-practices.md" doc-date="2026-12-01" doc-date-basis="last-updated" fetched="2026-12-01"/>
</formula>

<formula id="F13" basis="observed">
  <name>Batch variant</name>
  <expression>
    cost_batch_call = same formulas with the `:batch` entry's price fields
  </expression>
  <notes>
    `:batch` entries appear in `/api/v1/models` as separate ids and in the catalog with `endpoint.variant = "batch"`. Seen on 2026-12-01: for the Anthropic, OpenAI and Google entries checked (Claude Fable 5.2, Sonnet 5.5, Haiku 5.5, GPT-6.2 Astra, Gemini 4 Neon and Carbon), batch prompt and completion prices were half the standard ones. For the two DeepSeek entries checked the batch price was NOT half (one was higher than standard). The 50% is OBSERVED for some models, not a documented rule. Always use the listed fields.
    The Batch API quickstart (https://openrouter.ai/docs/batch-quickstart.md) says: a batch has one model and one endpoint, `completion_window` accepts only `24h`, and a model without a batch variant returns 400. So batch fits work that can wait up to 24 hours, not interactive traffic.
  </notes>
  <source url="https://openrouter.ai/docs/batch-quickstart.md" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/features/service-tiers.md" doc-date="2026-11-19" doc-date-basis="last-updated" fetched="2026-12-01"/>
</formula>

<formula id="F15" basis="doc+derived">
  <name>Sizing a key limit for a shared agent key</name>
  <expression>
    limit >= expected_spend_per_reset_window x (1 + margin)
    limit_reset: "daily" | "weekly" | "monthly"   (resets at midnight UTC), or unset for a lifetime cap
  </expression>
  <notes>
    The key limit is a hard cap: when combined spend reaches `limit`, requests fail with 403 "Key limit exceeded" until the window resets or the limit is raised. Pick the margin with the user; a cap that is too tight stops production, one that is too loose does not protect. Use cost_day from F03 as the expected spend, F04 as a stress case.
    `include_byok_in_limit` defaults to false: without it a key that only uses BYOK providers never reaches its limit.
    Workspace budgets are the pooled cap. They count only OpenRouter credit spend unless `include_byok_in_budgets` is true.
  </notes>
  <source url="https://openrouter.ai/docs/guides/best-practices/capping-shared-agent-keys.md" doc-date="2026-11-11" doc-date-basis="last-updated" fetched="2026-12-01"/>
</formula>

