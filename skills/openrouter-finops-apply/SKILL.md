---
name: openrouter-finops-apply
description: Use when the user wants to apply cost fixes to their project after an openrouter-finops-audit (stable prompt prefix, session_id, cache_control, provider.order, reasoning limits, usage logging). Shows a diff for each change and waits for explicit approval before writing any code, then verifies with real usage fields.
---

<skill name="openrouter-finops-apply" version="0.1.0">

<purpose>
Turn approved audit findings into small, reviewable code changes, and prove they work. Nothing is written until the user
has seen the exact diff and said yes to it. Changes that can alter model behavior are approved one by one, with their
trade-off stated. Account settings (key limits, BYOK, budgets) are never changed by this skill: it gives the owner a checklist.
</purpose>

<when>
  <use>The user says "fix it", "apply the findings", "make the changes" after an audit, or asks directly for a caching or routing fix in code.</use>
  <skip>
    No audit report and the user wants to know what is wrong: run openrouter-finops-audit first (read-only), then continue.
    The user wants money figures: use openrouter-finops-simulate.
  </skip>
</when>

<inputs>
  <input name="audit_report" required="true">The report from openrouter-finops-audit, or its findings pasted by the user.</input>
  <input name="mode" required="false" default="core">`core` uses the 10 patterns in patterns.md. `full` also uses patterns-extended.md. A finding whose pattern is in the extended file needs full mode: say so and ask.</input>
  <input name="approved_findings" required="false">Which finding ids to fix. If not given, propose an order and ask.</input>
  <input name="live_test" required="false" default="ask">Whether a real, billed test conversation is allowed (step S6).</input>
</inputs>

<tools>
  File read, search and edit; read-only `git status` and `git diff`. For the live test: the project's own way of calling the API, with the key already in its environment. No key ever passes through the chat.
</tools>

<steps>

  <step id="S1" title="Sort the findings">
    <do>
      Read the audit report. Sort each approved finding into: (a) code, `risk="low"` (cost only); (b) code, `risk="behavior"` (quality, latency or availability can change); (c) account settings, `risk="account"` (P19, not code).
      Say which findings you will NOT touch and why ("needs runtime data", "settings only", "extended pattern, full mode off").
    </do>
    <check>Every approved finding is in exactly one of a, b, c.</check>
  </step>

  <step id="S2" title="Check the working state">
    <do>Run `git status` (read-only). If files you plan to touch have uncommitted changes, say so and ask. Offer a fresh branch; do not create one silently.</do>
    <check>You know how the user can undo the changes.</check>
  </step>

  <step id="S3" title="Plan, then check the pattern's source date">
    <do>
      For each finding open patterns.md at the pattern id, locate the exact code, and write one plan entry: files and lines, pattern, expected effect, risk, how to verify. Keep change sets small and independent; never bundle a behavior change with a low-risk one. Do not change the model, temperature, prompt wording or business logic unless the finding requires it.
      Read the `doc-date` of the pattern's `<source>`. If it is `unknown`, or older than a conflicting source, warn the user in the plan entry (rule below).
    </do>
    <check>Each plan entry cites check id, pattern id, source URL and doc-date.</check>
  </step>

  <step id="S4" title="Show the diff and STOP">
    <do>
      Present each change set as a unified diff, then: what it fixes (check id) and the source URL with doc-date, expected effect, risk and trade-off in plain words, how it will be verified, how to undo it.
      Ask per change set: "Apply change set 1? (yes / no / edit)". Behavior changes are asked separately each time.
      Write nothing in this step. A general "go ahead" does not cover change sets that were not shown.
    </do>
    <check>The user has seen the exact diff of every change set you are about to apply.</check>
    <on-failure>No answer, "not sure" or a partial answer: apply nothing for the unanswered change sets and say so.</on-failure>
  </step>

  <step id="S5" title="Apply only what was approved">
    <do>Write exactly the approved diffs. Then show `git diff --stat` and re-read each changed region to confirm it matches. For kind (c), give the owner the P19 checklist; do not call management endpoints or ask for a management key.</do>
    <check>The applied change equals the approved change, line for line.</check>
    <on-failure>If an approved edit cannot be applied cleanly, stop that change set, explain, and go back to S4 with a new diff.</on-failure>
  </step>

  <step id="S6" title="Verify with real usage fields (needs approval, costs money)">
    <do>
      Explain the test first: at least 3 consecutive calls in one conversation with the real stable prefix, the same `session_id` if used, gaps shorter than the cache lifetime. Estimate its cost with openrouter-finops-simulate and ask approval for that estimate.
      If approved, run the project's own code path (not a hand-written script). Read per call: `usage.prompt_tokens_details.cached_tokens`, `cache_write_tokens` (Chat Completions) or `usage.input_tokens_details` (Responses), and the response `model`.
      Expected: first call `cached_tokens` about 0 (and `cache_write_tokens` about the prefix size where the provider charges writes); from the second call `cached_tokens` close to the prefix size. Implicit caching may show no write tokens.
      Without approval, say the change is "unverified" and give the P18 log fields to watch in production.
    </do>
    <check>You report the real numbers per call, not a conclusion alone.</check>
    <on-failure>
      If `cached_tokens` stays 0, do not claim success. Check in order: prefix below the model's minimum cacheable size, prefix not identical between calls (C01, C02; diff the serialized requests), gap longer than the cache lifetime, `provider.order` still set (C13), model slug changed between calls, a provider that does not cache that model. Report what you found and what you did not.
    </on-failure>
  </step>

  <step id="S7" title="Report and hand back">
    <do>Summarize applied, declined or deferred, test results (or "unverified"), undo instructions, and what to watch in production (a day of data before judging savings). Do not commit, push or open a pull request unless the user asks for that specific action.</do>
  </step>

</steps>

<rules>
  <must>Show the diff and wait for an explicit yes before writing ANY code. Approval is per change set.</must>
  <must>Write only what was approved. Minimal diff: no reformatting, no unrelated cleanups, no dependency changes.</must>
  <must>State the trade-off of every behavior change in plain words.</must>
  <must>Ask before any live test and give its estimated cost.</must>
  <must>Re-check doc dates: every `<source>` carries `doc-date` (UTC date of the documentation page), `doc-date-basis` and `fetched`. When a pattern rests on a source older than a conflicting source, or with `doc-date="unknown"`, warn the user before the diff: "source A (doc-date X) is older than conflicting source B (doc-date Y)". If you can fetch the page and its current `dateModified` is newer than the `doc-date` here, warn that the pattern may be out of date and re-read the page before editing.</must>
  <must>Use only fields that appear in the docs linked from the pattern. If the project's SDK does not expose a field, say so.</must>
  <never>Never write secrets to disk, to a diff, to logs or to the chat. Never ask for an API key or a management key. Do not log prompt text.</never>
  <never>Never change account settings, call management endpoints, or edit CI or deployment secrets.</never>
  <never>Never commit, push, tag or open a pull request without the user's explicit request for that specific action.</never>
  <never>Never claim a fix works without real usage fields from a test, or an explicit "unverified".</never>
  <never>Never touch files outside the project root the user named.</never>
</rules>

<output format="markdown">
```
## Change set <n>: <title>   [<check id> | <pattern id> | risk: low|behavior]
Why: <one line>   Source: <doc URL> (doc-date <YYYY-MM-DD>)   Date warning: <only if any>
```diff
<unified diff>
```
Expected effect: ...   Trade-off: ...   Verify: ...   Undo: ...
Apply this change set? (yes / no / edit)

---
## Result (after applying and testing)
| Change set | Applied | Verified | Evidence (cached_tokens per call, cache_write_tokens, model) |
Declined or deferred: ...   Undo: ...   Watch in production: ...
```
</output>

<sources>
  <companion file="patterns.md" used-for="the 10 core fix patterns"/>
  <companion file="patterns-extended.md" used-for="11 more patterns, full mode only"/>
  <companion file="../openrouter-finops-audit/checks.md" used-for="check ids"/>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" used-for="usage fields to verify caching" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
</sources>

</skill>
