import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Set

import questionary

from .constants import IGNORE_DIRS


def interactive_filter(paths: List[Path]) -> List[Path]:
    """Interactively filters a list of paths using a CLI checklist."""
    if not paths:
        return []

    if questionary is None:
        print(
            "Warning: 'questionary' module not found. Proceeding with all files.\n"
            "To enable the interactive UI, run: pip install questionary",
            file=sys.stderr,
        )
        return paths

    choices = [str(p) for p in paths]
    selected = questionary.checkbox(
        "Select files to include (Space to toggle, Enter to confirm):", choices=choices
    ).ask()

    # ask() returns None if the user cancels (e.g., via Ctrl+C)
    if selected is None:
        print("Operation cancelled by user.", file=sys.stderr)
        sys.exit(0)

    return [Path(p) for p in selected]


def get_git_changes() -> List[Path]:
    """Returns a list of Paths for files that have uncommitted git changes."""
    try:
        result = subprocess.run(
            ["git", "status", "--porcelain", "-u"],
            capture_output=True,
            text=True,
            check=True,
        )

        changed_files = []
        for line in result.stdout.splitlines():
            if not line:
                continue

            file_path_str = line[3:].strip('"')
            path = Path(file_path_str)

            if path.exists() and path.is_file():
                changed_files.append(path)

        return changed_files

    except subprocess.CalledProcessError as e:
        print(f"Git command failed: {e}", file=sys.stderr)
        return []
    except FileNotFoundError:
        print("Git is not installed or not found in system PATH.", file=sys.stderr)
        return []


def get_git_diff(paths: Optional[List[Path]] = None) -> str:
    """Returns the git diff for the specified paths, or all HEAD changes if None."""
    cmd = ["git", "diff", "HEAD"]
    if paths:
        cmd.extend([str(p) for p in paths])

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout
    except subprocess.CalledProcessError as e:
        print(f"Git diff failed: {e}", file=sys.stderr)
        return ""
    except FileNotFoundError:
        print("Git is not installed or not found in system PATH.", file=sys.stderr)
        return ""


def resolve_file_paths(
    paths: List[Path],
    recursive: bool,
    extensions: Optional[List[str]] = None,
    include_hidden: bool = False,
) -> List[Path]:
    """Resolves a mix of files and directories into a flat list of files."""
    resolved = []

    # Normalize extensions (e.g., "py" becomes ".py")
    if extensions:
        extensions = [ext if ext.startswith(".") else f".{ext}" for ext in extensions]

    for path in paths:
        if path.is_file():
            if not extensions or path.suffix in extensions:
                resolved.append(path)
        elif path.is_dir():
            if recursive:
                for item in path.rglob("*"):
                    # Check if it's a file and not in IGNORE_DIRS
                    if item.is_file() and not any(
                        part in IGNORE_DIRS for part in item.parts
                    ):
                        if not include_hidden and any(
                            part.startswith(".") for part in item.parts
                        ):
                            continue

                        if not extensions or item.suffix in extensions:
                            resolved.append(item)
            else:
                print(
                    f"Warning: Skipping directory '{path}'. Use -r to recurse.",
                    file=sys.stderr,
                )
        else:
            print(f"Warning: Path not found: '{path}'", file=sys.stderr)

    return resolved


def build_directory_tree(
    path: Path,
    depth: int = 0,
    ignore_dirs: Optional[Set[str]] = None,
    include_hidden: bool = False,
) -> List[str]:
    """Recursively builds and returns a list of strings representing a directory tree."""
    if ignore_dirs is None:
        ignore_dirs = IGNORE_DIRS

    tree_lines = []
    indent = "  " * depth

    if depth == 0:
        tree_lines.append(f"{path.name}/")
    else:
        tree_lines.append(f"{indent}{path.name}/")

    try:
        entries = sorted(path.iterdir(), key=lambda e: (e.is_file(), e.name.lower()))
    except PermissionError:
        tree_lines.append(f"{indent}  [Permission Denied]")
        return tree_lines

    for entry in entries:
        if not include_hidden and entry.name.startswith("."):
            continue
        if entry.name in ignore_dirs:
            continue

        if entry.is_dir():
            tree_lines.extend(
                build_directory_tree(entry, depth + 1, ignore_dirs, include_hidden)
            )
        elif entry.is_file():
            tree_lines.append(f"{indent}  {entry.name}")

    return tree_lines


def build_file_contents(file_paths: List[Path]) -> str:
    """Reads file contents and formats them into a single string block."""
    text_blocks = []

    for file in file_paths:
        try:
            content = file.read_text(encoding="utf-8")
            text_blocks.append(
                f"===== BEGIN FILE {file} =====\n{content}\n===== END FILE {file} =====\n"
            )
            print(f"Read {str(len(content)).ljust(7)}c {file}")
        except UnicodeDecodeError:
            print(
                f"Warning: Skipping binary or non-UTF-8 file: {file}", file=sys.stderr
            )
        except Exception as e:
            print(f"Error reading {file}: {e}", file=sys.stderr)

    return "\n".join(text_blocks)