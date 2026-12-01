---
name: openrouter-finops-simulate
description: Use when the user wants to know what an LLM workload costs on OpenRouter and how much prompt caching, provider routing (:floor, sort by price), reasoning limits, batch or BYOK would save or add. Computes cost without cache, with a warm cache and in the worst case, with every step shown (core mode); routing, BYOK, batch and key-limit levers only in full mode. Uses live prices from openrouter-finops-pricing.
---

<skill name="openrouter-finops-simulate" version="0.1.0">

<purpose>
Turn a workload description into money: cost per call, per day and per 30 days, without caching, with a warm cache and in the
worst case where the cache never survives to the next call. Every number comes with its formula (formulas.md) and the inputs
behind it, so the user can check each step by hand. In full mode, add the other levers (routing, TTL choice, BYOK fee, batch,
key limit) as separate, labeled lines from formulas-extended.md.
</purpose>

<when>
  <use>
    "How much would caching save me?", "what does this cost per day?", "is :floor worth it?", "should I use the 1 hour cache TTL?",
    "what is my worst case?", "what cap should this key have?"
    After openrouter-finops-audit, to put a price on its findings.
  </use>
  <skip>
    Only a price lookup: use openrouter-finops-pricing.
    Changing code: use openrouter-finops-apply.
  </skip>
</when>

<inputs>
  <input name="mode" required="false" default="core">`core` uses formulas.md (F01 to F06, F08, F09, F14). `full` also uses formulas-extended.md (F07, F10 to F13, F15).</input>
  <input name="models" required="true">One or more model ids (or a family; resolve with openrouter-finops-pricing).</input>
  <input name="P" required="true">Cached prefix tokens per call. If unknown, infer from the project (system prompt, tools, static documents) and state the estimate and how you got it. Ask for a real `usage.prompt_tokens` value if the user has one.</input>
  <input name="S" required="false" default="ask">Fresh input tokens per call after the prefix.</input>
  <input name="O" required="false" default="ask">Output tokens per call. For reasoning models include reasoning tokens (formulas.md F09); prefer measured values.</input>
  <input name="N" required="true">Calls per day.</input>
  <input name="W or C and T" required="false">Cold starts per day, or conversations per day C and turns per conversation T (then N = C x T and W = C if each conversation has its own prefix). See F05.</input>
  <input name="gaps" required="true">Typical time between calls in one conversation, and the longest idle gap. Needed to decide whether a cache survives.</input>
  <input name="ttl" required="false" default="provider default">For Anthropic: 5 minutes or 1 hour (the 1 hour comparison is full mode, F07).</input>
</inputs>

<tools>
  Web fetch or curl (through openrouter-finops-pricing). Arithmetic is done by you, in the open, step by step. Do not write or run a script for it.
  You may use a calculator tool if the platform has one, but still print each step.
</tools>

<steps>

  <step id="S1" title="Collect or infer the workload">
    <do>
      Fill the inputs. If an audit report exists, take P, models, call volume and gaps from it. Ask for the missing inputs in ONE message. When the user cannot answer, use a stated assumption and mark the result "assumption-based".
    </do>
    <check>P, S, O, N and gaps are all written down with their source (user, audit report, assumption).</check>
  </step>

  <step id="S2" title="Get live prices">
    <do>Run openrouter-finops-pricing for each model (primary source plus the endpoints listing when routing is part of the question). Keep the fetch time.</do>
    <check>You have `prompt`, `completion`, and, for the cache scenarios, `input_cache_read` and the write field the provider family needs (formulas.md F02).</check>
    <on-failure>If there is no live price, stop. Do not simulate with remembered prices.</on-failure>
  </step>

  <step id="S3" title="Check the thresholds before any math">
    <do>
      a) Minimum cacheable size for the model (formulas.md F02 notes). If P is below it, report "caching does not apply" and only compute F01.
      b) Long-prompt tiers: compare P + S with every `overrides[].min_prompt_tokens` (formulas.md F08). If P + S is at or above the threshold, use the override prices for every field. If within 5% of it, compute both.
      c) Reasoning: if the model's `reasoning.mandatory` is true, reasoning cannot be turned off; include reasoning tokens in O.
    </do>
    <check>Each of a, b, c has a one-line verdict in the report.</check>
  </step>

  <step id="S4" title="Pick the write price for the provider family">
    <do>Apply formulas.md F02 to get weff for each model. Say which row of F02 you used and whether any step was inferred (for example absent `input_cache_write` read as "no write charge", or the Gemini storage term).</do>
    <check>For Gemini explicit caching you show both `in` and the `input_cache_write` field and the sum.</check>
  </step>

  <step id="S5" title="Compute three scenarios">
    <do>
      Per model, show these with numbers substituted, then the result:
      1. No cache (F01).
      2. Warm cache with W cold starts (F03). If W is unknown, show W = 1 per day as the floor, W = C as the realistic case, and W = N as F04.
      3. Worst case (F04) and its penalty versus no cache.
      Give per call (a cold call and a warm call), per day and per 30 days (F14).
      Compute the break-even reads per write (F06) and compare it with T - 1.
    </do>
    <check>Re-add the pieces of one scenario by hand a second time. The two results match to the cent.</check>
  </step>

  <step id="S6" title="Cache lifetime, sensitivity and verdict">
    <do>
      Compare the gaps from S1 with the cache lifetimes in F05. If idle gaps exceed the lifetime, raise W. State the sticky-routing lifetime conflict (F05 `<conflict>`, with both doc-dates) whenever gaps fall between 10 and 60 minutes.
      Say which two inputs move the result most (usually W, P and the read price) and re-run the main scenario with each changed by a stated amount (W x2, a gap beyond the TTL).
      Finish with a plain verdict: where to act first, and what to measure in production (`cached_tokens`, `cache_write_tokens`, `reasoning_tokens`, response `model`) to replace assumptions. Offer openrouter-finops-apply.
    </do>
    <check>The report names the assumption about whether a read extends the lifetime and says it is unverified from the docs read.</check>
  </step>

  <step id="S7" title="Full mode only: other levers, each on its own line">
    <do>
      Only when mode is full and only for what the user asked about or the audit found: TTL 5 minutes vs 1 hour (F07), BYOK fee (F10), routing, sort price or `:floor` as an upper bound with the quality and retry caveat (F11, F12; quote the announcement's +6.0% as one data point on open-source models, not a prediction), batch (F13), key limit (F15).
    </do>
    <check>Each lever shows its own before and after, not mixed into the cache numbers.</check>
  </step>

</steps>

<rules>
  <must>Show the formula id, the substituted numbers and the result for every figure.</must>
  <must>Show the price fetch time and time zone, and which source each price came from.</must>
  <must>Separate "saving on the prefix" from "saving on the total bill". Say which one a percentage refers to.</must>
  <must>Show the worst case every time caching is recommended.</must>
  <must>Mark assumption-based results as such and list the assumptions.</must>
  <must>Re-check doc dates: every `<source>` and `<claim>` carries `doc-date` (UTC date of the documentation page), `doc-date-basis` and `fetched`. When a formula rests on a source older than a conflicting source, or with `doc-date="unknown"`, warn: "source A (doc-date X) is older than conflicting source B (doc-date Y)". Use the shorter or more conservative of two conflicting claims in the main scenario and show the other as a sensitivity. If you can fetch the page and its current `dateModified` is newer than the `doc-date` here, warn that the formula may be out of date.</must>
  <must>Flag every place where the docs conflict or are silent: sticky lifetime, TTL refresh, `input_cache_write` meaning, `overrides` boundary.</must>
  <never>Never use a cache multiplier from a doc in place of the fetched field.</never>
  <never>Never write or run a script for the arithmetic. Work it out in the open.</never>
  <never>Never present a price sort or `:floor` as a pure saving, or the +6.0% as a prediction.</never>
  <never>Never claim OpenRouter beats or loses to calling the provider directly.</never>
  <never>Never include a price that was not fetched in this run.</never>
</rules>

<output format="markdown">
```
# Cost simulation: <workload name> (<date, time zone>)   mode: core|full
Prices fetched <time> from <sources>
  <companion file="formulas.md" used-for="core formulas"/>
  <companion file="formulas-extended.md" used-for="extra formulas, full mode only"/>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" used-for="write and read pricing, TTLs, sticky routing" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/best-practices/latency-and-performance.md" used-for="session_id pin lifetime (conflicts with the prompt caching doc)" doc-date="2026-11-11" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/best-practices/reasoning-tokens.md" used-for="reasoning billing and budgets" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/routing/provider-selection.md" used-for="routing, full mode" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/overview/auth/byok.md" used-for="BYOK fee, full mode" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/best-practices/capping-shared-agent-keys.md" used-for="key limits, full mode" doc-date="2026-11-11" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/blog/announcements/how-we-rebuilt-provider-routing/" used-for="effective price, +6.0% experiment, retry math, full mode" doc-date="2026-10-28" doc-date-basis="published" fetched="2026-12-01"/>
</sources>

</skill>
