"""
tools.py
Core tool logic for the multi-agent system.
These functions are used by both the LangGraph agent and the MCP server.
"""

import os
import sqlite3
import textwrap

from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.tools import tool

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SQLITE_PATH = os.path.join(BASE_DIR, "db", "customer_support.db")
CHROMA_PATH = os.path.join(BASE_DIR, "db", "chroma")


def _get_llm():
    provider = os.getenv("LLM_PROVIDER", "anthropic").strip().lower()
    if provider == "claude2api":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=os.getenv("CLAUDE2API_MODEL", "claude-sonnet-4-20250514"),
            api_key=os.getenv("CLAUDE2API_KEY", ""),
            base_url=os.getenv("CLAUDE2API_BASE_URL", "http://localhost:8080/v1"),
            temperature=0,
        )
    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
            google_api_key=os.getenv("GEMINI_API_KEY", ""),
            temperature=0,
        )

    from langchain_anthropic import ChatAnthropic
    import anthropic

    api_key = os.getenv("ANTHROPIC_API_KEY", "")
    model = os.getenv("ANTHROPIC_MODEL", "claude-haiku-4-5")

    if "oat" in api_key:
        # OAuth token — mimic Claude Code headers (discovered from openclaw/pi-ai source)
        _OAUTH_HEADERS = {
            "anthropic-beta": "claude-code-20250219,oauth-2025-04-20",
            "user-agent": "claude-cli/2.1.81 (external, cli)",
            "x-app": "cli",
            "anthropic-dangerous-direct-browser-access": "true",
        }
        llm = ChatAnthropic(model=model, temperature=0, max_tokens=4096, anthropic_api_key="placeholder")
        _client = anthropic.Anthropic(
            api_key=None, auth_token=api_key, default_headers=_OAUTH_HEADERS
        )
        _client.api_key = None
        _async_client = anthropic.AsyncAnthropic(
            api_key=None, auth_token=api_key, default_headers=_OAUTH_HEADERS
        )
        _async_client.api_key = None
        llm._client = _client
        llm._async_client = _async_client
        return llm

    return ChatAnthropic(model=model, temperature=0, max_tokens=4096)


def _get_retriever():
    embeddings = HuggingFaceEmbeddings(
        model_name="all-MiniLM-L6-v2",
        model_kwargs={"device": "cpu"},
    )
    db = Chroma(
        persist_directory=CHROMA_PATH,
        embedding_function=embeddings,
        collection_name="policies",
    )
    return db.as_retriever(search_kwargs={"k": 5})


def _get_schema() -> str:
    conn = sqlite3.connect(SQLITE_PATH)
    cur = conn.cursor()
    cur.execute("SELECT sql FROM sqlite_master WHERE type='table'")
    schema = "\n\n".join(row[0] for row in cur.fetchall() if row[0])
    conn.close()
    return schema


# ─── SQL Tool ─────────────────────────────────────────────────────────────────

@tool
def query_customer_database(question: str) -> str:
    """
    Use this tool to answer questions about customers and their support tickets.
    Input should be a natural language question about customer data,
    such as customer profiles, ticket history, billing, plans, or status.
    """
    llm = _get_llm()
    schema = _get_schema()

    sql_prompt = textwrap.dedent(f"""
        You are an expert SQL assistant. Given the database schema below, write a
        single valid SQLite query to answer the user's question.

        Schema:
        {schema}

        Rules:
        - Output ONLY the raw SQL query with no explanation, no markdown, no backticks.
        - Use JOINs when the question spans customers and tickets.
        - Use LIKE for name searches (case-insensitive).
        - Limit results to 20 rows unless the user asks for all.

        Question: {question}

        SQL Query:
    """).strip()

    sql_response = llm.invoke(sql_prompt)
    sql_query = sql_response.content.strip().strip("```sql").strip("```").strip()

    try:
        conn = sqlite3.connect(SQLITE_PATH)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(sql_query)
        rows = cur.fetchall()
        conn.close()
    except Exception as e:
        return f"SQL execution error: {e}\nGenerated query was: {sql_query}"

    if not rows:
        return "No records found matching your query."

    columns = rows[0].keys()
    data_str = "\n".join(
        ", ".join(f"{col}: {row[col]}" for col in columns)
        for row in rows
    )

    summary_prompt = textwrap.dedent(f"""
        You are a helpful customer support assistant.
        Based on the following database results, provide a clear, concise,
        and well-formatted answer to the user's question.

        Question: {question}

        Database Results:
        {data_str}

        Answer:
    """).strip()

    summary = llm.invoke(summary_prompt)
    return summary.content


# ─── RAG Tool ─────────────────────────────────────────────────────────────────

@tool
def search_policy_documents(question: str) -> str:
    """
    Use this tool to answer questions about company policies.
    Input should be a natural language question about refund policy,
    privacy policy, support policy, SLAs, cancellations, or data rights.
    """
    retriever = _get_retriever()
    docs = retriever.invoke(question)

    if not docs:
        return "No relevant policy information found."

    context = "\n\n---\n\n".join(
        f"[{doc.metadata.get('policy', 'Policy')}]\n{doc.page_content}"
        for doc in docs
    )

    llm = _get_llm()
    prompt = textwrap.dedent(f"""
        You are a helpful customer support assistant with access to company policy documents.
        Use the provided policy excerpts to answer the customer's question accurately and clearly.
        If the answer is not in the provided context, say so honestly.

        Policy Excerpts:
        {context}

        Customer Question: {question}

        Answer:
    """).strip()

    response = llm.invoke(prompt)
    return response.content
