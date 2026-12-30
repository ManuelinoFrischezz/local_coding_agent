"""
Agent module for building the local agent with MCP tools and middleware.

This module handles the core agent construction, including model initialization,
tool registration, and human-in-the-loop middleware for safe execution.
"""

from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langchain_ollama import ChatOllama
from langgraph.checkpoint.memory import InMemorySaver

from local_agent.config import MODEL_NAME, NUM_CTX
from local_agent.mcp.mcp import DynamicTools
from local_agent.prompts import load_system_prompt
from local_agent.tools.shell import run_command


def build_agent(servers):
    """
    Build the local agent with configured tools and middleware.

    Creates an LLM-powered agent that can execute commands, enable MCP servers,
    and interact with tools while respecting safety constraints through human-in-the-loop
    approval for non-automated actions.

    Args:
        servers (dict): Dictionary of MCP server configurations with 'loaded' and 'auto_approve' keys.

    Returns:
        AgentGraph: The configured LangChain agent graph ready for invocation.
    """
    # Initialize the Ollama LLM with configured model parameters
    model = ChatOllama(model=MODEL_NAME, num_ctx=NUM_CTX,
                       temperature=0, reasoning=False)
    
    # Create dynamic tools that can enable/disable MCP servers on demand
    dynamic = DynamicTools(servers)
    
    # Extract all loaded MCP tools from the server configurations
    mcp_tools = [t for s in servers.values() for t in s["loaded"]]
    
    # Define safe tools that don't require human approval (auto-approve list)
    safe = {n for s in servers.values() for n in s["auto_approve"]}
    
    # Configure human-in-the-loop middleware to interrupt on non-safe tool calls
    approval = HumanInTheLoopMiddleware(interrupt_on={
        t.name: True for t in [run_command, *mcp_tools] if t.name not in safe
    })
    
    # Create and return the agent with all configured components
    return create_agent(
        model=model,
        tools=[run_command, dynamic.enable_server, *mcp_tools],
        system_prompt=load_system_prompt(),
        middleware=[dynamic, approval],
        checkpointer=InMemorySaver(),
    )
