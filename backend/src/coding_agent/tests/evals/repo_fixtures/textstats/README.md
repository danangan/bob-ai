# textstats

Command-line tool that reports statistics about text files.

```sh
python3 -m textstats notes.txt          # lines, words, characters
python3 -m textstats --top 5 notes.txt  # also the 5 most common words
cat notes.txt | python3 -m textstats -  # read from stdin
```

Output:

```
lines: 12
words: 140
chars: 802
```

With `--top N`, the N most common words follow, one per line as `word: count`,
most common first. Words are compared case-insensitively and surrounding
punctuation is stripped.

## Layout

- `textstats/stats.py`: pure functions that compute the statistics
- `textstats/cli.py`: argument parsing and output formatting
- `textstats/__main__.py`: entry point for `python3 -m textstats`

## Development

Requires Python 3.8+, no third-party dependencies.

```sh
python3 -m unittest
```
