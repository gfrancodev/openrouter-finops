# Latest benchmark

Last run: 2026-12-02 00:02 UTC (UTC+0000). Spent $3.31 of a $5.00 cap. Status: complete.

Model list read from OpenRouter at: 2026-12-01 23:55:02 +0000.

**Savings per model** (sum of all finished cases, 'best' vs 'default')

| Vendor | Model | Default | Best | Saved | Cached share with best |
|---|---|---|---|---|---|
| anthropic | `anthropic/claude-fable-5.2` | $1.15 | $0.3542 | 69% | 82% |
| openai | `openai/gpt-6.2-astra` | $0.8216 | $0.1955 | 76% | 82% |
| google | `google/gemini-4-neon` | $0.3576 | $0.3563 | 0% | 0% |
| deepseek | `deepseek/deepseek-v4-pro-0813` | $0.0617 | $0.0146 | 76% | 82% |

**Savings per model and case** (percent saved)

| Model | Support Q&A over a long manual | Agent with a large stable tool list | Long codebase context with follow-up questions |
|---|---|---|---|
| `anthropic/claude-fable-5.2` | 74% | 68% | 67% |
| `openai/gpt-6.2-astra` | 77% | 76% | 75% |
| `google/gemini-4-neon` | -0% | -0% | 1% |
| `deepseek/deepseek-v4-pro-0813` | 78% | 75% | 76% |

**Savings per provider served** (average cost per call, same model and questions)

| Provider | Model | Calls default / best | Avg default | Avg best | Saved |
|---|---|---|---|---|---|
| Anthropic | `anthropic/claude-fable-5.2` | 18 / 18 | $0.0640 | $0.0197 | 69% |
| DeepSeek | `deepseek/deepseek-v4-pro-0813` | 18 / 18 | $0.0034 | $0.0008 | 76% |
| Google | `google/gemini-4-neon` | 0 / 18 | not reported | $0.0198 | not reported |
| Google AI Studio | `google/gemini-4-neon` | 18 / 0 | $0.0199 | not reported | not reported |
| OpenAI | `openai/gpt-6.2-astra` | 18 / 18 | $0.0456 | $0.0109 | 76% |

**Cases**

| Case | Questions | Prompt tokens per call (reported) |
|---|---|---|
| Support Q&A over a long manual | 6 | 6031 |
| Agent with a large stable tool list | 6 | 4703 |
| Long codebase context with follow-up questions | 6 | 5755 |

**default**: date and time at the top of the prompt, `provider.order` set, no `session_id`.  
**best**: stable text first, date and question last, `cache_control` where the provider needs it, `session_id` set, no `provider.order`.

