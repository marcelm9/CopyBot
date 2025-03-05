import argparse
import os

import pyperclip

parser = argparse.ArgumentParser()
parser.add_argument("files", nargs="+")
args = parser.parse_args()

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
