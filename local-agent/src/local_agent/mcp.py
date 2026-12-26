from langchain_mcp_adapters.client import MultiServerMCPClient

from local_agent.config import WORKSPACE

# Tools that don't require human approvation
READ_ONLY = {
    "read_text_file", "list_directory", "directory_tree", "search_files",
    "git_status", "git_diff_unstaged", "git_diff_staged", "git_log",
}
WRITE = {"write_file", "edit_file"}


async def load_mcp_tools():
    servers = {"filesystem": {
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-filesystem@2.4.1",
                 str(WORKSPACE)],
    }}
    if (WORKSPACE / ".git").exists():
        servers["git"] = {
            "transport": "stdio",
            "command": "uvx",
            "args": ["mcp-server-git@2026.11.27",
                     "--repository", str(WORKSPACE)],
        }

    tools = await MultiServerMCPClient(servers).get_tools()
    selected = [t for t in tools if t.name in READ_ONLY | WRITE]
    for t in selected:
        t.handle_tool_error = True  # error goes back to the model
    return selected
