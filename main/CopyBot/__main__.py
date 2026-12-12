import argparse
import sys
from pathlib import Path

import CopyBot.util as util
import pyperclip


def handle_tree(args: argparse.Namespace) -> str:
    """Handles the 'tree' command."""
    if not args.paths:
        return "No paths specified for tree generation."

    tree_output = []
    for path in args.paths:
        if path.is_dir():
            print(f"Scanning directory tree for: {path}")
            lines = util.build_directory_tree(path, include_hidden=args.include_hidden)
            tree_output.extend(lines)
            tree_output.append("")  # Empty line between multiple trees
        else:
            print(f"Warning: {path} is not a directory, skipping.", file=sys.stderr)

    result = "\n".join(tree_output).strip()
    print(result)
    return result


def handle_files(args: argparse.Namespace) -> str:
    """Handles the 'files' command."""
    if not args.paths:
        return "No paths specified for file reading."

    resolved_paths = util.resolve_file_paths(
        args.paths, args.recursive, args.ext, include_hidden=args.include_hidden
    )

    if args.interactive:
        resolved_paths = util.interactive_filter(resolved_paths)

    if not resolved_paths:
        return ""

    return util.build_file_contents(resolved_paths, top_n=args.top)


def handle_changes(args: argparse.Namespace) -> str:
    """Handles the 'changes' command."""
    changed_files = util.get_git_changes()

    if args.interactive:
        changed_files = util.interactive_filter(changed_files)

    if not changed_files:
        print("No uncommitted git changes found or selected.")
        return ""

    return util.build_file_contents(changed_files, top_n=args.top)


def handle_diff(args: argparse.Namespace) -> str:
    """Handles the 'diff' command."""
    changed_files = util.get_git_changes()

    if not changed_files:
        print("No uncommitted git changes found.")
        return ""

    if args.interactive:
        changed_files = util.interactive_filter(changed_files)
        if not changed_files:
            return ""

    return util.get_git_diff(changed_files)


def handle_apply(args: argparse.Namespace) -> None:
    """Handles the 'apply' command by reading file blocks from the clipboard and writing them."""
    clipboard_text = pyperclip.paste()
    if not clipboard_text:
        print("Clipboard is empty.", file=sys.stderr)
        sys.exit(1)

    file_blocks = util.parse_file_blocks(clipboard_text)
    if not file_blocks:
        print(
            "No valid '===== BEGIN [FILE] <path> =====' blocks found in clipboard.",
            file=sys.stderr,
        )
        sys.exit(1)

    if args.interactive:
        selected_paths = set(util.interactive_filter(list(file_blocks.keys())))
        file_blocks = {
            path: content
            for path, content in file_blocks.items()
            if path in selected_paths
        }
        if not file_blocks:
            print("No files selected to apply.", file=sys.stderr)
            sys.exit(1)

    applied_count, unchanged_count = util.apply_file_blocks(file_blocks)
    print(
        f"\nSuccessfully applied changes to {applied_count} file(s) "
        f"({unchanged_count} unchanged)."
    )


def setup_parser() -> argparse.ArgumentParser:
    """Configures and returns the argument parser with subcommands."""
    parser = argparse.ArgumentParser(
        description="Copy file contents or directory trees to the clipboard."
    )

    # Shared parser to allow flags to be placed anywhere in the command
    shared_parser = argparse.ArgumentParser(add_help=False)
    shared_parser.add_argument(
        "-i",
        "--interactive",
        action="store_true",
        help="Interactively select files before copying or applying.",
    )
    shared_parser.add_argument(
        "-a",
        "--all",
        dest="include_hidden",
        action="store_true",
        help="Include hidden files and directories (those starting with a dot).",
    )
    shared_parser.add_argument(
        "-t",
        "--top",
        type=int,
        default=5,
        help="Number of top files and directories to show in the summary (default: 5).",
    )

    subparsers = parser.add_subparsers(dest="command", required=True, title="Commands")

    # Command: tree (t)
    tree_parser = subparsers.add_parser(
        "tree",
        aliases=["t"],
        parents=[shared_parser],
        help="Copy directory tree structure.",
    )
    tree_parser.add_argument("paths", type=Path, nargs="+", help="Directories to map.")
    tree_parser.set_defaults(handler=handle_tree)

    # Command: files (f)
    files_parser = subparsers.add_parser(
        "files", aliases=["f"], parents=[shared_parser], help="Copy file contents."
    )
    files_parser.add_argument(
        "paths", type=Path, nargs="+", help="Files or directories to copy."
    )
    files_parser.add_argument(
        "-r",
        "--recursive",
        action="store_true",
        help="Recursively include files in directories.",
    )
    files_parser.add_argument(
        "-e", "--ext", nargs="+", help="Filter by file extensions (e.g., .py .json)"
    )
    files_parser.set_defaults(handler=handle_files)

    # Command: changes (c)
    changes_parser = subparsers.add_parser(
        "changes",
        aliases=["c"],
        parents=[shared_parser],
        help="Copy contents of all files with git changes.",
    )
    changes_parser.set_defaults(handler=handle_changes)

    # Command: diff (d)
    diff_parser = subparsers.add_parser(
        "diff", aliases=["d"], parents=[shared_parser], help="Copy git diff output."
    )
    diff_parser.set_defaults(handler=handle_diff)

    # Command: apply (a)
    apply_parser = subparsers.add_parser(
        "apply",
        aliases=["a"],
        parents=[shared_parser],
        help="Apply file changes from clipboard blocks.",
    )
    apply_parser.set_defaults(handler=handle_apply)

    return parser


def main() -> None:
    parser = setup_parser()
    args = parser.parse_args()

    # Execute the handler associated with the chosen subcommand
    result_text = args.handler(args)

    # Commands like 'apply' perform side effects and return None
    if args.command in ("apply", "a"):
        return

    if result_text:
        pyperclip.copy(result_text)
        print(f"\nSuccessfully copied {len(result_text)} characters to clipboard.")
    else:
        print("Nothing to copy.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
