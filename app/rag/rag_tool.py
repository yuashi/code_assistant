from langchain_core.tools import tool
from app.rag.indexer import get_retriever


def make_rag_tool(repo_path: str):
    @tool
    def semantic_code_search(query: str) -> str:
        """
        Search the repo's indexed code by meaning (not exact text) — good for
        questions like 'where is authentication handled'. Requires the repo
        to have been indexed first.
        """
        retriever = get_retriever(repo_path)
        docs = retriever.invoke(query)
        if not docs:
            return "No relevant code found. Has this repo been indexed yet?"
        blocks = []
        for d in docs:
            src = d.metadata.get("source", "unknown")
            blocks.append(f"--- {src} ---\n{d.page_content}")
        return "\n\n".join(blocks)

    return semantic_code_search