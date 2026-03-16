from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path


def fingerprint(text: str) -> str:
    normalized = re.sub(r"\s+", "", text).lower()
    return hashlib.md5(normalized.encode("utf-8")).hexdigest()


def deduplicate_directory(input_dir: Path, output_dir: Path) -> dict[str, int]:
    output_dir.mkdir(parents=True, exist_ok=True)
    metadata_path = output_dir / "metadata.jsonl"

    seen: dict[str, str] = {}
    total_files = 0
    kept_files = 0
    removed_duplicates = 0

    with metadata_path.open("w", encoding="utf-8") as meta_fp:
        for path in sorted(input_dir.glob("*.txt")):
            total_files += 1
            text = path.read_text(encoding="utf-8", errors="ignore")
            digest = fingerprint(text)

            if digest in seen:
                removed_duplicates += 1
                meta_fp.write(
                    json.dumps(
                        {
                            "file": path.name,
                            "status": "duplicate",
                            "duplicate_of": seen[digest],
                        },
                        ensure_ascii=False,
                    )
                    + "\n"
                )
                continue

            seen[digest] = path.name
            shutil.copy2(path, output_dir / path.name)
            kept_files += 1
            meta_fp.write(
                json.dumps(
                    {
                        "file": path.name,
                        "status": "kept",
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
            print(f"[deduplicate] kept {kept_files}: {path.name}")

    return {
        "total_files": total_files,
        "kept_files": kept_files,
        "removed_duplicates": removed_duplicates,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Remove duplicated cleaned text files.")
    parser.add_argument("--input-dir", type=str, required=True, help="Input cleaned text directory")
    parser.add_argument("--output-dir", type=str, required=True, help="Output directory after deduplication")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    summary = deduplicate_directory(Path(args.input_dir), Path(args.output_dir))
    print(json.dumps(summary, ensure_ascii=False, indent=2))