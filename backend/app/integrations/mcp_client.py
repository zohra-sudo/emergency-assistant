
import os
from langchain_mcp_adapters.client import MultiServerMCPClient


MCP_SERVER_URL = os.getenv(
    "MCP_SERVER_URL",
    "http://localhost:8000/mcp"
)


async def get_mcp_tools():
    
    client = MultiServerMCPClient(
        {
            "mapping": {
                "url": MCP_SERVER_URL,
                "transport": "streamable_http",
            }
        }
    )

    tools = await client.get_tools()

    return tools
