import sys
from langchain_mcp_adapters.client import MultiServerMCPClient


async def load_mcp_tools(repo_path: str):
    client = MultiServerMCPClient(
        {
            "code_assistant": {
                "command": sys.executable,
                "args": ["-m", "app.mcp_server.server"],
                "env": {"MCP_REPO_PATH": repo_path},
                "transport": "stdio",
            }
        }
    )
    return await client.get_tools()