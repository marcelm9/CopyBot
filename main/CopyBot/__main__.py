import argparse
import sys
from pathlib import Path
from typing import List

import pyperclip
import util

# Constants for directories to ignore during tree traversal


def parse_arguments() -> argparse.Namespace:
    """Parses and returns command line arguments."""
    parser = argparse.ArgumentParser(
        description="Copy file contents or directory trees to the clipboard."
    )
    parser.add_argument("files", nargs="*", help="Files or directories to process.")
    parser.add_argument(
        "--git-changes", action="store_true", help="Include files with git changes."
    )
    return parser.parse_args()


def main() -> None:
    args = parse_arguments()

    # Convert input strings to modern Path objects
    file_paths = [Path(f) for f in args.files]

    if args.git_changes:
        # Assuming util.get_git_changes() returns a list of strings
        git_files = [Path(f) for f in util.get_git_changes()]
        file_paths.extend(git_files)

    if not file_paths:
        print("No files or directories specified.")
        sys.exit(1)

    result_text = ""

    # Mode 1: Single Directory Tree Mode
    if len(file_paths) == 1 and file_paths[0].is_dir():
        print(f"Scanning directory tree for: {file_paths[0]}")
        tree_lines = util.build_directory_tree(file_paths[0])
        result_text = "\n".join(tree_lines)
        print(result_text)  # Show the user what was copied

    # Mode 2: File Concatenation Mode
    else:
        result_text = util.build_file_contents(file_paths)

    # Final Execution
    if result_text:
        pyperclip.copy(result_text)
        print("\nSuccessfully copied to clipboard.")
    else:
        print("\nNothing to copy.")


# Standard Python entry point
if __name__ == "__main__":
    main()
