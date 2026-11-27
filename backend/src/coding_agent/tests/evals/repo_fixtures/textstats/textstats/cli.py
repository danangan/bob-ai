import argparse
import sys
from typing import List, Optional

from .stats import count_chars, count_lines, count_words, top_words


def _read(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    with open(path, encoding="utf-8") as f:
        return f.read()


def format_report(text: str, top: int = 0) -> str:
    lines = [
        f"lines: {count_lines(text)}",
        f"words: {count_words(text)}",
        f"chars: {count_chars(text)}",
    ]
    if top:
        lines.extend(f"{word}: {count}" for word, count in top_words(text, top))
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="textstats")
    parser.add_argument("path", help="file to analyze, or - for stdin")
    parser.add_argument(
        "--top", type=int, default=0, help="show the N most common words"
    )
    args = parser.parse_args(argv)

    try:
        text = _read(args.path)
    except FileNotFoundError:
        print(f"textstats: {args.path}: no such file", file=sys.stderr)
        return 1

    print(format_report(text, args.top))
    return 0
