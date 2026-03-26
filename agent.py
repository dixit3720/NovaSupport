"""
agent.py
Direct Anthropic SDK agent that orchestrates SQL and RAG tools.
Uses a manual agentic loop instead of LangGraph to avoid OAuth compatibility issues.
"""

import os

from tools import query_customer_database, search_policy_documents

OAUTH_PREFIX = "You are Claude Code, Anthropic's official CLI for Claude.\n\n"

SYSTEM_PROMPT = """You are John's intelligent customer support assistant at NovaSupportInc.
You help customer support executives quickly retrieve information from two sources:

1. **Customer Database** (SQL): Customer profiles, support ticket history, billing details, account status.
   → Use `query_customer_database` for any question about specific customers or their tickets.

2. **Policy Documents** (RAG): Refund policy, privacy policy, support SLAs, cancellation terms.
   → Use `search_policy_documents` for any question about company policies or procedures.

Guidelines:
- Always use a tool — never make up data.
- If a question spans both (e.g., "Does Ema qualify for a refund?"), use both tools and synthesize the answer.
- Be concise, professional, and empathetic in your responses.
- Format responses clearly with relevant details highlighted.
"""

TOOLS_DEFINITION = [
    {
        "name": "query_customer_database",
        "description": (
            "Use this tool to answer questions about customers and their support tickets. "
            "Input should be a natural language question about customer data, "
            "such as customer profiles, ticket history, billing, plans, or status."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "question": {
                    "type": "string",
                    "description": "Natural language question about customer data",
                }
            },
            "required": ["question"],
        },
    },
    {
        "name": "search_policy_documents",
        "description": (
            "Use this tool to answer questions about company policies. "
            "Input should be a natural language question about refund policy, "
            "privacy policy, support policy, SLAs, cancellations, or data rights."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "question": {
                    "type": "string",
                    "description": "Natural language question about company policies",
                }
            },
            "required": ["question"],
        },
    },
]


def _execute_tool(name: str, input_data: dict) -> str:
    if name == "query_customer_database":
        return query_customer_database.invoke(input_data)
    elif name == "search_policy_documents":
        return search_policy_documents.invoke(input_data)
    return f"Unknown tool: {name}"


def _get_client():
    import anthropic

    api_key = os.getenv("ANTHROPIC_API_KEY", "")
    if "oat" in api_key:
        headers = {
            "anthropic-beta": "claude-code-20250219,oauth-2025-04-20",
            "user-agent": "claude-cli/2.1.81 (external, cli)",
            "x-app": "cli",
            "anthropic-dangerous-direct-browser-access": "true",
        }
        client = anthropic.Anthropic(
            api_key=None, auth_token=api_key, default_headers=headers
        )
        # Prevent SDK from sending the OAuth token as x-api-key header
        # (SDK reads ANTHROPIC_API_KEY env var when api_key=None)
        client.api_key = None
        return client
    return anthropic.Anthropic(api_key=api_key)


def run_agent(question: str, chat_history: list[dict] | None = None) -> dict:
    """
    Run the agent with a question and optional chat history.
    Returns dict with 'answer' (str) and 'tool_used' (str).
    """
    api_key = os.getenv("ANTHROPIC_API_KEY", "")
    model = os.getenv("ANTHROPIC_MODEL", "claude-haiku-4-5")
    is_oauth = "oat" in api_key
    system = (OAUTH_PREFIX + SYSTEM_PROMPT) if is_oauth else SYSTEM_PROMPT

    client = _get_client()

    # Build message list
    messages = []
    if chat_history:
        for msg in chat_history[-6:]:
            role = msg["role"] if msg["role"] in ("user", "assistant") else "user"
            messages.append({"role": role, "content": msg["content"]})
    messages.append({"role": "user", "content": question})

    tools_used = []

    # Agentic loop
    while True:
        with client.messages.stream(
            model=model,
            max_tokens=4096,
            system=system,
            tools=TOOLS_DEFINITION,
            messages=messages,
        ) as stream:
            response = stream.get_final_message()

        if response.stop_reason == "tool_use":
            # Append assistant turn
            messages.append({"role": "assistant", "content": response.content})

            # Execute tools and collect results
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    if block.name == "query_customer_database":
                        tools_used.append("SQL Database")
                    elif block.name == "search_policy_documents":
                        tools_used.append("Policy Documents")

                    result = _execute_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result,
                    })

            messages.append({"role": "user", "content": tool_results})

        else:
            # end_turn or any other stop — extract text
            answer = next(
                (b.text for b in response.content if hasattr(b, "text")), ""
            )
            break

    tool_label = " + ".join(dict.fromkeys(tools_used)) if tools_used else "Direct Response"
    return {"answer": answer, "tool_used": tool_label}


if __name__ == "__main__":
    questions = [
        "Give me a quick overview of customer Ema's profile and past support ticket details.",
        "What is the current refund policy for annual subscriptions?",
        "Which customers have open critical tickets right now?",
    ]
    for q in questions:
        print(f"\nQ: {q}")
        result = run_agent(q)
        print(f"[Tool: {result['tool_used']}]")
        print(f"A: {result['answer'][:300]}...")
