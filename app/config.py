import os
os.environ["ANONYMIZED_TELEMETRY"] = "False"
from dotenv import load_dotenv

load_dotenv()

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq")
IS_CLOUD_DEPLOYMENT = os.getenv("IS_CLOUD_DEPLOYMENT", "false").lower() == "true"

GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROMA_DIR = os.path.join(BASE_DIR, "storage", "chroma")
DEFAULT_REPO_DIR = os.getenv("REPO_CLONE_DIR", os.path.join(BASE_DIR, "storage", "repos"))

os.makedirs(CHROMA_DIR, exist_ok=True)
os.makedirs(DEFAULT_REPO_DIR, exist_ok=True)

CHUNK_SIZE = 800
CHUNK_OVERLAP = 100

IGNORE_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".mypy_cache"}
IGNORE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".pdf", ".zip", ".lock", ".ico", ".svg"}
IGNORE_FILENAMES = {".env", ".env.local", ".env.production"}