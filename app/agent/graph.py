from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import SystemMessage, BaseMessage, trim_messages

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

MAX_HISTORY_TOKENS = 6000  

def _approx_token_counter(messages: list[BaseMessage]) -> int:
    total = 0
    for m in messages:
        content = m.content if isinstance(m.content, str) else str(m.content)
        total += max(1, len(content) // 4) + 4  # +4 for role/metadata overhead
    return total


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]


def build_agent(repo_path: str):
    tools = (
        make_repo_tools(repo_path)
        + make_dev_tools(repo_path)
        + [make_rag_tool(repo_path)]
    )
    llm = get_llm().bind_tools(tools)

    # def call_model(state: AgentState):
    #     messages = state["messages"]
    #     if not any(isinstance(m, SystemMessage) for m in messages):
    #         messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages
    #     response = llm.invoke(messages)
    #     return {"messages": [response]}

    def call_model(state: AgentState):
        messages = state["messages"]
        if not any(isinstance(m, SystemMessage) for m in messages):
            messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages

        # Keep only the most recent messages that fit the token budget.
        # start_on="human" avoids cutting off a dangling tool result without
        # its preceding tool-call message, which the API would reject.
        messages = trim_messages(
            messages,
            strategy="last",
            token_counter=_approx_token_counter,
            max_tokens=MAX_HISTORY_TOKENS,
            start_on="human",
            include_system=True,
        )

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
    """Invoke the agent for one turn, returning the final assistant text."""
    # Default recursion_limit (25) can be too low for a genuine multi-round
    # bug-fix loop (write_file -> run_tests -> write_file -> ...). 50 gives
    # ~12 fix/retest rounds before hitting the ceiling.
    config = {"configurable": {"thread_id": thread_id}, "recursion_limit": 50}
    result = compiled_graph.invoke(
        {"messages": [{"role": "user", "content": user_message}]}, config
    )
    return result["messages"][-1].content