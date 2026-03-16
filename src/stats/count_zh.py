from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

import jieba

try:
    from .entropy import counter_to_probabilities, shannon_entropy, top_items
except ImportError:
    from entropy import counter_to_probabilities, shannon_entropy, top_items


HANZI_RE = re.compile(r"[\u4e00-\u9fff]")


def read_corpus(input_dir: Path) -> str:
    texts: list[str] = []
    for path in sorted(input_dir.glob("*.txt")):
        texts.append(path.read_text(encoding="utf-8", errors="ignore"))
    return "\n".join(texts)


def count_hanzi(text: str) -> Counter[str]:
    return Counter(HANZI_RE.findall(text))


def count_words(text: str) -> Counter[str]:
    tokens = [token.strip() for token in jieba.cut(text, cut_all=False) if token.strip()]
    tokens = [token for token in tokens if re.search(r"[\u4e00-\u9fff]", token)]
    return Counter(tokens)


def write_stats_csv(counter: Counter[str], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    probabilities = counter_to_probabilities(counter)
    with output_path.open("w", encoding="utf-8", newline="") as fp:
        writer = csv.writer(fp)
        writer.writerow(["token", "count", "probability"])
        for token, count in counter.most_common():
            writer.writerow([token, count, f"{probabilities[token]:.12f}"])


def build_summary(hanzi_counter: Counter[str], word_counter: Counter[str], file_count: int) -> dict[str, object]:
    return {
        "file_count": file_count,
        "hanzi_total": sum(hanzi_counter.values()),
        "hanzi_vocab_size": len(hanzi_counter),
        "hanzi_entropy": shannon_entropy(hanzi_counter),
        "word_total": sum(word_counter.values()),
        "word_vocab_size": len(word_counter),
        "word_entropy": shannon_entropy(word_counter),
        "top_hanzi": [{"token": t, "count": c} for t, c in top_items(hanzi_counter, 50)],
        "top_words": [{"token": t, "count": c} for t, c in top_items(word_counter, 50)],
    }


def run(input_dir: Path, output_dir: Path) -> dict[str, object]:
    text = read_corpus(input_dir)
    file_count = len(list(input_dir.glob("*.txt")))
    hanzi_counter = count_hanzi(text)
    word_counter = count_words(text)

    output_dir.mkdir(parents=True, exist_ok=True)
    write_stats_csv(hanzi_counter, output_dir / "zh_hanzi_stats.csv")
    write_stats_csv(word_counter, output_dir / "zh_word_stats.csv")

    summary = build_summary(hanzi_counter, word_counter, file_count)
    (output_dir / "zh_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Count Chinese characters and words, then compute probabilities and entropy.")
    parser.add_argument("--input-dir", type=str, default="data/cleaned/zh", help="Input Chinese corpus directory")
    parser.add_argument("--output-dir", type=str, default="output/tables", help="Output directory for result tables")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run(Path(args.input_dir), Path(args.output_dir))