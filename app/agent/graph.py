from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import SystemMessage

from app.llm import get_llm
from app.tools.repo_tools import make_repo_tools
from app.tools.dev_tools import make_dev_tools
from app.rag.rag_tool import make_rag_tool

SYSTEM_PROMPT = """You are a coding assistant working inside a specific repository.
You have tools to: view the file tree, read files, grep for exact text, semantically
search indexed code, write/overwrite files, and run the test suite.

Guidelines:
- Always look before you leap: use repo_tree/read_file/search before editing anything.
- When fixing a bug: reproduce it by running tests, form a hypothesis, make the
  smallest edit that could fix it, re-run tests, and repeat until green or you've
  exhausted reasonable attempts (explain why if you stop).
- When explaining code: read the relevant file(s) fully before explaining, and
  reference actual function/class names from the file, not guesses.
- Never invent file contents you haven't read.
"""


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]


def build_agent(repo_path: str):
    tools = (
        make_repo_tools(repo_path)
        + make_dev_tools(repo_path)
        + [make_rag_tool(repo_path)]
    )
    llm = get_llm().bind_tools(tools)

    def call_model(state: AgentState):
        messages = state["messages"]
        if not any(isinstance(m, SystemMessage) for m in messages):
            messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages
        response = llm.invoke(messages)
        return {"messages": [response]}

    graph = StateGraph(AgentState)
    graph.add_node("agent", call_model)
    graph.add_node("tools", ToolNode(tools))
    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", tools_condition)
    graph.add_edge("tools", "agent")

    checkpointer = MemorySaver()
    return graph.compile(checkpointer=checkpointer)


def run_agent(compiled_graph, repo_path: str, user_message: str, thread_id: str = "default"):
    config = {"configurable": {"thread_id": thread_id}}
    result = compiled_graph.invoke(
        {"messages": [{"role": "user", "content": user_message}]}, config
    )
    return result["messages"][-1].content