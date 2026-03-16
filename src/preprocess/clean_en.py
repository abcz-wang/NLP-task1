from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


BRACKET_CITATION_RE = re.compile(r"\[\s*\d+(?:\s*,\s*\d+)*\s*\]")
MULTISPACE_RE = re.compile(r"[ \t]+")
MULTINEWLINE_RE = re.compile(r"\n{3,}")


def clean_english_text(text: str) -> str:
    text = text.replace("\ufeff", "").replace("\xa0", " ")
    text = BRACKET_CITATION_RE.sub("", text)
    text = text.replace("( ", "(").replace(" )", ")")
    text = text.replace("[ ", "[").replace(" ]", "]")
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    text = re.sub(r"([({\[])(\s+)", r"\1", text)
    text = re.sub(r"(\s+)([)}\]])", r"\2", text)

    lines: list[str] = []
    for raw_line in text.splitlines():
        line = MULTISPACE_RE.sub(" ", raw_line.strip())
        if not line:
            continue
        if line.lower().endswith("- wikipedia"):
            continue
        if line in {"Contents", "See also", "References", "External links"}:
            continue
        if len(line) < 2:
            continue
        lines.append(line)

    text = "\n".join(lines)
    text = MULTINEWLINE_RE.sub("\n\n", text).strip()
    return text


def process_directory(input_dir: Path, output_dir: Path, min_chars: int) -> dict[str, int]:
    output_dir.mkdir(parents=True, exist_ok=True)
    metadata_path = output_dir / "metadata.jsonl"

    total_files = 0
    kept_files = 0

    with metadata_path.open("w", encoding="utf-8") as meta_fp:
        for path in sorted(input_dir.glob("*.txt")):
            total_files += 1
            cleaned = clean_english_text(path.read_text(encoding="utf-8", errors="ignore"))
            if len(cleaned) < min_chars:
                continue

            output_path = output_dir / path.name
            output_path.write_text(cleaned + "\n", encoding="utf-8")
            word_count = len(re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", cleaned))
            meta_fp.write(
                json.dumps(
                    {
                        "source_file": path.name,
                        "cleaned_file": output_path.name,
                        "chars": len(cleaned),
                        "words": word_count,
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
            kept_files += 1
            print(f"[clean_en] kept {kept_files}: {path.name}")

    return {"total_files": total_files, "kept_files": kept_files}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Clean raw English corpus files.")
    parser.add_argument("--input-dir", type=str, default="data/raw/en", help="Raw English text directory")
    parser.add_argument("--output-dir", type=str, default="data/cleaned/en", help="Cleaned English text directory")
    parser.add_argument("--min-chars", type=int, default=300, help="Minimum characters required after cleaning")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    summary = process_directory(Path(args.input_dir), Path(args.output_dir), args.min_chars)
    print(json.dumps(summary, ensure_ascii=False, indent=2))