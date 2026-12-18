from typing import Set

IGNORE_DIRS: Set[str] = {
    ".git",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    ".idea",
    ".vscode",
    "build",
    "dist",
}

IGNORE_FILES: Set[str] = {
    "uv.lock"
}
