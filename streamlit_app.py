import os
import uuid
import streamlit as st
from git import Repo

from app import config
from app.rag.indexer import index_repo
from app.agent.graph import build_agent, run_agent

st.set_page_config(page_title="Coding Assistant", layout="wide")
st.title("🧑‍💻 Coding Assistant")
st.caption("Github Repo exploration, code search, explanation, and bug fixing.")
st.info(
    "‼️ This tool currently runs on a free tier.It might not work for large repositories. If you get an error about max token limit reached, clear the conversation and try again.\n\n"
    "💡 **Want to edit files directly on your computer?**\n\n"
    "Because Streamlit Cloud runs on a remote server, file modifications are restricted to temporary cloud storage. "
    "To let the agent inspect and modify code directly on your local machine, run the app locally\n\n"
    "Visit https://github.com/yuashi/code_assistant for more info"
)

if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())
if "messages" not in st.session_state:
    st.session_state.messages = []
if "repo_path" not in st.session_state:
    st.session_state.repo_path = None
if "agent" not in st.session_state:
    st.session_state.agent = None
if "indexed" not in st.session_state:
    st.session_state.indexed = False

with st.sidebar:
    st.header("Repository")
    if config.IS_CLOUD_DEPLOYMENT:
        mode = "Clone GitHub URL"
        st.caption("Paste a public GitHub URL to clone and index it.")
    else:
        mode = st.radio("Source", ["Clone GitHub URL", "Local path"], label_visibility="collapsed")

    if mode == "Clone GitHub URL":
        repo_url = st.text_input("GitHub clone with https", placeholder="https://github.com/owner/repo.git")
        if st.button("Clone", use_container_width=True) and repo_url:
            dest = os.path.join(config.DEFAULT_REPO_DIR, repo_url.rstrip("/").split("/")[-1])
            with st.spinner("Cloning..."):
                if not os.path.exists(dest):
                    Repo.clone_from(repo_url, dest)
                st.session_state.repo_path = dest
                st.session_state.agent = None
                st.session_state.indexed = False
            st.success(f"Cloned to {dest}")
    else:
        local_path = st.text_input("Local repo path", value=st.session_state.repo_path or "")
        if st.button("Use this path", use_container_width=True) and local_path:
            if os.path.isdir(local_path):
                st.session_state.repo_path = local_path
                st.session_state.agent = None
                st.session_state.indexed = False
                st.success("Repo set.")
            else:
                st.error("Not a valid directory.")

    if st.session_state.repo_path:
        st.divider()
        st.write(f"**Active repo:** `{st.session_state.repo_path}`")
        if st.session_state.indexed == False and st.button("Index for semantic search (RAG)", use_container_width=True):
            with st.spinner("Chunking + embedding (local, free)..."):
                n = index_repo(st.session_state.repo_path)
            st.session_state.indexed = True
            st.success(f"Indexed {n} chunks.")
        st.caption("Indexing is optional — grep search and file reading work without it.")

    st.divider()
    if st.button("Clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.thread_id = str(uuid.uuid4())

if not st.session_state.repo_path:
    st.info("Set a repository in the sidebar to get started.")
    st.stop()

if st.session_state.agent is None:
    st.session_state.agent = build_agent(st.session_state.repo_path)

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

user_input = st.chat_input("Ask about this repo, search code, or ask for a fix...")
if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                response = run_agent(
                    st.session_state.agent,
                    st.session_state.repo_path,
                    user_input,
                    thread_id=st.session_state.thread_id,
                )
            except Exception as e:
                response = f"Error: {e}"
        st.markdown(response)
    st.session_state.messages.append({"role": "assistant", "content": response})