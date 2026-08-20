# Coding Assistant

Agentic coding assistant built with LangChain, LangGraph, RAG, and MCP. Explores a repository, searches code (exact + semantic), explains code, and helps fix bugs via a tool-calling agent loop.

## Architecture

```
Streamlit UI --> LangGraph agent (tool-calling loop, per-session memory)
                      |
      +---------------+----------------+------------------+
      |                                |                  |
Repo tools                      RAG (Chroma +        Dev tools
(tree/read/grep)                 local embeddings)    (write_file, run_tests)
      |
      +-- also exposed as an MCP server (app/mcp_server/server.py)
```

- **LLM**: Groq, model - llama-3.3-70b-versatile
- **Embeddings**: `sentence-transformers/all-MiniLM-L6-v2`
- **Vector store**: Chroma, file-based, per-repo collections
- **Orchestration**: LangGraph tool-calling loop with `MemorySaver` checkpointing
- **MCP**: `mcp` SDK exposes tools over the protocol; `langchain-mcp-adapters` can consume them from the agent instead of in-process

## Setup

```bash
git clone https://github.com/yuashi/code_assistant.git
cd code_assistant
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Get a free Groq key at [console.groq.com/keys](https://console.groq.com/keys) and set it in `.env`:

```
LLM_PROVIDER=groq
GROQ_API_KEY=your_key_here
GROQ_MODEL=llama-3.3-70b-versatile
REPO_CLONE_DIR=<project>/storage/repos (default if not set) , override to clone repos elsewhere, e.g. `C:/CodeAssistantRepos`
```

Run:

```bash
streamlit run streamlit_app.py
```

## Project layout

```
app/
  config.py          # provider switches, paths, ignore rules
  llm.py              # Groq
  tools/
    repo_tools.py       # tree, read, grep — reused by the MCP server
    dev_tools.py          # write_file, run_tests
  rag/
    indexer.py              # chunk + embed + store in Chroma
    rag_tool.py               # semantic_code_search tool
  agent/
    graph.py                   # LangGraph agent
    mcp_client.py                # consume tools via MCP instead of in-process
  mcp_server/
    server.py                     # exposes tools over MCP
tests/
streamlit_app.py                    # chat UI
```

## Testing the MCP server independently

```bash
export MCP_REPO_PATH=$(pwd)
npx -y @modelcontextprotocol/inspector python -m app.mcp_server.server
```

Opens a local web UI to call `repo_tree`, `read_file`, `search_code`, and `write_file` directly, without the LangGraph agent or Streamlit in the loop.

## Known limitations

- Full re-index on every run (no incremental updates)
- No git-aware tools (diff, blame, commit)
- Currenlty runs on free tier, therefore has access to limited tokens.
- Deployed version cannot create repo, add/edit files in the user's local environment.

## Author

Ayushi Singh
