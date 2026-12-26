import asyncio

from langgraph.types import Command

from local_agent.agent import build_agent
from local_agent.mcp import load_mcp_tools


async def chat() -> None:
    mcp_tools = await load_mcp_tools()
    print("Available MCP tools:", [t.name for t in mcp_tools])
    agent = build_agent(mcp_tools)
    config = {"configurable": {"thread_id": "1"}}

    while (question := input("\n> ")) not in ("exit", "quit"):
        out = await agent.ainvoke(
            {"messages": [{"role": "user", "content": question}]}, config
        )
        while "__interrupt__" in out:
            decisions = []
            for action in out["__interrupt__"][0].value["action_requests"]:
                answer = input(f"{action['name']}: {action['args']} [y/N] ")
                kind = "approve" if answer.lower() == "y" else "reject"
                decisions.append({"type": kind})
            out = await agent.ainvoke(
                Command(resume={"decisions": decisions}), config
            )
            for message in out["messages"]:
                for call in getattr(message, "tool_calls", []):
                    print(f"[tool] {call['name']} {call['args']}")
        print(out["messages"][-1].content)

def main() -> None:
    asyncio.run(chat())

if __name__ == "__main__":
    main()
