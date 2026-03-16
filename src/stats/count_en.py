from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

try:
    from .entropy import counter_to_probabilities, shannon_entropy, top_items
except ImportError:
    from entropy import counter_to_probabilities, shannon_entropy, top_items


WORD_RE = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")
LETTER_RE = re.compile(r"[A-Za-z]")


def read_corpus(input_dir: Path) -> str:
    texts: list[str] = []
    for path in sorted(input_dir.glob("*.txt")):
        texts.append(path.read_text(encoding="utf-8", errors="ignore"))
    return "\n".join(texts)


def count_letters(text: str) -> Counter[str]:
    return Counter(ch.lower() for ch in LETTER_RE.findall(text))


def count_words(text: str) -> Counter[str]:
    return Counter(word.lower() for word in WORD_RE.findall(text))


def write_stats_csv(counter: Counter[str], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    probabilities = counter_to_probabilities(counter)
    with output_path.open("w", encoding="utf-8", newline="") as fp:
        writer = csv.writer(fp)
        writer.writerow(["token", "count", "probability"])
        for token, count in counter.most_common():
            writer.writerow([token, count, f"{probabilities[token]:.12f}"])


def build_summary(letter_counter: Counter[str], word_counter: Counter[str], file_count: int) -> dict[str, object]:
    return {
        "file_count": file_count,
        "letter_total": sum(letter_counter.values()),
        "letter_vocab_size": len(letter_counter),
        "letter_entropy": shannon_entropy(letter_counter),
        "word_total": sum(word_counter.values()),
        "word_vocab_size": len(word_counter),
        "word_entropy": shannon_entropy(word_counter),
        "top_letters": [{"token": t, "count": c} for t, c in top_items(letter_counter, 26)],
        "top_words": [{"token": t, "count": c} for t, c in top_items(word_counter, 50)],
    }


def run(input_dir: Path, output_dir: Path) -> dict[str, object]:
    text = read_corpus(input_dir)
    file_count = len(list(input_dir.glob("*.txt")))
    letter_counter = count_letters(text)
    word_counter = count_words(text)

    output_dir.mkdir(parents=True, exist_ok=True)
    write_stats_csv(letter_counter, output_dir / "en_letter_stats.csv")
    write_stats_csv(word_counter, output_dir / "en_word_stats.csv")

    summary = build_summary(letter_counter, word_counter, file_count)
    (output_dir / "en_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Count English letters and words, then compute probabilities and entropy.")
    parser.add_argument("--input-dir", type=str, default="data/cleaned/en", help="Input English corpus directory")
    parser.add_argument("--output-dir", type=str, default="output/tables", help="Output directory for result tables")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run(Path(args.input_dir), Path(args.output_dir))