# Core formulas (9)

Used by `openrouter-finops-simulate` in **core mode** (the default): cost without cache, with a warm cache, and in the
worst case, plus the thresholds that change the arithmetic. Other levers (TTL choice, BYOK, routing variants, retries,
batch, key limits) are in `formulas-extended.md`, used only in **full mode**. Ids are stable between the files.

All prices come from OpenRouter's public APIs **at run time** (see `openrouter-finops-pricing`). Prices are USD per
token. Show every step with the numbers, the fetch time and the formula id. A price field that is missing is "not listed".

`basis` tells you how sure a formula is: `doc` (stated in a linked OpenRouter doc), `observed` (seen in live API data,
not described in a doc), `derived` (reasoning from doc statements). Every `<source>` and `<claim>` carries `doc-date`,
`doc-date-basis` and `fetched`. `doc-date` is the page's own date; `fetched` is the day it was read.

## Symbols

```
P    cached prefix tokens per call (the stable part at the start of the prompt)
S    fresh input tokens per call (everything after the prefix: new user message, tool results, dynamic data)
O    output tokens per call, including reasoning tokens (see F09)
N    calls per day
W    cold starts per day (calls that must write the cache because nothing warm exists)
in   price field `prompt`
out  price field `completion`
r    price field `input_cache_read`
w5   price field `input_cache_write`        (Anthropic: 5 minute TTL)
w1h  price field `input_cache_write_1h`     (Anthropic: 1 hour TTL)
weff effective price of one cache-WRITE prompt token (F02)
```

---

---

<formula id="F01" basis="derived">
  <name>Without caching</name>
  <expression>
    cost_call_nocache = (P + S) x in + O x out
    cost_day_nocache  = N x cost_call_nocache
  </expression>
  <notes>
    Use this as the baseline. If the project already gets cache hits, the baseline is what it would pay with caching off, so measure with `cached_tokens` first (audit check C42).
  </notes>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</formula>

<formula id="F02" basis="doc+observed">
  <name>Effective price of a cache write (weff), by provider family</name>
  <expression>
    Anthropic (5 min TTL):  weff = w5
    Anthropic (1 hour TTL): weff = w1h
    OpenAI, automatic or explicit caching, models that bill writes (docs: GPT-5.6 and later):  weff = w   (field `input_cache_write`)
    OpenAI, models before GPT-5.6:  no write charge, so weff = in
    Alibaba Qwen explicit caching:  weff = w   (docs: 1.25 x input, 5 min TTL)
    DeepSeek:  weff = in   (docs: writes cost the same as input)
    Grok, Moonshot AI, Groq, Z.AI:  no write charge, so weff = in
    Gemini, implicit caching:  no write or storage cost, so weff = in
    Gemini, explicit caching (cache_control):  docs say: write = input price + (storage price x 5 min / 60 min),
                                              so weff = in + w, IF the API field `input_cache_write` is the storage term already scaled to 5 minutes (see notes)
  </expression>
  <notes>
    - The multipliers below are what the docs state. They are DEFAULTS, not guarantees. Always use the fetched fields, never the multipliers:
      Anthropic write 1.25x (5m) and 2x (1h), read 0.1x. OpenAI GPT-5.6+ write 1.25x, explicit 12h TTL write 2.5x, read 0.25x or 0.5x by model. Gemini read 0.25x. Alibaba write 1.25x, read 0.1x. DeepSeek read 0.1x. Grok and Moonshot read 0.25x. Groq read 0.5x. Z.AI read about 0.2x.
    - OBSERVED 2026-12-01: the live API lists read prices below the documented multipliers for several newer models. Examples: Claude Fable 5.2 read = 0.025 x input; Claude Sonnet 5.5 read = 0.05 x input; Gemini 4 Neon read = 0.05 x input (the doc says Gemini reads cost 0.25x). The doc text predates those models. Trust the API.
    - Gemini field meaning is a derived reading. The doc gives the formula `write = input + (storage price x 5/60)` but does not say what the API field `input_cache_write` holds for Gemini. On 2026-12-01 Gemini 4 Neon showed input 3e-6 and `input_cache_write` 8.333e-8, which equals 1.0e-6 x 5/60 (a storage price of $1.00 per 1M tokens per hour). That fits "the field is the 5-minute storage term". Gemini 4 Carbon showed 3.75e-7 (storage $4.5 per 1M per hour by the same arithmetic). Sanity check: Gemini write fields are far below `prompt`; Anthropic and OpenAI write fields are at or above `prompt`. If a model's field does not fit its family's pattern, show both readings and flag it.
    - If `input_cache_write` is absent and the family bills no write, weff = in. State that you inferred it.
    - Explicit caching needs `cache_control` on Anthropic, Alibaba and Gemini. OpenAI, Grok, Moonshot, Groq, DeepSeek, Z.AI and Gemini implicit are automatic.
    - Minimum cacheable prompt sizes: Anthropic 512 / 1,024 / 2,048 / 4,096 tokens depending on model (the doc lists them per model); OpenAI 1,024; Gemini 2.5 Flash 1,024, Gemini 2.5 Pro 4,096 (the doc also says "typically 4,096"). Below the minimum nothing is cached: no write charge and no savings. If P is below the minimum, use F01 only.
  </notes>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</formula>

<formula id="F03" basis="derived">
  <name>With a warm cache</name>
  <expression>
    cost_day_cached = W x (P x weff + S x in)
                    + (N - W) x (P x r + S x in)
                    + N x O x out
  </expression>
  <notes>
    - A cold-start call pays the write price on the prefix and the normal input price on the fresh part.
    - A warm call pays the read price on the prefix and the normal input price on the fresh part.
    - Saving % = (cost_day_nocache - cost_day_cached) / cost_day_nocache. Report it on the TOTAL (prefix + fresh + output), and also on the prefix alone if the user wants to compare with a prefix-only claim. The two numbers differ a lot when output is large; say which one you show.
  </notes>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</formula>

<formula id="F04" basis="derived">
  <name>Worst case: the cache never survives to the next call</name>
  <expression>
    cost_day_worst = N x (P x weff + S x in + O x out)         (every call is a cold start, W = N)
    penalty_vs_nocache = cost_day_worst / cost_day_nocache - 1
  </expression>
  <notes>
    Whenever weff > in, the worst case is MORE expensive than not caching at all. That is the cost of caching a prefix that is not reused in time.
    Whenever weff = in (no write charge), the worst case equals F01.
  </notes>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</formula>

<formula id="F05" basis="doc+derived">
  <name>Estimating cold starts W</name>
  <expression>
    One shared prefix for all traffic:       W = 1 + number of idle gaps longer than the cache lifetime, per day
    A unique prefix per conversation:        W = C  (conversations per day), plus gaps inside a conversation longer than the lifetime
    Add one cold start every time the request lands on a different provider endpoint than the one that holds the cache.
  </expression>
  <notes>
    Cache lifetimes stated in the docs (https://openrouter.ai/docs/guides/best-practices/prompt-caching.md):
    - Anthropic: 5 minutes by default, 1 hour with `"ttl": "1h"`. The docs read here do not say whether a cache read extends the lifetime; Anthropic's own docs (linked from the prompt caching page) decide that. Check them before assuming one write per continuous session.
    - Gemini explicit cache write: 5 minutes, and the doc says the TTL "does not update". Treat every 5 minute window with traffic as one cold start.
    - Gemini implicit: "on average 3-5 minutes, but will vary".
    - OpenAI explicit caching: 30 minutes by default, 12 hours with `"ttl": "12h"`. OpenAI automatic caching: lifetime not stated in the OpenRouter doc.
    - Alibaba: 5 minutes.
    Provider stickiness (which keeps follow-up calls on the provider that holds the cache) has two different lifetimes in the docs: see the conflict element below.
    Sticky routing only activates when the provider's cache read price is cheaper than the regular prompt price (prompt caching doc).
    Without `session_id`, sticky routing only starts after a cache hit is seen; with `session_id`, it starts on the first successful request.
  </notes>
  <conflict topic="sticky-lifetime">
    <claim url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01">Sticky sessions expire after 60 minutes of inactivity; each successful request resets the timer.</claim>
    <claim url="https://openrouter.ai/docs/guides/best-practices/latency-and-performance.md" doc-date="2026-11-11" doc-date-basis="last-updated" fetched="2026-12-01">With a consistent session_id, OpenRouter stores a 10-minute best-effort pin.</claim>
    <newest>prompt-caching.md (doc-date 2026-11-24) is newer than latency-and-performance.md (doc-date 2026-11-11).</newest>
    <handling>Warn the user that the older page says 10 minutes and the newer says 60. Do not pick one silently: plan for the shorter one when gaps are between 10 and 60 minutes, and tell the user to measure `cached_tokens` on the second call after such a gap.</handling>
  </conflict>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/best-practices/latency-and-performance.md" doc-date="2026-11-11" doc-date-basis="last-updated" fetched="2026-12-01"/>
</formula>

<formula id="F06" basis="derived">
  <name>Break-even: how many reads pay for one write</name>
  <expression>
    k* = (weff - in) / (in - r)          (reads per write needed to break even; valid when in > r)
    Caching beats no-caching when (reads per write) > k*.
    If weff <= in, k* <= 0: caching never costs more than not caching.
  </expression>
  <notes>
    Example shape (do not reuse the numbers, fetch your own): a write at 1.25 x input and a read at 0.1 x input gives k* = 0.25 / 0.9, about 0.28 reads. A single reuse already pays back.
    Show k* with the fetched numbers and compare it with the workload's expected reads per write (T - 1 for a conversation of T turns).
  </notes>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</formula>

<formula id="F08" basis="observed">
  <name>Long-prompt price tiers (`pricing.overrides`)</name>
  <expression>
    If a model lists pricing.overrides = [ { min_prompt_tokens: T, prompt: .., completion: .., input_cache_read: .., input_cache_write: .., ... } ]
    and the request's prompt is at or above T tokens, use the override prices for ALL fields of that request, not just prompt.
    Otherwise use the base prices.
  </expression>
  <notes>
    NOT described in any of the docs read for this project. Seen in `/api/v1/models`, `/endpoints` and the catalog on 2026-12-01 (85 of 469 models in the Models API). Examples seen: `anthropic/claude-haiku-5.5` threshold 100,000 tokens (override prompt 5x base); `openai/gpt-6.2-astra` threshold 272,000 tokens (override prompt 2x base).
    The catalog also shows the tiers in `display_pricing[].tiers` as "<=100K" and ">100K", while the field is named `min_prompt_tokens`. So the exact boundary (at T or above T) and whether cached tokens count toward T are unknown. When P + S is within 5% of T, show both and flag it.
    The Anthropic-style native keys in the catalog's `pricing_json` (`anthropic:long_context_threshold`, `anthropic:prompt_tokens_long_context`) suggest this mirrors the provider's long-context pricing. Check the provider's own pricing page for the exact rule.
    Always check P + S against T before computing. A large cached prefix can silently push every call into the dearer tier.
  </notes>
  <source url="https://openrouter.ai/api/v1/models" doc-date="unknown" doc-date-basis="unknown" fetched="2026-12-01"/>
</formula>

<formula id="F09" basis="doc+derived">
  <name>Output and reasoning tokens, and the per-call ceiling</name>
  <expression>
    Reasoning tokens are billed as output tokens:  O = visible_output_tokens + reasoning_tokens
    If the model lists price field `internal_reasoning`, bill reasoning tokens at that price; otherwise at `out`.  (derived: the doc says reasoning is billed as output; it does not describe the field)
    Ceiling per call:  output_cost_max = max_output_tokens x out
    Anthropic reasoning budget:  budget_tokens = max( min( max_output_tokens x ratio, 128000 ), 1024 )
       ratio: 0.95 for max and xhigh, 0.8 for high, 0.5 for medium, 0.2 for low, 0.1 for minimal
       if reasoning.max_tokens is given, it is used directly, with a minimum of 1,024.
    For models that take effort, the doc gives the same percentages of the request's output limit as the reasoning allocation.
  </expression>
  <notes>
    - On most providers `max_output_tokens` (Chat Completions: `max_tokens`) covers reasoning AND visible output together. Set too low, the model can spend it all on reasoning: the response comes back incomplete or empty and the reasoning tokens are still billed. Detect it with: visible tokens = output_tokens - reasoning_tokens (Responses: `usage.output_tokens_details.reasoning_tokens`; Chat Completions: `usage.completion_tokens_details.reasoning_tokens`).
    - `reasoning.exclude: true` hides reasoning from the response but the tokens are still billed (Chat Completions only; the Responses API ignores `exclude`).
    - Gemini 3 and newer use `thinkingLevel`. `reasoning.max_tokens` is mapped to a level, so token control is not exact, and the doc says there are no documented token limits per level.
    - Pro mode (`reasoning.mode: "pro"`, GPT-5.6 and newer) bills at the same per-token rates as standard mode but typically uses more tokens.
    - Changing request-level reasoning effort between turns changes the prefix and invalidates the prompt cache. Some models accept an effort change as an item in the conversation history, which keeps the cache warm (doc lists Claude Fable 5.2, Claude Fable 5.1, Claude Opus 5 and the standard GPT-6 and GPT-6.1 models; the list may grow).
    - Do not size spend from the effort percentages: they allocate part of the OUTPUT LIMIT, they do not predict usage. Use measured `reasoning_tokens` from real responses when available.
  </notes>
  <source url="https://openrouter.ai/docs/guides/best-practices/reasoning-tokens.md" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
</formula>

<formula id="F14" basis="derived">
  <name>Scaling and rounding</name>
  <expression>
    cost_30_days = 30 x cost_day        (state this convention; say if the workload is not flat)
    Show money with enough decimals that small prices do not round to zero (for example $0.0000001 per token is $0.10 per 1M).
  </expression>
</formula>

