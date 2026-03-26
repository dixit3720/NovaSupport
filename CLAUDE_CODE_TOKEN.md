# Using Claude Code OAuth Tokens in Python Apps

Claude Code OAuth tokens (`sk-ant-oat01-...`) are obtained via `claude setup-token` and work
differently from paid API keys (`sk-ant-api03-...`). This guide tells you exactly how to use them.

---

## How to detect an OAuth token

```python
is_oauth = "oat" in os.getenv("ANTHROPIC_API_KEY", "")
```

---

## The correct way to create an Anthropic client

```python
import anthropic

api_key = os.getenv("ANTHROPIC_API_KEY", "")

if "oat" in api_key:
    client = anthropic.Anthropic(
        api_key=None,           # do NOT pass the token here
        auth_token=api_key,     # pass it here instead → sends Authorization: Bearer <token>
        default_headers={
            "anthropic-beta": "claude-code-20250219,oauth-2025-04-20",
            "user-agent": "claude-cli/2.1.81 (external, cli)",
            "x-app": "cli",
            "anthropic-dangerous-direct-browser-access": "true",
        },
    )
    # CRITICAL: null out api_key after construction.
    # When api_key=None, the SDK reads ANTHROPIC_API_KEY from the environment and
    # stores it in client.api_key, then sends it as the x-api-key header alongside
    # Authorization: Bearer. Since an OAuth token is not a valid API key, the API
    # rejects the request with 401 "invalid x-api-key". Nulling it out suppresses
    # the x-api-key header entirely.
    client.api_key = None
else:
    client = anthropic.Anthropic(api_key=api_key)
```

---

## Required headers

| Header | Value |
|--------|-------|
| `anthropic-beta` | `claude-code-20250219,oauth-2025-04-20` |
| `user-agent` | `claude-cli/2.1.81 (external, cli)` |
| `x-app` | `cli` |
| `anthropic-dangerous-direct-browser-access` | `true` |

**Do not add** `fine-grained-tool-streaming-2025-05-14` to the beta list — it breaks tool use.

---

## System prompt requirement

The system prompt **must** start with exactly this prefix:

```
You are Claude Code, Anthropic's official CLI for Claude.
```

Without this prefix, requests with tools will return `400 invalid_request_error`.

```python
SYSTEM = "You are Claude Code, Anthropic's official CLI for Claude.\n\n" + your_system_prompt
```

---

## Streaming is required

Always use streaming. Non-streaming requests above a certain token threshold fail.

```python
with client.messages.stream(
    model="claude-haiku-4-5",
    max_tokens=4096,
    system=SYSTEM,
    messages=messages,
) as stream:
    response = stream.get_final_message()
```

---

## Model compatibility

Only `claude-haiku-4-5` is confirmed to work with OAuth tokens.
Other models (`claude-sonnet-*`, `claude-opus-*`) may return 400 errors.

---

## Tool use

Tool definitions work normally — just ensure the system prompt prefix is in place:

```python
tools = [
    {
        "name": "my_tool",
        "description": "...",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    }
]

with client.messages.stream(
    model="claude-haiku-4-5",
    max_tokens=4096,
    system=SYSTEM,
    tools=tools,
    messages=messages,
) as stream:
    response = stream.get_final_message()
```

---

## Using with LangChain / LangGraph (ChatAnthropic)

Avoid `langchain_anthropic.ChatAnthropic` with OAuth tokens if possible — it has known
incompatibilities. Use the raw Anthropic SDK instead.

If you must use `ChatAnthropic`, replace its internal clients after construction:

```python
from langchain_anthropic import ChatAnthropic

llm = ChatAnthropic(model="claude-haiku-4-5", max_tokens=4096, streaming=True, anthropic_api_key="placeholder")
llm._client = client       # the anthropic.Anthropic client built above
llm._async_client = async_client  # anthropic.AsyncAnthropic built the same way
```

But prefer the direct SDK agentic loop over LangGraph for OAuth tokens.

---

## Common errors and fixes

| Error | Cause | Fix |
|-------|-------|-----|
| `401 invalid x-api-key` | SDK reading `ANTHROPIC_API_KEY` env var and sending as `x-api-key` | Set `client.api_key = None` after construction |
| `401 OAuth authentication is currently not supported` | Missing beta headers | Add `anthropic-beta: claude-code-20250219,oauth-2025-04-20` |
| `400 Error` (vague) | System prompt missing the Claude Code prefix | Prepend `"You are Claude Code, Anthropic's official CLI for Claude.\n\n"` |
| `400 Error` with tools | `fine-grained-tool-streaming-2025-05-14` in beta header | Remove that beta flag |
| `ValueError: Streaming is required` | LangChain + large max_tokens without streaming | Set `streaming=True` and `max_tokens ≤ 4096` |

---

## Minimal working example

```python
import os, anthropic
from dotenv import load_dotenv
load_dotenv()

api_key = os.getenv("ANTHROPIC_API_KEY", "")

client = anthropic.Anthropic(
    api_key=None,
    auth_token=api_key,
    default_headers={
        "anthropic-beta": "claude-code-20250219,oauth-2025-04-20",
        "user-agent": "claude-cli/2.1.81 (external, cli)",
        "x-app": "cli",
        "anthropic-dangerous-direct-browser-access": "true",
    },
)
client.api_key = None  # suppress x-api-key header

SYSTEM = "You are Claude Code, Anthropic's official CLI for Claude.\n\nYou are a helpful assistant."

with client.messages.stream(
    model="claude-haiku-4-5",
    max_tokens=1024,
    system=SYSTEM,
    messages=[{"role": "user", "content": "Hello!"}],
) as stream:
    print(stream.get_final_message().content[0].text)
```
