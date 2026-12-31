"""
CLI for the local coding agent.

Provides an interactive chat interface and tools to view execution traces.
"""

import asyncio
import uuid

import typer

from local_agent.tracing import Tracer

app = typer.Typer(no_args_is_help=True)


async def chat() -> None:
    """
    Main chat loop for the local agent CLI.

    Initializes an agent with loaded MCP servers, then runs an interactive
    conversation loop where the user can ask questions. Handles multi-step
    actions by prompting the user to approve or reject each tool call.

    Returns:
        None
    """
    # Lazy import langgraph types for Command type
    from langgraph.types import Command

    # Import agent builder and MCP server loader
    from local_agent.agent import build_agent
    from local_agent.mcp import load_servers

    # Initialize the local agent with all loaded MCP servers
    agent = build_agent(await load_servers())

    # Set up configuration for conversation threading (fixed thread ID)
    config = {"configurable": {"thread_id": "1"}}

    # Generate a unique thread ID for this session
    thread_id = str(uuid.uuid4())

    # Main conversation loop: continuously read user input until exit command
    while (question := input("\n> ")) not in ("exit", "quit"):

        # Create tracer instance with current question and thread ID
        tracer = Tracer(question=question, thread_id=thread_id)
        # Update config with thread ID and tracer callback
        config = {"configurable": {"thread_id": thread_id}, "callbacks": [tracer]}

        # Send user's question to the agent and get response
        out = await agent.ainvoke(
            {"messages": [{"role": "user", "content": question}]}, config
        )

        # Handle multi-step actions where the agent needs user approval for each tool call
        while "__interrupt__" in out:
            decisions = []
            # Iterate through all pending tool calls requiring user confirmation
            for action in out["__interrupt__"][0].value["action_requests"]:
                answer = input(f"{action['name']}: {action['args']} [y/N] ")
                kind = "approve" if answer.lower() == "y" else "reject"
                decisions.append({"type": kind})

                # Log the user's approval decision
                tracer.log("approval", name=action["name"], args=action["args"], decision=kind)

            # Resume the agent execution with user's decisions
            out = await agent.ainvoke(
                Command(resume={"decisions": decisions}), config
            )
            # Log all tool calls made during this interrupted process for transparency
        # Print each message from the response
        for message in out["messages"]:
            # Print tool calls if they exist
            for call in getattr(message, "tool_calls", []):
                print(f"[tool] {call['name']} {call['args']}")
        # Print the final response from the agent
        print(out["messages"][-1].content)


@app.callback()
def root() -> None:
    """Local coding agent CLI."""


@app.command()
def run() -> None:
    """Starts the chat in the local folder."""
    # Run the chat coroutine in the event loop
    asyncio.run(chat())


@app.command()
def traces(limit: int = 15, full: bool = False) -> None:
    """Lists saved traces and shows the chosen one."""
    # Import trace viewer module
    from local_agent.tracing.viewer import browse

    # Call the browse function with limit and full flags
    browse(limit, full)


def main() -> None:
    """Entry point for the CLI application."""
    # Run the Typer app
    app()


if __name__ == "__main__":
    # Execute main entry point when run as script
    main()
