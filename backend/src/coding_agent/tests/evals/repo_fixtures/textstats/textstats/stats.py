import string
from collections import Counter
from typing import List, Tuple


def count_lines(text: str) -> int:
    if not text:
        return 0
    return text.count("\n") + (0 if text.endswith("\n") else 1)


def count_words(text: str) -> int:
    return len(text.split())


def count_chars(text: str) -> int:
    return len(text)


def _normalize(word: str) -> str:
    return word.strip(string.punctuation).lower()


def top_words(text: str, n: int) -> List[Tuple[str, int]]:
    words = [_normalize(w) for w in text.split()]
    counts = Counter(w for w in words if w)
    return counts.most_common(n)
