from mcp.server.fastmcp import FastMCP

mcp = FastMCP(
    "emergency-assistant",
    host="0.0.0.0",
    port=8000
)

@mcp.tool()
def hello(name: str = "Team") -> str:
    """Outil de test MCP."""
    return f"Hello {name}! MCP server is running."

if __name__ == "__main__":
    mcp.run(transport="streamable-http")