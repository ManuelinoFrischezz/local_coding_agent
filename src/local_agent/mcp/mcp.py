"""
MCP (Model Context Protocol) module for server management.

This module handles loading MCP servers from configuration files and provides
dynamic tool management through the DynamicTools middleware class.
"""

import yaml
import typer
import asyncio
from pathlib import Path

from langchain.tools import tool
from langchain.agents.middleware import AgentMiddleware
from langchain_mcp_adapters.client import MultiServerMCPClient

from local_agent.config import CONFIG_FILE, WORKSPACE


DEFAULT_FILE = Path(__file__).parent / "mcp_servers.yaml"
USER_FILE = CONFIG_FILE.parent / "mcp_servers.yaml"


async def load_servers() -> dict:
    """
    Load MCP servers from configuration files.

    Attempts to load from the user's custom configuration file first.
    Falls back to the default configuration if the user file doesn't exist.
    Only loads servers whose required dependencies exist in the workspace.
    Each loaded server's tools are extracted and configured with error handling.

    Returns:
        dict: Dictionary mapping server names to their configurations and loaded tools.
    """
    # Determine which file to use (user config or default)
    path = USER_FILE if USER_FILE.exists() else DEFAULT_FILE

    # Parse YAML configuration and initialize empty servers dictionary
    servers = {}

    # Iterate through each server configuration in the YAML file
    for name, cfg in yaml.safe_load(path.read_text()).items():
        # Skip servers that require dependencies not present in workspace
        if "requires" in cfg and not (WORKSPACE / cfg["requires"]).exists():
            continue

        # Configure MCP client with stdio transport and server-specific settings
        client = MultiServerMCPClient({name: {
            "transport": "stdio",
            "command": cfg["command"],
            "args": [a.replace("{workspace}", str(WORKSPACE))
                     for a in cfg["args"]],
        }})

        # Fetch all available tools from the server
        try:
            all_tools = await asyncio.wait_for(client.get_tools(), timeout=60)
        except Exception as error:
            typer.secho(
                f"Warning: server MCP '{name}' non disponibile "
                f"({type(error).__name__}), continuo senza.",
                fg=typer.colors.YELLOW,
                err=True,
            )
            continue

        tools = [t for t in all_tools if t.name in cfg["tools"]]

        # Configure each tool to handle errors properly
        for t in tools:
            t.handle_tool_error = True

        # Store server configuration with loaded tools list
        servers[name] = {**cfg, "loaded": tools}

    return servers


class DynamicTools(AgentMiddleware):
    """
    Middleware that exposes MCP server tools only after activation.

    The model calls enable_server to activate a server; until then,
    that server's tools are hidden from it.
    """

    def __init__(self, servers):
        super().__init__()
        self.servers = servers
        self.active = set()

        # Server list shown to the model in the tool description
        catalog = "\n".join(
            f"- {n}: {s['description']}" for n, s in servers.items()
        )

        @tool(
            "enable_server",
            description=f"Enable a server's tools. Available:\n{catalog}",
        )
        def enable_server(name: str) -> str:
            if name not in self.servers:
                return "Server inesistente"
            self.active.add(name)
            return f"Server {name} attivato: ora puoi usare i suoi tool"

        self.enable_server = enable_server

    async def awrap_model_call(self, request, handler):
        """Hide the tools of inactive servers before each model call."""
        hidden = {
            t.name
            for n, s in self.servers.items()
            if n not in self.active
            for t in s["loaded"]
        }
        visible = [t for t in request.tools if t.name not in hidden]
        return await handler(request.override(tools=visible))
