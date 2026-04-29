import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Set

from .constants import IGNORE_DIRS


def get_git_changes():
    try:
        # Run the git command to get a machine-readable status
        result = subprocess.run(
            ["git", "status", "--porcelain", "-u"],
            capture_output=True,
            text=True,
            check=True,
        )

        changed_files = []

        # Parse the output line by line
        for line in result.stdout.splitlines():
            if line:
                # The first 2 characters are the status, index 3 onwards is the path
                file_path = line[3:]

                # Git wraps paths with spaces in quotes, so we strip them
                file_path = file_path.strip('"')
                changed_files.append(file_path)

        return changed_files

    except subprocess.CalledProcessError as e:
        print(f"Git command failed: {e}")
        return []
    except FileNotFoundError:
        print("Git is not installed or not found in system PATH.")
        return []


def build_directory_tree(
    path: Path, depth: int = 0, ignore_dirs: Optional[Set[str]] = None
) -> List[str]:
    """Recursively builds and returns a list of strings representing a directory tree."""
    if ignore_dirs is None:
        ignore_dirs = IGNORE_DIRS

    tree_lines = []
    indent = "  " * depth

    # Add the current directory name
    if depth == 0:
        tree_lines.append(f"{path.name}/")
    else:
        tree_lines.append(f"{indent}{path.name}/")

    try:
        # Sort directories first, then files, for a cleaner visual tree
        entries = sorted(path.iterdir(), key=lambda e: (e.is_file(), e.name.lower()))
    except PermissionError:
        tree_lines.append(f"{indent}  [Permission Denied]")
        return tree_lines

    for entry in entries:
        # Ignore hidden files/folders and specific blacklisted directories
        if entry.name.startswith(".") or entry.name in ignore_dirs:
            continue

        if entry.is_dir():
            tree_lines.extend(build_directory_tree(entry, depth + 1, ignore_dirs))
        elif entry.is_file():
            tree_lines.append(f"{indent}  {entry.name}")

    return tree_lines


def build_file_contents(file_paths: List[Path]) -> str:
    """Reads file contents and formats them into a single string block."""
    text_blocks = []

    for file in file_paths:
        if not file.exists():
            print(f"Warning: File does not exist: {file}", file=sys.stderr)
            continue
        if not file.is_file():
            print(f"Warning: Not a regular file: {file}", file=sys.stderr)
            continue

        try:
            # Explicitly state encoding, and catch binary files that fail to decode
            content = file.read_text(encoding="utf-8")
            text_blocks.append(
                f"===== BEGIN FILE {file} =====\n{content}\n===== END FILE {file} =====\n"
            )
            print(f"Read: {file}")
        except UnicodeDecodeError:
            print(
                f"Warning: Skipping binary or non-UTF-8 file: {file}", file=sys.stderr
            )
        except Exception as e:
            print(f"Error reading {file}: {e}", file=sys.stderr)

    return "\n".join(text_blocks)
