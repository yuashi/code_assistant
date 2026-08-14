import os
import subprocess
from langchain_core.tools import tool


def make_dev_tools(repo_path: str):
    @tool
    def write_file(relative_file_path: str, new_content: str) -> str:
        """
        Overwrite (or create) a file with new_content. Always read the file
        first with read_file so you don't clobber unrelated code.
        """
        full_path = os.path.normpath(os.path.join(repo_path, relative_file_path))
        if not full_path.startswith(os.path.normpath(repo_path)):
            return "Error: path escapes repo root, refused."
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "w") as f:
            f.write(new_content)
        return f"Wrote {len(new_content)} chars to {relative_file_path}"

    @tool
    def run_tests(test_path: str = "", timeout_seconds: int = 60) -> str:
        """
        Run pytest in the repo (optionally scoped to test_path) and return
        the captured output, including failures/tracebacks.
        """
        cmd = ["python", "-m", "pytest", "-q"]
        if test_path:
            cmd.append(test_path)
        try:
            result = subprocess.run(
                cmd, cwd=repo_path, capture_output=True, text=True, timeout=timeout_seconds
            )
        except subprocess.TimeoutExpired:
            return f"Tests timed out after {timeout_seconds}s."
        except FileNotFoundError:
            return "pytest not found in this environment."
        output = (result.stdout or "") + "\n" + (result.stderr or "")
        return output[-4000:]

    return [write_file, run_tests]