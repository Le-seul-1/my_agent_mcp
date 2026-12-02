"""MCP toolsets used by the YAML agents.

The Firecrawl MCP server is launched through ``npx`` and needs the
``FIRECRAWL_API_KEY`` environment variable. ADK YAML configs cannot interpolate
environment variables and refuse stdio MCP servers declared directly in YAML,
so the toolset is built here in Python and referenced from ``research_agent.yaml``
with ``tools: [{name: mcp_tools.firecrawl_toolset}]``.
"""

import os

from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from google.adk.tools.mcp_tool.mcp_toolset import McpToolset
from mcp import StdioServerParameters

firecrawl_toolset = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command="npx",
            args=["-y", "firecrawl-mcp"],
            env={
                "FIRECRAWL_API_KEY": os.environ.get("FIRECRAWL_API_KEY", ""),
            },
        ),
        # npx may need more than the default 5s to download/start the server.
        timeout=60,
    ),
)
