---
name: openrouter-finops-pricing
description: Use when the user wants current OpenRouter prices (input, output, cache read, cache write, reasoning), a price comparison between models or between providers of one model, or the newest model of a family. Fetches live data from OpenRouter's public APIs. Never uses remembered prices.
---

<skill name="openrouter-finops-pricing" version="0.1.0">

<purpose>
Produce a price table that is true right now. Prices come from OpenRouter's public APIs at run time, with the fetch time on
every table. Nothing is hardcoded, remembered or rounded away. A field that is missing means "not listed". It never means zero.
</purpose>

<when>
  <use>
    The user asks what a model costs, which model or provider is cheapest, what the newest model of a family is, what cache read or write costs, or whether a price changed.
    Another openrouter-finops skill needs prices (simulate does).
  </use>
  <skip>
    Estimating a bill for a workload: use openrouter-finops-simulate (it calls this skill).
    Finding what is wrong in code: use openrouter-finops-audit.
  </skip>
</when>

<inputs>
  <input name="models" required="false">Model ids such as `vendor/model`, a family ("newest Claude"), or "cheapest that fits profile X". If a family has several lines, list the newest of each and ask which.</input>
  <input name="profile" required="false">Input to output ratio, cacheable share, prompt size. Needed only to rank by blended cost.</input>
  <input name="providers" required="false" default="false">Whether to compare the providers that host one model (step S5).</input>
</inputs>

<tools>
  A web fetch tool, or `curl`. Optionally `jq`; never required. No API key is needed for the reads below (verified 2026-12-01). Never send or ask for a key.
</tools>

<data-sources>

  <source-spec id="primary" url="https://openrouter.ai/api/v1/models" documented="true" doc-date="unknown" doc-date-basis="unknown" fetched="2026-12-01">
    `GET`, JSON: `data[]`. Per entry (basis="observed" unless a doc is cited): `id` (the model slug), `name`, `created` (unix seconds), `context_length`, `expiration_date`,
    `architecture.output_modalities[]`, `pricing` (USD **per token**, strings: `prompt`, `completion`, `input_cache_read`, `input_cache_write`, `input_cache_write_1h`, `internal_reasoning`, `web_search` per call, `overrides[]` see formulas.md F08; not every model has every field),
    `top_provider.max_completion_tokens`, `supported_parameters[]`, `reasoning` (`mandatory`, `default_enabled`, `default_effort`, `supported_efforts[]`; documented in reasoning-tokens.md, "Discovering per-model reasoning options"),
    `links.details` (path to the endpoints listing), `alias_target` on `~vendor/name-latest` aliases.
    Static variants are separate entries with a suffix in `id` (`:batch`, `:free`). The routing shortcuts `:floor`, `:nitro`, `:exacto` are NOT entries: they are routing, and the price is the base model's.
    The live endpoint has no page date. Its documented reference page is listed in the sources below.
  </source-spec>

  <source-spec id="endpoints" url="https://openrouter.ai/api/v1/models/{id}/endpoints" documented="partly" doc-date="unknown" doc-date-basis="unknown" fetched="2026-12-01">
    Linked from `links.details`. `data.endpoints[]`, one per provider endpoint (basis="observed"): `provider_name`, `tag` (the slug used in `provider.order`/`only`/`ignore`, for example `google-vertex/global`), `pricing` (same fields as above), `quantization`, `supports_implicit_caching`, `status`, `uptime_last_30m`, `latency_last_30m`, `throughput_last_30m` (null means no data).
    The slug shape `provider[/variant][/region][/tier]` is documented in provider-selection.md ("Targeting Specific Provider Endpoints").
  </source-spec>

  <source-spec id="catalog" url="https://openrouter.ai/api/frontend/v1/public/catalog/catalog/models" documented="false" doc-date="unknown" doc-date-basis="unknown" fetched="2026-12-01">
    UNDOCUMENTED. The feed behind openrouter.ai/models; it can change or vanish. Send `Referer: https://openrouter.ai/` and a normal browser `User-Agent`. About 7 MB: save to a temp file outside the project and search by slug; never paste it into the chat.
    Shape (observed 2026-12-01): `{"data": [...]}`, one entry per (model, variant), fields `slug`, `endpoint` (ONE representative provider endpoint, or null), `promotion_message`, `warning_message`, `variant_deprecation_date`.
    `endpoint` has `provider_name`, `variant` (`standard`, `batch`, `free`), `status`, `deprecation_date`, `is_deranked`, `data_policy`, `pricing` (USD per token as strings).
    Use it only for what the primary source lacks: batch and free variant prices, promotions, warnings, deprecation dates, data policy, non-text models.
    Caveat (observed): for the same model id its endpoint price can differ from the primary source (47 of 355 standard entries compared). The cause is not documented. Show both and say which provider each belongs to.
  </source-spec>

</data-sources>

<steps>

  <step id="S1" title="Pin down the question">
    <do>Resolve which models, which price fields, per-model or per-provider, and the usage profile if a blended number is wanted. Ask only for what is missing.</do>
    <check>You can state the comparison in one sentence, including its basis (list price per token, or blended cost for a profile).</check>
  </step>

  <step id="S2" title="Fetch the primary source and stamp the time">
    <do>Fetch https://openrouter.ai/api/v1/models. Record the fetch time with the user's time zone label (for example "2026-12-01 17:36 America/Bahia").</do>
    <check>The body parses as JSON with a `data` array, and every entry you use has `pricing.prompt` and `pricing.completion`.</check>
    <on-failure>Retry once. If it still fails, say the live price could not be fetched and stop. Do not answer from memory or an earlier conversation.</on-failure>
  </step>

  <step id="S3" title="Resolve the models">
    <do>
      Match by `id`, exactly. For a `~vendor/name-latest` alias, read `alias_target` and say so.
      "Newest of a family" = highest `created` among text-output entries from that author, excluding suffixed variants and aliases. List the newest three with their dates (user's time zone) so the user can correct the pick. A "-pro" sibling is a different model.
      Strip a routing suffix (`:floor`, `:nitro`, `:exacto`) for the lookup and explain what it changes. If the user wrote `:extended`, say it is deprecated and no model offers it (extended.md).
    </do>
    <check>Each model resolves to exactly one entry, or you asked the user which one.</check>
  </step>

  <step id="S4" title="Extract prices with units">
    <do>
      Take `prompt`, `completion`, `input_cache_read`, `input_cache_write`, `input_cache_write_1h`, `internal_reasoning`, `web_search`, `overrides`.
      Show USD per 1M tokens (value x 1,000,000, multiplication shown once in the header). Show cache multipliers against `prompt` computed from the fetched numbers, never copied from a doc.
      If `overrides[]` exists, show `min_prompt_tokens` and the override prices as a second row, and flag that prompts at or above the threshold bill at those prices (formulas.md F08).
      If the model has `reasoning`, show `mandatory`, `default_enabled`, `default_effort` and remind that reasoning tokens bill as output tokens.
    </do>
    <check>Every missing field is printed as "not listed", not 0 and not blank.</check>
  </step>

  <step id="S5" title="Providers of one model (when asked)">
    <do>
      Fetch the endpoints listing. One row per endpoint: `tag`, `provider_name`, quantization, prompt, completion, cache read, `uptime_last_30m`, `latency_last_30m`, `throughput_last_30m`. Mark tier endpoints (`/flex`, `/fast`, `/priority`, `/turbo`), which bill at their own rates (service-tiers.md). Show the spread: highest prompt price divided by lowest.
      State that default routing does not simply pick the cheapest row: it weighs effective price (real cache hit rate and token mix), throughput, latency, rate limits, reliability and quality (provider-selection.md "Default Routing"; the 28 Oct 2026 announcement).
    </do>
    <on-failure>If the listing fails for a model, say so and report only the model-level price.</on-failure>
  </step>

  <step id="S6" title="Catalog complement (optional) and flags">
    <do>
      Fetch the catalog only if the primary source lacks what you need. Validate the shape first (top level object with a `data` array; entries have `slug` and `endpoint` object or null; `endpoint.pricing.prompt` a numeric string). On any failure say "catalog unavailable or changed", drop the catalog-only columns, never invent them.
      Surface `promotion_message` (with its end date; an ended promotion is not a price), `expiration_date`, `deprecation_date`, `warning_message`. When catalog and primary disagree, show both with their provider and prefer the endpoints listing for per-provider facts.
      A blended ranking is computed by hand: (input_share x prompt) + (output_share x completion); cache share is handled by openrouter-finops-simulate.
    </do>
    <check>No ranking is called "cheapest" without its basis (list vs effective vs blended for the stated profile).</check>
  </step>

</steps>

<rules>
  <must>Show the fetch time and time zone on every table, and the arithmetic for every derived number.</must>
  <must>Label list price as list price. Default routing optimizes effective price, which can differ.</must>
  <must>Say when a number comes from the undocumented catalog.</must>
  <must>Re-check doc dates: every `<source>` carries `doc-date` (UTC date of the documentation page), `doc-date-basis` and `fetched`. The live endpoints and the catalog have no page date (`unknown`): say so once in the report and never let an unknown date outrank a dated doc. When a doc claim you quote is older than a conflicting source, warn: "source A (doc-date X) is older than conflicting source B (doc-date Y)". If you can fetch the page and its current `dateModified` is newer than the `doc-date` here, warn that the claim may have changed.</must>
  <never>Never hardcode, remember or reuse prices from earlier in the conversation.</never>
  <never>Never print a missing price as zero.</never>
  <never>Never ask for, send or print an API key. The reads here need none.</never>
  <never>Never claim OpenRouter is cheaper or dearer than calling the provider directly.</never>
  <never>Never recommend `:extended`.</never>
</rules>

<output format="markdown">
```
## Prices fetched <YYYY-MM-DD HH:MM> <time zone label>
Source: /api/v1/models [+ /endpoints] [+ catalog, undocumented]. Live endpoints have no page date.
Unit: USD per 1M tokens = per-token value x 1,000,000

| Model | Input | Output | Cache read (x input) | Cache write 5m (x input) | Cache write 1h | Reasoning | Notes |
|---|---|---|---|---|---|---|---|

(overrides rows, provider table, promotions and warnings, discrepancies between sources)

### Basis and caveats
- one line per caveat (list vs effective price, undocumented source used, field not listed, source dates)
```
</output>

<sources>
  <source url="https://openrouter.ai/docs/api/api-reference/models/get-models" used-for="documented reference of the Models API (generated from the API spec)" doc-date="2026-12-01" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/api/v1/models" used-for="primary prices and metadata (live endpoint)" doc-date="unknown" doc-date-basis="unknown" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/api/frontend/v1/public/catalog/catalog/models" used-for="optional complement, undocumented" doc-date="unknown" doc-date-basis="unknown" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/routing/provider-selection.md" used-for="default routing inputs, endpoint slug shape" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/routing/model-variants/extended.md" used-for="static variants are separate entries; :extended deprecated" doc-date="2026-08-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/best-practices/reasoning-tokens.md" used-for="reasoning object, reasoning tokens billed as output" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/features/service-tiers.md" used-for="tier endpoints billed at their own price" doc-date="2026-11-19" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/blog/announcements/how-we-rebuilt-provider-routing/" used-for="effective price definition" doc-date="2026-10-28" doc-date-basis="published" fetched="2026-12-01"/>
</sources>

</skill>
