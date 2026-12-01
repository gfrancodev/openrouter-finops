---
name: openrouter-finops-audit
description: Use when the user wants to find what is wasting money or breaking prompt caching in a project that calls LLMs (through OpenRouter or directly). Read-only scan of the code and config for LLM call sites, checked against ten core checks (checks.md), or the full list in full mode. Reports findings with file and line; never edits code.
---

<skill name="openrouter-finops-audit" version="0.1.0">

<purpose>
Find, in a project's own code and config, the few things that cost the most: a prompt prefix that changes between calls,
cache markers missing or misplaced, routing that switches off caching, reasoning that eats the output budget, uncapped keys,
and no usage logging. Report each finding with evidence (`file:line`), why it costs money, the fix pattern, and how sure you
are. This skill only reads. It never edits.
</purpose>

<when>
  <use>
    "Why is my LLM bill so high?", "is my prompt cache working?", "review my OpenRouter setup", "audit my LLM calls".
    Before openrouter-finops-apply, which needs this report.
  </use>
  <skip>
    The user wants a price or a cost estimate: use openrouter-finops-pricing or openrouter-finops-simulate.
    The user wants changes made: run this skill first, then openrouter-finops-apply.
  </skip>
</when>

<inputs>
  <input name="mode" required="false" default="core">`core` runs the 10 checks in checks.md. `full` also runs the 34 in checks-extended.md. Use full only when the user asks for it or core found nothing and they want more.</input>
  <input name="repo_path" required="false" default="current working directory">Project root to scan.</input>
  <input name="evidence" required="false">A sample response `usage` object, a log excerpt, a description of traffic (calls per day, gaps between calls). Never ask for keys.</input>
  <input name="scope" required="false" default="whole repo">Folders or services to include or exclude.</input>
</inputs>

<tools>
  File read and text search only (the agent's own tools, or `grep`/`rg`, `find`, `git ls-files`, `git log` read-only). No network is needed.
</tools>

<steps>

  <step id="S1" title="Scope and read-only boundary">
    <do>Confirm the root and exclusions. Say aloud: "This audit only reads files." Name the languages and main service folders. Skip dependency folders, build output and generated code.</do>
    <check>You can name the languages and main service folders in one line.</check>
  </step>

  <step id="S2" title="Find every LLM call site">
    <do>
      Search in any language for: `openrouter.ai/api/v1` (Chat Completions, Responses), `openrouter.ai/api` (Anthropic Messages), OpenRouter SDK imports, OpenAI or Anthropic SDKs built with a custom base URL, raw HTTP calls to `/chat/completions`, `/responses`, `/messages`, direct provider endpoints, and wrapper functions that hide the call.
      Per site record: file and line, endpoint style, model slug(s) and where they come from, loop or agent, streaming, and the request fields set.
      Record the NAMES of environment variables that hold keys, never their values.
    </do>
    <check>Every call site has an id (L1, L2, ...). Wrappers are followed to the real request construction.</check>
    <on-failure>If you find none, say so, list what you searched for, and ask where the LLM code lives.</on-failure>
  </step>

  <step id="S3" title="Rebuild each request as the provider sees it">
    <do>
      Read how each body is built: message order, where dynamic values enter, how tools are produced and ordered, which `provider`, `reasoning`, `cache_control`, `session_id`, `max_tokens` fields are set, and where defaults live (SDK defaults, presets, config). Estimate the stable prefix in tokens (about 4 characters per token for English; say it is an estimate).
    </do>
    <check>For each call site you can write the prompt as an ordered list: stable parts first, dynamic parts after.</check>
  </step>

  <step id="S4" title="Run the checks">
    <do>
      Read checks.md (and checks-extended.md in full mode). For each call site run every check whose `detect` can apply. A finding needs evidence you read (`file:line` and a short quote). Evidence that is not in the code (key limits, BYOK settings) goes under "Needs the user", with the exact dashboard or API setting to check (openrouter-finops-apply pattern P19).
      Give each finding: check id, severity, basis, call site, evidence, why it costs money, fix pattern id, confidence (high = seen in code, medium = probable, low = depends on runtime).
    </do>
    <check>No finding lacks evidence or a source. Findings with basis "derived" or "observed" say so.</check>
    <on-failure>If a check depends on runtime behavior (gap between calls, actual `cached_tokens`), write "cannot tell from the code" and name what to measure.</on-failure>
  </step>

  <step id="S5" title="Check dates before you report">
    <do>
      For each finding, read the `doc-date` of the `<source>` behind it. If the check has a `<conflict>`, name both claims with their dates. If any source has `doc-date="unknown"` or is older than a conflicting source, add a warning line under the finding (rule below).
    </do>
    <check>Every finding shows the `doc-date` of its main source.</check>
  </step>

  <step id="S6" title="Use runtime evidence if given, then rank">
    <do>
      If the user gave a `usage` object or logs, read `prompt_tokens_details.cached_tokens` and `cache_write_tokens` (Chat Completions) or `input_tokens_details` (Responses). `cached_tokens` of 0 on the second and later calls of a conversation confirms a miss and points to C01, C02, C13, C14. Do not call the API yourself.
      Rank findings by likely money (severity and call volume). For the top three, offer openrouter-finops-simulate. Do not quote savings without it.
    </do>
  </step>

  <step id="S7" title="Write the report and stop">
    <do>Output the report below. End by asking which findings go to openrouter-finops-apply. Do not apply anything.</do>
  </step>

</steps>

<rules>
  <must>Stay read-only. Open files only to read them.</must>
  <must>Cite `file:line` for every finding, with the check id and the source URL and doc-date from checks.md.</must>
  <must>Re-check doc dates: every `<source>` and `<claim>` carries `doc-date` (UTC date of the documentation page), `doc-date-basis` and `fetched`. When a rule rests on a source that is older than a conflicting source, or has `doc-date="unknown"`, warn the user in the finding: "source A (doc-date X) is older than conflicting source B (doc-date Y)". The newest dated source wins a conflict only as a working assumption; an unknown date never wins. When the pages can be fetched, read the page's current `dateModified` in the HTML JSON-LD; if it is newer than the `doc-date` here, warn that the rule may have changed.</must>
  <must>Separate "seen in code" from "depends on runtime" from "needs the user to check settings".</must>
  <must>Say what you could not see (no logs, no dashboard access, generated code skipped), and which mode ran.</must>
  <must>Mask anything that looks like a secret if you must quote a line containing it.</must>
  <never>Never edit, create, move or delete project files, run formatters, or change git state.</never>
  <never>Never run the project's code, tests or scripts, and never send a request to an LLM API from this skill.</never>
  <never>Never read `.env` files, key files or credential stores. Look for variable NAMES only. Never print, store or ask for an API key.</never>
  <never>Never state a saving in money without a simulation, and never claim switching from a direct provider to OpenRouter saves money by itself.</never>
</rules>

<output format="markdown">
```
# LLM cost audit: <project> (<date, time zone>)   mode: core|full
Scope: <folders>. Read-only. Not seen: <what you could not check>.

## Call sites
| Id | file:line | API style | Model(s) | Loop/agent | Streaming |

## Findings (highest impact first)
### F-1 <short title>  [C## | severity | basis | confidence]
- Where: file:line
- Evidence: `<short quoted line>`
- Why it costs money: ...
- Fix: pattern P## (see openrouter-finops-apply)
- Source: <doc URL> (doc-date <YYYY-MM-DD>, <basis>)
- Date warning: <only when a source is older than a conflicting source, or unknown>

## Cannot tell from the code (measure this)
## Needs the user (settings, not code)
## Suggested next step
Run openrouter-finops-simulate for F-1..F-3, then openrouter-finops-apply for the findings you approve.
```
</output>

<sources>
  <companion file="checks.md" used-for="the 10 core checks"/>
  <companion file="checks-extended.md" used-for="the 34 extra checks, full mode only"/>
  <source url="https://openrouter.ai/docs/guides/best-practices/prompt-caching.md" used-for="cache rules, usage fields" doc-date="2026-11-24" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/routing/provider-selection.md" used-for="routing fields" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/best-practices/reasoning-tokens.md" used-for="reasoning checks" doc-date="2026-11-25" doc-date-basis="last-updated" fetched="2026-12-01"/>
  <source url="https://openrouter.ai/docs/guides/best-practices/capping-shared-agent-keys.md" used-for="key and budget checks" doc-date="2026-11-11" doc-date-basis="last-updated" fetched="2026-12-01"/>
</sources>

</skill>
