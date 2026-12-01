# Core checks (10)

Used by `openrouter-finops-audit` in **core mode** (the default). These ten checks were picked for two reasons: a wrong
setting costs real money (cache that never hits, a truncated reasoning answer, an uncapped key), and the detection is a
text search a reader can confirm with `file:line` evidence. The other 34 checks live in `checks-extended.md` and run only
in **full mode**. Ids are kept stable between the two files, so a gap in the numbering is expected.

- `severity`: `high` (likely real money or breakage), `medium`, `low`, `info` (an opportunity, not a defect).
- `basis`: `doc` (stated in the linked doc), `observed` (seen in live API data, not in a doc), `derived` (reasoning from doc statements; challenge it).
- `fix` points to a pattern id in `../openrouter-finops-apply/patterns.md` (core patterns) or `patterns-extended.md`.
- `detect` gives search hints. Field names are request-body or header names from the docs; match them case by case in whatever language the project uses.
- Every `<source>` and `<claim>` carries `doc-date` (UTC date of the documentation page, not of this file), `doc-date-basis` (`last-updated`, `published`, `commit` or `unknown`) and `fetched` (the day the page was read). To re-check, fetch the HTML page and read `dateModified` in its JSON-LD. A `doc-date` of `unknown` means no date was found; the rule is then used with a warning.
- Report a finding only with `file:line` evidence you actually read. If you cannot tell, write "cannot tell from the code" and say what to measure.

---

## Cache prefix stability

<check id="C01" area="cache" severity="high" basis="doc">
  <detect>Timestamps, dates, request or trace ids, user names or per-user data placed in the system prompt or any message BEFORE the stable part. Look for string building around the system prompt: date or time formatting, ids, template variables near the top.</detect>
  <why>Providers match the start of the prompt. Anything that changes at the top changes every token after it, so the cached prefix never matches. The docs: "keep the initial portion of your message arrays consistent between requests. Push variations (such as user questions or dynamic context elements) toward the end"; and "Dynamic timestamps or session metadata should be placed at the end".</why>
  <fix>P01, P02</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" section="Google Gemini tip" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/best-practices/latency-and-performance.md" section="Recipe 3, rule 2" doc-date="2026-11-11" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C02" area="cache" severity="high" basis="doc">
  <detect>Tool or function definitions built per request, from a map or set with unstable iteration order, filtered per user, or regenerated so the JSON differs between calls (field order, descriptions with dynamic text).</detect>
  <why>Tool definitions are part of the prompt prefix. The latency doc asks that system prompts, repository maps and tool definitions "remain byte-identical across turns".</why>
  <fix>P03</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/latency-and-performance.md" section="Recipe 3, rule 2" doc-date="2026-11-11" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

## Cache markers

<check id="C09" area="cache" severity="high" basis="doc">
  <detect>Large stable prefix sent to Anthropic, Alibaba Qwen (the listed models) or Gemini (explicit caching) with no `cache_control` anywhere in the request.</detect>
  <why>The doc: "some (see Alibaba and Anthropic below) require you to enable it on a per-message basis", and Gemini explicit caching "requires you to insert cache_control breakpoints explicitly". OpenAI, Grok, Moonshot AI, Groq, DeepSeek, Z.AI and Gemini implicit caching are automatic. Alibaba snapshot endpoints (for example `qwen/qwen3.5-plus-02-15`) do not support explicit caching.</why>
  <fix>P05 (Anthropic top-level, recommended for multi-turn), P06 (explicit breakpoints)</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C10" area="cache" severity="medium" basis="derived">
  <detect>`cache_control` placed on a block that changes every call (the newest user message, a timestamped block) in explicit-breakpoint mode.</detect>
  <why>Where writes cost more than input, a breakpoint on content that never repeats pays the write price every call and never gets a read (formulas F04). Derived from the write pricing in the docs.</why>
  <fix>P06 (put the breakpoint at the end of the stable block) or P05</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

## Routing and stickiness

<check id="C13" area="routing" severity="high" basis="doc">
  <detect>`provider.order` set in request bodies, presets or SDK defaults. Also `order` combined with `allow_fallbacks: false`.</detect>
  <why>"Sticky routing is not used when you specify a manual provider order via provider.order." It also bypasses default routing, and the announcement says order bypasses the new router. With `order` the cache survives only if your own first-listed provider serves every call. If the reason for `order` is "only these providers", use `only` or `ignore`, which still let default routing pick among the remaining providers.</why>
  <fix>P10</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" section="Provider Sticky Routing" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/routing/provider-selection.md" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/blog/announcements/how-we-rebuilt-provider-routing/" doc-date="2026-10-28" doc-date-basis="published" fetched="2026-12-01"/>
</check>

<check id="C14" area="routing" severity="medium" basis="doc">
  <detect>Multi-turn or agent loops with no `session_id` (body) and no `x-session-id` header, and no `prompt_cache_key`.</detect>
  <why>Without it OpenRouter identifies a conversation by hashing the first system or developer message and the first non-system message, and sticky routing only starts after a cache hit is seen. With `session_id` (max 256 characters) it uses that as the sticky key and starts on the first successful request. It matters most when opening messages change between requests. The lifetime of the pin conflicts between docs, see the conflict element.</why>
  <conflict topic="sticky-lifetime">
    <claim url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01">Sticky sessions expire after 60 minutes of inactivity; each successful request resets the timer.</claim>
    <claim url="https://openrouter.ai/docs/guides/best-practices/latency-and-performance.md" doc-date="2026-11-11" doc-date-basis="last-updated" fetched="2026-12-01">With a consistent session_id, OpenRouter stores a 10-minute best-effort pin.</claim>
    <newest>prompt-caching.md (doc-date 2026-11-24) is newer than latency-and-performance.md (doc-date 2026-11-11).</newest>
    <handling>Warn the user that the older page says 10 minutes and the newer says 60. Do not pick one silently: plan for the shorter one when gaps are between 10 and 60 minutes, and tell the user to measure `cached_tokens` on the second call after such a gap.</handling>
  </conflict>
  <fix>P04</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" section="Using session_id" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/best-practices/latency-and-performance.md" section="Recipe 3" doc-date="2026-11-11" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

## Reasoning tokens

<check id="C28" area="reasoning" severity="high" basis="doc">
  <detect>Small `max_tokens`, `max_completion_tokens` or `max_output_tokens` (a few hundred) on reasoning models, or a reasoning budget close to the output limit. Also `status: "incomplete"` with `reason: "max_output_tokens"` or `finish_reason: "length"` with empty content in logs.</detect>
  <why>On most providers the output limit covers reasoning and visible output together. A low limit lets the model spend it all on reasoning: empty or incomplete answer, and "the reasoning tokens are still billed". The retry doubles the cost. For Anthropic, `max_output_tokens` must be strictly higher than the reasoning budget.</why>
  <fix>P13</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/reasoning-tokens.md" section="Reasoning tokens and max_output_tokens" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

<check id="C29" area="reasoning" severity="medium" basis="doc+observed">
  <detect>Simple tasks (classification, extraction, routing decisions, short summaries) on reasoning-capable models with reasoning left at its default. The models listing shows `reasoning.default_enabled`, `reasoning.default_effort`, and `reasoning.mandatory` per model (live data).</detect>
  <why>Reasoning tokens are billed as output tokens, and output is the dear side of most price lists. `reasoning.enabled: false` or `effort: "none"` turns reasoning off where allowed, and `enabled: true` alone means medium effort. Lower `effort` or a `max_tokens` budget caps the share of the output limit given to reasoning. Do not change quality-sensitive tasks without a test.</why>
  <fix>P13</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/reasoning-tokens.md" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

## Keys and spend caps (account settings, not code)

<check id="C36" area="caps" severity="high" basis="doc">
  <detect>Agent, CI or service-account keys with no `limit`, or BYOK traffic with `include_byok_in_limit` or `include_byok_in_budgets` left at their defaults. Evidence in code is rare. Look in deployment docs, infrastructure files, or ask the user to check the dashboard.</detect>
  <why>`include_byok_in_limit` defaults to false: "a key that only uses BYOK providers never reaches its limit". Workspace budgets, guardrail budgets and key limits count only OpenRouter credit spend unless BYOK is included.</why>
  <fix>P19</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/capping-shared-agent-keys.md" doc-date="2026-11-11" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/overview/auth/byok.md" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

## Observability

<check id="C42" area="observability" severity="high" basis="doc">
  <detect>No code reads or logs `usage.prompt_tokens_details.cached_tokens` and `cache_write_tokens` (Chat Completions), `usage.input_tokens_details` (Responses), or `cache_discount`.</detect>
  <why>This is the only direct proof that caching works. `cached_tokens` greater than zero means cache hits; `cache_write_tokens` appears when a cache entry is written. Some providers show a negative `cache_discount` on writes and a positive one on reads. A cancelled stream usually gets no cache discount because the provider's final usage never arrives and the prompt is billed at the uncached rate.</why>
  <fix>P18</fix>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" section="Inspecting cache usage" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</check>

---

## Not checked in core

Everything else (TTL choice, OpenAI and Gemini specifics, price routing and variants, fallbacks, reasoning details, tools, BYOK, batch, logging details) is in `checks-extended.md`.
