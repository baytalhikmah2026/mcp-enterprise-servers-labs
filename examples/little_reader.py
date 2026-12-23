"""A very small program for the sealed room: it reads a text and says how long it is, and nothing else."""
import sys

text = sys.stdin.read()
print(f"{len(text.split())} words")
