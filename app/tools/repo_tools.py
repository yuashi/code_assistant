import os
import re
import json
from langchain_core.tools import tool
from app import config


def _is_ignored(path: str) -> bool:
    parts = path.split(os.sep)
    if any(p in config.IGNORE_DIRS for p in parts):
        return True
    _, ext = os.path.splitext(path)
    return ext in config.IGNORE_EXTENSIONS


def list_repo_tree(repo_path: str, max_entries: int = 500) -> str:
    lines = []
    count = 0
    for root, dirs, files in os.walk(repo_path):
        dirs[:] = [d for d in dirs if d not in config.IGNORE_DIRS and not d.startswith(".")]
        rel_root = os.path.relpath(root, repo_path)
        depth = 0 if rel_root == "." else rel_root.count(os.sep) + 1
        if rel_root != ".":
            lines.append(f"{'  ' * depth}{os.path.basename(root)}/")
        for f in sorted(files):
            if _is_ignored(os.path.join(rel_root, f)):
                continue
            lines.append(f"{'  ' * (depth + 1)}{f}")
            count += 1
            if count >= max_entries:
                lines.append("... (truncated)")
                return "\n".join(lines)
    return "\n".join(lines) if lines else "(empty repo)"


def read_file_contents(repo_path: str, relative_file_path: str, max_chars: int = 8000) -> str:
    full_path = os.path.normpath(os.path.join(repo_path, relative_file_path))
    if not full_path.startswith(os.path.normpath(repo_path)):
        return "Error: path escapes repo root, refused."
    if not os.path.isfile(full_path):
        return f"Error: {relative_file_path} is not a file."

    # Special handling for Jupyter Notebooks
    if relative_file_path.endswith('.ipynb'):
        try:
            with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                notebook = json.load(f)
            
            parsed_cells = []
            for idx, cell in enumerate(notebook.get("cells", [])):
                cell_type = cell.get("cell_type", "code")
                source = "".join(cell.get("source", []))
                
                if cell_type == "code":
                    parsed_cells.append(f"# [In {idx}]\n{source}")
                elif cell_type == "markdown":
                    parsed_cells.append(f"''' [Markdown {idx}]\n{source}\n'''")
            
            content = "\n\n".join(parsed_cells)
        except Exception as e:
            return f"Error parsing notebook JSON: {e}"
    else:
        with open(full_path, "r", errors="ignore") as f:
            content = f.read(max_chars + 1)

    if len(content) > max_chars:
        content = content[:max_chars] + "\n... (truncated)"
        
    return content


def grep_repo(repo_path: str, pattern: str, max_matches: int = 50) -> str:
    try:
        regex = re.compile(pattern)
    except re.error as e:
        return f"Invalid regex: {e}"

    results = []
    for root, dirs, files in os.walk(repo_path):
        dirs[:] = [d for d in dirs if d not in config.IGNORE_DIRS and not d.startswith(".")]
        for fname in files:
            rel = os.path.relpath(os.path.join(root, fname), repo_path)
            if _is_ignored(rel):
                continue
            full = os.path.join(root, fname)
            try:
                with open(full, "r", errors="ignore") as fh:
                    for i, line in enumerate(fh, 1):
                        if regex.search(line):
                            results.append(f"{rel}:{i}: {line.strip()[:200]}")
                            if len(results) >= max_matches:
                                return "\n".join(results)
            except (UnicodeDecodeError, PermissionError):
                continue
    return "\n".join(results) if results else "No matches found."


def make_repo_tools(repo_path: str):
    @tool
    def repo_tree(max_entries: int = 500) -> str:
        """List the file/directory tree of the current repository."""
        return list_repo_tree(repo_path, max_entries)

    @tool
    def read_file(relative_file_path: str) -> str:
        """Read the contents of a file given its path relative to the repo root."""
        return read_file_contents(repo_path, relative_file_path)

    @tool
    def search_code(pattern: str) -> str:
        """Regex search across all files in the repo. Returns file:line:matched text."""
        return grep_repo(repo_path, pattern)

    return [repo_tree, read_file, search_code]