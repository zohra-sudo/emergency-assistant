
from fastmcp import FastMCP

from app.tools.mapping_tools import register_mapping_tools


# 1. Create the MCP server
mcp = FastMCP("Emergency Mapping Server")


# 2. Register geographic tools
register_mapping_tools(mcp)


# 3. Start the MCP server
if __name__ == "__main__":
    mcp.run(
        transport="http",
        host="0.0.0.0",
        port=8000,
        path="/mcp"
    )
