# CopyBot

Tool for copying contents of files or directory trees for AI requests

## Installation

```sh
git clone git@github.com:marcelm9/CopyBot
cd CopyBot
pip install .
```

## Instructions

```sh
# python -m CopyBot tree -h

usage: CopyBot tree [-h] [-i] paths [paths ...]

positional arguments:
  paths              Directories to map.

options:
  -h, --help         show this help message and exit
  -i, --interactive  Interactively select files before copying.
```

```sh
# python -m CopyBot files -h

usage: CopyBot files [-h] [-i] [-r] [-e EXT [EXT ...]] paths [paths ...]

positional arguments:
  paths                 Files or directories to copy.

options:
  -h, --help            show this help message and exit
  -i, --interactive     Interactively select files before copying.
  -r, --recursive       Recursively include files in directories.
  -e, --ext EXT [EXT ...]
                        Filter by file extensions (e.g., .py .json)
```

```sh
# python -m CopyBot changes -h

usage: CopyBot changes [-h] [-i]

options:
  -h, --help         show this help message and exit
  -i, --interactive  Interactively select files before copying.
```

```sh
# python -m CopyBot diff -h

usage: CopyBot diff [-h] [-i]

options:
  -h, --help         show this help message and exit
  -i, --interactive  Interactively select files before copying.
```

## Hints

- All commands can be used in their short form, which is just their first letter (eg. `t` for `tree`).
- Adding an alias to your `.zshrc`, `.bashrc`, etc., is recommended, for example
```sh
alias cb="python -m CopyBot"
```
