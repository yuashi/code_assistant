import os
from mcp.server.fastmcp import FastMCP
from app.tools.repo_tools import list_repo_tree, read_file_contents, grep_repo

REPO_PATH = os.getenv("MCP_REPO_PATH", os.getcwd())

mcp = FastMCP("code-assistant-tools")


@mcp.tool()
def repo_tree(max_entries: int = 500) -> str:
    """List the file/directory tree of the configured repository."""
    return list_repo_tree(REPO_PATH, max_entries)


@mcp.tool()
def read_file(relative_file_path: str) -> str:
    """Read a file's contents given a path relative to the repo root."""
    return read_file_contents(REPO_PATH, relative_file_path)


@mcp.tool()
def search_code(pattern: str) -> str:
    """Regex search across all files in the repo."""
    return grep_repo(REPO_PATH, pattern)


@mcp.tool()
def write_file(relative_file_path: str, new_content: str) -> str:
    """Overwrite or create a file with new_content."""
    full_path = os.path.normpath(os.path.join(REPO_PATH, relative_file_path))
    if not full_path.startswith(os.path.normpath(REPO_PATH)):
        return "Error: path escapes repo root, refused."
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w") as f:
        f.write(new_content)
    return f"Wrote {len(new_content)} chars to {relative_file_path}"


if __name__ == "__main__":
    mcp.run(transport="stdio")