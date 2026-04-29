import argparse
import os
import subprocess

import pyperclip

parser = argparse.ArgumentParser()
parser.add_argument("files", nargs="*")
parser.add_argument("--git-changes", action="store_true")
args = parser.parse_args()


def end():
    print("Done")
    exit()


if args.git_changes:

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

    args.files.extend(get_git_changes())

if len(args.files) == 1 and os.path.isdir(args.files[0]):
    text = ""

    def print_directory_tree(path, depth=0):
        global text
        if path.endswith("/"):
            path = path[:-1]

        scan = os.scandir(path)
        directory_name = os.path.basename(path)
        print(" " * depth * 2 + directory_name + "/")
        text += " " * depth * 2 + directory_name + "/\n"
        for entry in scan:
            if (
                entry.is_dir()
                and not entry.name.startswith(".")
                and not entry.name == "node_modules"
                and not entry.name == "__pycache__"
            ):
                print_directory_tree(entry.path, depth + 1)
            else:
                if entry.name != "__pycache__":
                    print(" " * (depth + 1) * 2 + entry.name)
                    text += " " * (depth + 1) * 2 + entry.name + "\n"

    print_directory_tree(args.files[0])

    pyperclip.copy(text)
    end()

text = ""

for file in args.files:
    if not os.path.exists(file):
        print("File does not exist: " + file)
        continue
    if not os.path.isfile(file):
        print("Not a file: " + file)
        continue
    text += "===== BEGIN FILE " + file + " =====\n"
    with open(file, "r") as f:
        text += f.read()
    text += "===== END FILE " + file + " =====\n\n"
    print("Copied " + file)

pyperclip.copy(text)
end()
