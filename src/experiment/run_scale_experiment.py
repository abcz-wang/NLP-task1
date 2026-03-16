from __future__ import annotations

import argparse
import csv
import json
import shutil
from pathlib import Path

try:
    from ..stats.count_en import run as run_en_stats
    from ..stats.count_zh import run as run_zh_stats
    from ..stats.zipf import run as run_zipf
except ImportError:
    import sys

    current_dir = Path(__file__).resolve().parent
    src_dir = current_dir.parent
    sys.path.append(str(src_dir / "stats"))
    from count_en import run as run_en_stats
    from count_zh import run as run_zh_stats
    from zipf import run as run_zipf


DEFAULT_SCALES = [0.3, 0.6, 1.0]


def read_scale_ratios(scale_text: str | None) -> list[float]:
    if not scale_text:
        return DEFAULT_SCALES
    values = [float(item.strip()) for item in scale_text.split(",") if item.strip()]
    values = [value for value in values if 0 < value <= 1.0]
    return values or DEFAULT_SCALES


def copy_subset(source_dir: Path, target_dir: Path, ratio: float) -> int:
    files = sorted(source_dir.glob("*.txt"))
    total = len(files)
    take_n = max(1, round(total * ratio)) if total else 0
    chosen = files[:take_n]

    target_dir.mkdir(parents=True, exist_ok=True)
    for path in chosen:
        shutil.copy2(path, target_dir / path.name)
    return len(chosen)


def write_sample_manifest(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=list(rows[0].keys()) if rows else ["scale", "language", "ratio", "file_count"])
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def run_experiment(cleaned_en_dir: Path, cleaned_zh_dir: Path, samples_root: Path, output_root: Path, scale_ratios: list[float]) -> list[dict[str, object]]:
    experiment_rows: list[dict[str, object]] = []

    for index, ratio in enumerate(scale_ratios, start=1):
        scale_name = f"scale_{index}"
        sample_en_dir = samples_root / scale_name / "en"
        sample_zh_dir = samples_root / scale_name / "zh"
        scale_output_tables = output_root / scale_name / "tables"
        scale_output_figures = output_root / scale_name / "figures"

        en_count = copy_subset(cleaned_en_dir, sample_en_dir, ratio)
        zh_count = copy_subset(cleaned_zh_dir, sample_zh_dir, ratio)

        en_summary = run_en_stats(sample_en_dir, scale_output_tables)
        zh_summary = run_zh_stats(sample_zh_dir, scale_output_tables)
        zipf_summary = run_zipf(
            input_csv=scale_output_tables / "en_word_stats.csv",
            table_output_dir=scale_output_tables,
            figure_output_dir=scale_output_figures,
            plot_top_n=min(3000, max(50, en_summary["word_vocab_size"])),
            fit_top_n=min(3000, max(50, en_summary["word_vocab_size"])),
        )

        summary = {
            "scale": scale_name,
            "ratio": ratio,
            "en_file_count": en_count,
            "zh_file_count": zh_count,
            "en_letter_entropy": en_summary["letter_entropy"],
            "en_word_entropy": en_summary["word_entropy"],
            "zh_hanzi_entropy": zh_summary["hanzi_entropy"],
            "zh_word_entropy": zh_summary["word_entropy"],
            "zipf_head_fit_slope": zipf_summary["head_fit_slope"],
            "zipf_head_fit_r2": zipf_summary["head_fit_r2"],
            "zipf_like": zipf_summary["zipf_like"],
        }

        (output_root / scale_name / "summary.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        experiment_rows.append(summary)

    write_sample_manifest(output_root / "scale_manifest.csv", experiment_rows)
    (output_root / "scale_manifest.json").write_text(json.dumps(experiment_rows, ensure_ascii=False, indent=2), encoding="utf-8")
    return experiment_rows


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run entropy and Zipf experiments on increasing corpus scales.")
    parser.add_argument("--cleaned-en-dir", type=str, default="data/cleaned/en", help="Cleaned English corpus directory")
    parser.add_argument("--cleaned-zh-dir", type=str, default="data/cleaned/zh", help="Cleaned Chinese corpus directory")
    parser.add_argument("--samples-root", type=str, default="data/samples", help="Root directory for newly created scale sample folders")
    parser.add_argument("--output-root", type=str, default="output/scale_experiment", help="Root directory for scale experiment outputs")
    parser.add_argument("--scales", type=str, default="0.3,0.6,1.0", help="Comma-separated scale ratios, e.g. 0.3,0.6,1.0")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    rows = run_experiment(
        cleaned_en_dir=Path(args.cleaned_en_dir),
        cleaned_zh_dir=Path(args.cleaned_zh_dir),
        samples_root=Path(args.samples_root),
        output_root=Path(args.output_root),
        scale_ratios=read_scale_ratios(args.scales),
    )
    print(json.dumps(rows, ensure_ascii=False, indent=2))