import re
import statistics
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

import questionary
from rich.console import Console
from rich.markup import escape

from .constants import IGNORE_DIRS, IGNORE_FILES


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

            if path.exists() and path.is_file() and path.name not in IGNORE_FILES:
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
            if (
                not extensions or path.suffix in extensions
            ) and path.name not in IGNORE_FILES:
                resolved.append(path)
        elif path.is_dir():
            if recursive:
                for item in path.rglob("*"):
                    # Check if it's a file and not in IGNORE_DIRS or IGNORE_FILES
                    if (
                        item.is_file()
                        and item.name not in IGNORE_FILES
                        and not any(part in IGNORE_DIRS for part in item.parts)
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


# Create console instances for standard output and errors
console = Console()
err_console = Console(stderr=True)


def build_file_contents(file_paths: List[Path], top_n: int = 5) -> str:
    """Reads file contents and formats them into a single string block."""
    text_blocks = []
    file_contents = []
    total_chars = 0

    # Step 1: Read all valid files and calculate the total character count
    for file in file_paths:
        try:
            content = file.read_text(encoding="utf-8")
            file_contents.append((file, content))
            total_chars += len(content)
        except UnicodeDecodeError:
            err_console.print(
                f"[bold yellow]Warning:[/bold yellow] Skipping binary or non-UTF-8 file: [cyan]{escape(str(file))}[/cyan]"
            )
        except Exception as e:
            err_console.print(
                f"[bold red]Error reading {escape(str(file))}:[/bold red] {e}"
            )

    if not file_contents:
        return ""

    # Step 2: Calculate Mean and Standard Deviation for Files
    char_counts = [len(content) for _, content in file_contents]
    if len(char_counts) > 1:
        mean = statistics.mean(char_counts)
        stdev = statistics.stdev(char_counts)
    else:
        mean = char_counts[0] if char_counts else 0
        stdev = 0

    # Step 3: Build the output blocks and print ALL file stats
    for file, content in file_contents:
        text_blocks.append(
            f"===== BEGIN FILE {file} =====\n{content}\n===== END FILE {file} =====\n"
        )

        char_count = len(content)
        percentage = (char_count / total_chars * 100) if total_chars > 0 else 0

        if stdev > 0 and char_count >= mean + 2 * stdev:
            color = "bold red"
        elif stdev > 0 and char_count >= mean + 1 * stdev:
            color = "yellow"
        elif char_count >= mean:
            color = "white"
        else:
            color = "green"

        safe_path = escape(str(file))
        console.print(
            f"[dim]Read[/dim] "
            f"[{color}]{char_count:7}[/{color}] "
            f"([{color}]{percentage:5.1f}%[/{color}]) "
            f"[white]{safe_path}[/white]"
        )

    # Step 4: Print Summary (Biggest Files & Biggest Directories)
    console.print("\n[bold white]--- Summary ---[/bold white]")

    # --- Top Files ---
    console.print(f"[bold cyan]Biggest Files (Top {top_n}):[/bold cyan]")
    sorted_files = sorted(file_contents, key=lambda x: len(x[1]), reverse=True)

    for file, content in sorted_files[:top_n]:
        char_count = len(content)
        percentage = (char_count / total_chars * 100) if total_chars > 0 else 0

        if stdev > 0 and char_count >= mean + 2 * stdev:
            color = "bold red"
        elif stdev > 0 and char_count >= mean + 1 * stdev:
            color = "yellow"
        elif char_count >= mean:
            color = "white"
        else:
            color = "green"

        safe_path = escape(str(file))
        console.print(
            f"  [{color}]{char_count:7}[/{color}] "
            f"([{color}]{percentage:5.1f}%[/{color}]) "
            f"[white]{safe_path}[/white]"
        )

    # --- Top Directories ---
    console.print(f"\n[bold cyan]Biggest Directories (Top {top_n}):[/bold cyan]")
    dir_counts = {}
    for file, content in file_contents:
        parent = file.parent
        dir_counts[parent] = dir_counts.get(parent, 0) + len(content)

    d_sizes = list(dir_counts.values())
    if len(d_sizes) > 1:
        d_mean = statistics.mean(d_sizes)
        d_stdev = statistics.stdev(d_sizes)
    else:
        d_mean = d_sizes[0] if d_sizes else 0
        d_stdev = 0

    sorted_dirs = sorted(dir_counts.items(), key=lambda x: x[1], reverse=True)

    for directory, char_count in sorted_dirs[:top_n]:
        percentage = (char_count / total_chars * 100) if total_chars > 0 else 0

        if d_stdev > 0 and char_count >= d_mean + 2 * d_stdev:
            color = "bold red"
        elif d_stdev > 0 and char_count >= d_mean + 1 * d_stdev:
            color = "yellow"
        elif char_count >= d_mean:
            color = "white"
        else:
            color = "green"

        safe_dir = escape(str(directory))
        console.print(
            f"  [{color}]{char_count:7}[/{color}] "
            f"([{color}]{percentage:5.1f}%[/{color}]) "
            f"[white]{safe_dir}/[/white]"
        )

    return "\n".join(text_blocks)


FILE_BLOCK_PATTERN = re.compile(
    r"^===== BEGIN (?P<prefix>(?:FILE )?)(?P<path>.+?) =====[ \t]*\r?\n(?P<content>.*?)\r?\n===== END (?P=prefix)(?P=path) =====[ \t]*$",
    re.MULTILINE | re.DOTALL,
)


def parse_file_blocks(text: str) -> Dict[Path, str]:
    """Parses '===== BEGIN [FILE] <path> =====' blocks from text into a path-to-content mapping."""
    parsed_files: Dict[Path, str] = {}
    for match in FILE_BLOCK_PATTERN.finditer(text):
        file_path = Path(match.group("path").strip())
        parsed_files[file_path] = match.group("content")
    return parsed_files


def apply_file_blocks(file_blocks: Dict[Path, str]) -> Tuple[int, int]:
    """Writes parsed file contents to disk, skipping unchanged files and reporting status per file.

    Returns a tuple of (applied_count, unchanged_count).
    """
    applied_count = 0
    unchanged_count = 0

    for file_path, content in file_blocks.items():
        try:
            safe_path = escape(str(file_path))
            existed = file_path.exists()

            if existed:
                try:
                    existing_content = file_path.read_text(encoding="utf-8")
                    if existing_content == content:
                        console.print(
                            f"[dim]Unchanged[/dim] [white]{safe_path}[/white] "
                            f"[dim](no changes)[/dim]"
                        )
                        unchanged_count += 1
                        continue
                except UnicodeDecodeError:
                    pass

            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(content, encoding="utf-8")

            action = "Updated" if existed else "Created"
            color = "green" if existed else "cyan"

            console.print(
                f"[{color}]{action}[/{color}] [white]{safe_path}[/white] "
                f"[dim]({len(content)} chars)[/dim]"
            )
            applied_count += 1
        except Exception as e:
            err_console.print(
                f"[bold red]Error writing {escape(str(file_path))}:[/bold red] {e}"
            )

    return applied_count, unchanged_count
