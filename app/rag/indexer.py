import os
import hashlib
from langchain_community.vectorstores import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter, Language
from langchain_core.documents import Document
from app import config

_EXT_LANGUAGE_MAP = {
    ".py": Language.PYTHON,
    ".js": Language.JS,
    ".jsx": Language.JS,
    ".ts": Language.TS,
    ".tsx": Language.TS,
    ".java": Language.JAVA,
    ".go": Language.GO,
    ".rs": Language.RUST,
    ".cpp": Language.CPP,
    ".c": Language.C,
    ".rb": Language.RUBY,
}

_embeddings = None


def get_embeddings():
    global _embeddings
    if _embeddings is None:
        _embeddings = HuggingFaceEmbeddings(model_name=config.EMBEDDING_MODEL)
    return _embeddings


def _collection_name(repo_path: str) -> str:
    return "repo_" + hashlib.sha1(repo_path.encode()).hexdigest()[:16]


def _splitter_for(ext: str) -> RecursiveCharacterTextSplitter:
    lang = _EXT_LANGUAGE_MAP.get(ext)
    if lang:
        return RecursiveCharacterTextSplitter.from_language(
            language=lang, chunk_size=config.CHUNK_SIZE, chunk_overlap=config.CHUNK_OVERLAP
        )
    return RecursiveCharacterTextSplitter(
        chunk_size=config.CHUNK_SIZE, chunk_overlap=config.CHUNK_OVERLAP
    )


def index_repo(repo_path: str, progress_callback=None) -> int:
    documents = []
    for root, dirs, files in os.walk(repo_path):
        dirs[:] = [d for d in dirs if d not in config.IGNORE_DIRS and not d.startswith(".")]
        for fname in files:
            _, ext = os.path.splitext(fname)
            if ext in config.IGNORE_EXTENSIONS or fname in config.IGNORE_FILENAMES:
                continue
            full_path = os.path.join(root, fname)
            rel_path = os.path.relpath(full_path, repo_path)
            try:
                with open(full_path, "r", errors="ignore") as f:
                    text = f.read()
            except (UnicodeDecodeError, PermissionError, IsADirectoryError):
                continue
            if not text.strip():
                continue

            splitter = _splitter_for(ext)
            chunks = splitter.split_text(text)
            for i, chunk in enumerate(chunks):
                documents.append(
                    Document(page_content=chunk, metadata={"source": rel_path, "chunk_index": i})
                )
            if progress_callback:
                progress_callback(rel_path)

    if not documents:
        return 0

    vectordb = Chroma(
        collection_name=_collection_name(repo_path),
        embedding_function=get_embeddings(),
        persist_directory=config.CHROMA_DIR,
    )
    try:
        vectordb.delete_collection()
    except Exception:
        pass
    vectordb = Chroma(
        collection_name=_collection_name(repo_path),
        embedding_function=get_embeddings(),
        persist_directory=config.CHROMA_DIR,
    )
    vectordb.add_documents(documents)
    return len(documents)


def get_retriever(repo_path: str, k: int = 6):
    vectordb = Chroma(
        collection_name=_collection_name(repo_path),
        embedding_function=get_embeddings(),
        persist_directory=config.CHROMA_DIR,
    )
    return vectordb.as_retriever(search_kwargs={"k": k})