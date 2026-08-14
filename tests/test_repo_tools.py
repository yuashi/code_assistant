import os
import tempfile
from app.tools.repo_tools import list_repo_tree, read_file_contents, grep_repo


def test_read_and_grep():
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "hello.py"), "w") as f:
            f.write("def greet():\n    return 'hi'\n")

        tree = list_repo_tree(d)
        assert "hello.py" in tree

        content = read_file_contents(d, "hello.py")
        assert "def greet" in content

        matches = grep_repo(d, "greet")
        assert "hello.py:1" in matches