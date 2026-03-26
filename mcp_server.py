"""
mcp_server.py
Standalone MCP server exposing SQL and RAG tools.
Can be used by any MCP client (Claude Desktop, etc.)

Run: python mcp_server.py
"""

from mcp.server.fastmcp import FastMCP
from tools import query_customer_database, search_policy_documents

mcp = FastMCP("NovaSupport Customer Support MCP Server")


@mcp.tool()
def query_customer_data(question: str) -> str:
    """
    Query structured customer data from the SQL database using natural language.
    Use for questions about customer profiles, support ticket history,
    billing plans, account status, and any customer-specific information.

    Args:
        question: A natural language question about customer data.

    Returns:
        A human-readable summary of the query results.
    """
    return query_customer_database.invoke(question)


@mcp.tool()
def search_policy_docs(question: str) -> str:
    """
    Search company policy documents using natural language.
    Use for questions about refund policy, privacy policy, support SLAs,
    cancellation terms, data rights, and any company policy topics.

    Args:
        question: A natural language question about company policies.

    Returns:
        A policy-grounded answer to the question.
    """
    return search_policy_documents.invoke(question)


if __name__ == "__main__":
    print("Starting NovaSupport MCP Server...")
    mcp.run(transport="stdio")
