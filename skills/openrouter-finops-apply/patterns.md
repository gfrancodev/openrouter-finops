# Core fix patterns (10)

Used by `openrouter-finops-apply` in **core mode** (the default). Each pattern fixes one or more audit checks
(`fixes`) from `../openrouter-finops-audit/checks.md`; ids that appear only in `checks-extended.md` are fixed here
too when the same change applies. Patterns for extended checks are in `patterns-extended.md` (full mode).

How to read the snippets:

- They are **illustrations to adapt**, written as request bodies in JSON (the shape every OpenRouter API takes) or as short prose. They are not files to run. Translate them to the project's language and SDK. SDKs may rename fields (for example camelCase), so check the SDK's own docs before editing.
- Every field below appears in the linked OpenRouter docs. If a project's SDK does not expose a field, say so and use the raw request option instead of inventing a workaround.
- `risk`: `low` only changes cost; `behavior` can change quality, latency or availability, so the user approves that pattern on its own; `account` is a dashboard setting, not code.
- Every `<source>` carries `doc-date`, `doc-date-basis` and `fetched`. Before applying a pattern, compare its `doc-date` with the page's current date; if the page changed, re-read it.

---

<pattern id="P01" fixes="C01,C03" risk="low">
  <name>Stable content first, in a fixed order</name>
  <before>Prompt assembled as: [today's date] [user name] [system instructions] [tools] [documents] [history] [new message].</before>
  <after>Order: system instructions, tool definitions, static documents or examples, then conversation history, then the new user message. Anything that varies per call goes last (P02).</after>
  <verify>On two consecutive calls the first N tokens of the request are byte-identical (diff the serialized requests). Then P18: `cached_tokens` greater than 0 on the second call.</verify>
  <source url="https://openrouter.ai/docs/guides/best-practices/latency-and-performance.md" section="Recipe 3, rule 2" doc-date="2026-11-11" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</pattern>

<pattern id="P02" fixes="C01" risk="low">
  <name>Move dynamic data to the end</name>
  <before>
```json
{ "messages": [
  { "role": "system", "content": "Today is 2026-12-01 17:36. User: Ana. You are a support assistant. <long static rules>" },
  { "role": "user", "content": "Where is my order?" }
] }
```
  </before>
  <after>
```json
{ "messages": [
  { "role": "system", "content": "You are a support assistant. <long static rules>" },
  { "role": "user", "content": "Context: today is 2026-12-01 17:36, user is Ana.\n\nWhere is my order?" }
] }
```
  </after>
  <verify>The system message is identical across users and across time. Check that behavior still reads the date and name (run one real example the user approves).</verify>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" section="Gemini tip: 'Push variations toward the end of your prompt/requests'" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</pattern>

<pattern id="P03" fixes="C02,C03" risk="low">
  <name>Deterministic tools and examples</name>
  <before>Tool list built from an unordered collection, filtered per user, or rebuilt with generated descriptions. Few-shot examples shuffled or sampled per call.</before>
  <after>Build the tool list once at startup in a fixed order (sorted by name, or a fixed array). Keep descriptions static. Fix the order of few-shot examples. If tools must vary per user, keep the shared tools first and in the same order, and vary only the tail.</after>
  <verify>Serialize the tools twice in two processes; the strings are identical.</verify>
  <source url="https://openrouter.ai/docs/guides/best-practices/latency-and-performance.md" section="Recipe 3, rule 2: 'byte-identical'" doc-date="2026-11-11" doc-date-basis="last-updated" fetched="2026-12-01"/>
</pattern>

<pattern id="P04" fixes="C14,C44" risk="low">
  <name>One stable session_id per conversation</name>
  <before>No `session_id`; stickiness relies on hashing the first system and first non-system messages, and only starts after a cache hit.</before>
  <after>
Generate one opaque id when the conversation starts (a random UUID is fine) and send it on every turn, in the body:
```json
{ "model": "<model>", "session_id": "conv-7f3c1a9e", "messages": [ "..." ] }
```
or as a header: `x-session-id: conv-7f3c1a9e`. At most 256 characters. If both are sent, the body value wins. If neither is set, `prompt_cache_key` is used as the sticky key.
  </after>
  <verify>All turns of one conversation carry the same id; different conversations carry different ids. Do not put names, emails or other personal data in the id. Then P18: `cached_tokens` greater than 0 from the second turn. The same id groups the requests in the Logs "Sessions" view. For embeddings, reranking, speech and video use the header only.</verify>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" section="Using session_id for sticky sessions; Grouping requests across modalities" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</pattern>

<pattern id="P05" fixes="C09,C12" risk="low">
  <name>Anthropic automatic caching: top-level cache_control</name>
  <before>Claude model, large stable prefix, no `cache_control`.</before>
  <after>
```json
{
  "model": "<anthropic model>",
  "cache_control": { "type": "ephemeral" },
  "messages": [ { "role": "system", "content": "<long stable text>" }, { "role": "user", "content": "..." } ]
}
```
The doc recommends this for multi-turn conversations: the breakpoint advances as the conversation grows. Supported on Anthropic, Google Vertex AI, Azure, Amazon Bedrock and Claude Platform on AWS. On the Responses API only the top-level form is available.
  </after>
  <verify>Second call: `cached_tokens` greater than 0. First call: `cache_write_tokens` greater than 0. Prefix must meet the model's minimum cacheable size (extended check C04).</verify>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" section="Anthropic Claude, Examples" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</pattern>

<pattern id="P06" fixes="C09,C10,C11,C12" risk="low">
  <name>Explicit breakpoint at the end of the stable block</name>
  <before>No marker, or a marker on a block that changes every call.</before>
  <after>
```json
{ "messages": [
  { "role": "system", "content": [
      { "type": "text", "text": "You are a historian. You know the following book very well:" },
      { "type": "text", "text": "<HUGE STABLE TEXT>", "cache_control": { "type": "ephemeral" } }
  ] },
  { "role": "user", "content": "What triggered the collapse?" }
] }
```
Anthropic allows at most four explicit breakpoints. Gemini has no limit but uses only the last one. For OpenAI GPT-5.6 and later the marker is `prompt_cache_breakpoint` (see P09 in `patterns-extended.md`); OpenRouter converts between the two markers across providers but does not translate TTLs.
  </after>
  <verify>As P05. Put the marker on the last stable block only.</verify>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</pattern>

<pattern id="P10" fixes="C13,C18" risk="behavior">
  <name>Replace provider.order with only or ignore, or drop it</name>
  <before>
```json
{ "provider": { "order": ["anthropic", "google-vertex"] } }
```
  </before>
  <after>
If the reason was "never use provider X":
```json
{ "provider": { "ignore": ["provider-x"] } }
```
If it was "only these": `{ "provider": { "only": ["anthropic", "google-vertex"] } }`. Both still let default routing pick among the remaining providers and keep sticky routing. If the reason was a hard compliance rule, keep `order` and tell the user it disables sticky routing, so caching depends on the first listed provider serving every call.
  </after>
  <verify>`cached_tokens` greater than 0 on the second call. Fewer candidate providers reduce fallback options: say so.</verify>
  <source url="https://openrouter.ai/docs/guides/routing/provider-selection.md" section="Allowing Only, Ignoring Providers" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" section="sticky routing and provider.order" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</pattern>

<pattern id="P13" fixes="C28,C29,C30,C31,C32" risk="behavior">
  <name>Set reasoning and output limits on purpose</name>
  <before>Reasoning at default, tiny output limits, `exclude` used as a cost measure, or high effort on every call.</before>
  <after>
1. Read the model's `reasoning` object in the models listing: `mandatory`, `default_enabled`, `default_effort`, `supported_efforts`, `supports_max_tokens`.
2. Simple tasks, model not mandatory: `{ "reasoning": { "enabled": false } }` or `{ "reasoning": { "effort": "none" } }`. Never send `none` to a mandatory model.
3. Cap reasoning instead of turning it off: `{ "reasoning": { "effort": "low" } }` or, where supported, `{ "reasoning": { "max_tokens": 2000 } }`. The unified parameter takes `effort` or `max_tokens`, not both. For Anthropic the budget is at least 1,024 and at most 128,000.
4. Keep the output limit well above the expected reasoning plus answer (`max_output_tokens` on Responses, `max_tokens` or `max_completion_tokens` on Chat Completions). For Anthropic it must be strictly higher than the reasoning budget.
5. Do not use `exclude: true` to save money: the tokens are still billed.
  </after>
  <verify>Log reasoning tokens and `finish_reason` (P18). No responses end with empty content and `finish_reason: "length"`. Run a small quality check the user approves, because less reasoning can lower quality.</verify>
  <source url="https://openrouter.ai/docs/guides/best-practices/reasoning-tokens.md" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
</pattern>

<pattern id="P18" fixes="C41,C42,C43" risk="low">
  <name>Log the usage fields that prove savings</name>
  <before>Responses are read for content only.</before>
  <after>
On every call, log (to the project's normal log, with no prompt text and no keys):
- response `model` (and request model), `finish_reason` or incomplete status
- Chat Completions: `usage.prompt_tokens`, `usage.completion_tokens`, `usage.prompt_tokens_details.cached_tokens`, `usage.prompt_tokens_details.cache_write_tokens`, `usage.completion_tokens_details.reasoning_tokens`
- Responses: `usage.input_tokens`, `usage.output_tokens`, `usage.input_tokens_details` (`cached_tokens`, `cache_write_tokens`), `usage.output_tokens_details.reasoning_tokens`
- `cache_discount` from the response body, where present
Derived: visible output tokens = output tokens minus reasoning tokens; cache hit share = `cached_tokens` / `prompt_tokens`.
  </after>
  <verify>Expected shape: first call of a conversation `cached_tokens` about 0 and, for providers that charge writes, `cache_write_tokens` about the prefix size; from the second call `cached_tokens` close to the prefix size. For OpenAI-style implicit caching and Gemini implicit caching there may be no write tokens. If `cached_tokens` stays 0, go back to checks C01 to C05 and C13 to C16.</verify>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" section="Inspecting cache usage" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/best-practices/reasoning-tokens.md" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
</pattern>

<pattern id="P19" fixes="C35,C36,C37,C38" risk="account">
  <name>Spend caps and BYOK settings (account settings, not project code)</name>
  <before>Shared agent keys without a limit; BYOK spend invisible to budgets; BYOK falling back to shared capacity.</before>
  <after>
This is a settings checklist for the account owner. The agent does not change account settings, and never asks for a management key in chat.
1. One workspace per team that runs agents (SCIM group mapping if the organization uses it).
2. Agent keys as workspace-owned keys in that workspace.
3. A workspace budget with "Include BYOK spend" on (`include_byok_in_budgets`), if BYOK is used.
4. A limit on every agent key, with `limit`, `limit_reset` (`daily`, `weekly` or `monthly`; resets at midnight UTC) and `include_byok_in_limit: true` if BYOK is used. Over the limit, requests fail with 403 "Key limit exceeded".
   Doc example for an existing key, run by the owner with their management key kept in an environment variable:
   `PATCH https://openrouter.ai/api/v1/keys/{key_hash}` with header `Authorization: Bearer $MANAGEMENT_KEY` and body `{"limit": 200, "limit_reset": "monthly", "include_byok_in_limit": true}`
5. BYOK keys: choose the "Shared capacity fallback" level deliberately. Default spends OpenRouter credits when your key fails.
6. BYOK fee: 5% of the OpenRouter list-price equivalent beyond the plan's free allowance.
  </after>
  <verify>The owner confirms each setting in the dashboard. A test key at a tiny limit returns 403 when exceeded (only with the owner's approval).</verify>
  <source url="https://openrouter.ai/docs/guides/best-practices/capping-shared-agent-keys.md" doc-date="2026-11-11" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/overview/auth/byok.md" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/best-practices/spend-controls.md" doc-date="2026-12-01" doc-date-basis="last-updated" fetched="2026-12-01"/>
</pattern>

