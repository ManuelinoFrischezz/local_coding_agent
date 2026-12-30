import asyncio

from langgraph.types import Command

from local_agent.agent import build_agent
from local_agent.mcp import load_servers


async def chat() -> None:
    """
    Main chat loop for the local agent CLI.

    Initializes an agent with loaded MCP servers, then runs an interactive
    conversation loop where the user can ask questions. Handles multi-step
    actions by prompting the user to approve or reject each tool call.

    Returns:
        None
    """
    # Initialize the local agent with all loaded MCP servers
    agent = build_agent(await load_servers())

    # Set up configuration for conversation threading (fixed thread ID)
    config = {"configurable": {"thread_id": "1"}}

    # Main conversation loop: continuously read user input until exit command
    while (question := input("\n> ")) not in ("exit", "quit"):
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
            # Resume the agent execution with user's decisions
            out = await agent.ainvoke(
                Command(resume={"decisions": decisions}), config
            )
            # Log all tool calls made during this interrupted process for transparency
            for message in out["messages"]:
                for call in getattr(message, "tool_calls", []):
                    print(f"[tool] {call['name']} {call['args']}")
        # Print the final response from the agent
        print(out["messages"][-1].content)


def main() -> None:
    """
    Entry point for the CLI application.

    Runs the chat loop as an async task using asyncio.

    Returns:
        None
    """
    # Start the chat loop as an async task
    asyncio.run(chat())


if __name__ == "__main__":
    main()
