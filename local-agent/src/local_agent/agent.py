from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langchain_ollama import ChatOllama
from langgraph.checkpoint.memory import InMemorySaver

from local_agent.config import MODEL_NAME, NUM_CTX
from local_agent.mcp import READ_ONLY
from local_agent.prompts import load_system_prompt
from local_agent.tools.shell import run_command


def build_agent(extra_tools=()):
    model = ChatOllama(model=MODEL_NAME, num_ctx=NUM_CTX, temperature=0)
    tools = [run_command, *extra_tools]
    approval = HumanInTheLoopMiddleware(
        interrupt_on={t.name: True for t in tools if t.name not in READ_ONLY}
    )
    return create_agent(
        model=model,
        tools=[run_command, *extra_tools],
        system_prompt=load_system_prompt(),
        middleware=[approval],
        checkpointer=InMemorySaver(),
    )
