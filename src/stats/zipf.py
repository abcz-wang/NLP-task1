from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


def read_word_stats(csv_path: Path) -> list[tuple[str, int, float]]:
    rows: list[tuple[str, int, float]] = []
    with csv_path.open("r", encoding="utf-8", newline="") as fp:
        reader = csv.DictReader(fp)
        for row in reader:
            token = row["token"]
            count = int(row["count"])
            probability = float(row["probability"])
            if count > 0:
                rows.append((token, count, probability))
    return rows


def fit_zipf(counts: list[int]) -> dict[str, float]:
    ranks = np.arange(1, len(counts) + 1, dtype=float)
    freqs = np.array(counts, dtype=float)

    log_ranks = np.log10(ranks)
    log_freqs = np.log10(freqs)

    slope, intercept = np.polyfit(log_ranks, log_freqs, 1)
    predicted = intercept + slope * log_ranks
    ss_res = float(np.sum((log_freqs - predicted) ** 2))
    ss_tot = float(np.sum((log_freqs - np.mean(log_freqs)) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 1.0

    return {
        "slope": float(slope),
        "intercept": float(intercept),
        "r2": float(r2),
    }


def write_rank_table(rows: list[tuple[str, int, float]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    first_count = rows[0][1] if rows else 1
    with output_path.open("w", encoding="utf-8", newline="") as fp:
        writer = csv.writer(fp)
        writer.writerow(["rank", "token", "count", "probability", "rank_times_count", "zipf_reference_c_over_r"])
        for rank, (token, count, probability) in enumerate(rows, start=1):
            writer.writerow([rank, token, count, f"{probability:.12f}", rank * count, f"{first_count / rank:.6f}"])


def plot_zipf(rows: list[tuple[str, int, float]], fit: dict[str, float], output_path: Path, plot_top_n: int) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plot_rows = rows[:plot_top_n]
    ranks = np.arange(1, len(plot_rows) + 1, dtype=float)
    freqs = np.array([count for _, count, _ in plot_rows], dtype=float)

    fitted = (10 ** fit["intercept"]) * (ranks ** fit["slope"])

    plt.figure(figsize=(8, 6))
    plt.loglog(ranks, freqs, marker="o", linestyle="", markersize=3, alpha=0.7, label="Observed")
    plt.loglog(ranks, fitted, linestyle="-", linewidth=2, label=f"Fit slope={fit['slope']:.3f}")
    plt.xlabel("Rank (log scale)")
    plt.ylabel("Frequency (log scale)")
    plt.title("Zipf's Law Verification on English Corpus")
    plt.legend()
    plt.grid(True, which="both", linestyle="--", alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_path, dpi=200)
    plt.close()


def run(input_csv: Path, table_output_dir: Path, figure_output_dir: Path, plot_top_n: int, fit_top_n: int) -> dict[str, object]:
    rows = read_word_stats(input_csv)
    counts = [count for _, count, _ in rows]
    full_fit = fit_zipf(counts)
    head_n = min(fit_top_n, len(counts))
    head_fit = fit_zipf(counts[:head_n])

    rank_table_path = table_output_dir / "en_zipf_rank_frequency.csv"
    figure_path = figure_output_dir / "en_zipf_plot.png"
    summary_path = table_output_dir / "en_zipf_summary.json"

    write_rank_table(rows, rank_table_path)
    plot_zipf(rows, head_fit, figure_path, plot_top_n=plot_top_n)

    summary = {
        "token_count": len(rows),
        "top_word": rows[0][0] if rows else None,
        "top_count": rows[0][1] if rows else 0,
        "full_fit_slope": full_fit["slope"],
        "full_fit_intercept": full_fit["intercept"],
        "full_fit_r2": full_fit["r2"],
        "head_fit_top_n": head_n,
        "head_fit_slope": head_fit["slope"],
        "head_fit_intercept": head_fit["intercept"],
        "head_fit_r2": head_fit["r2"],
        "zipf_like": abs(head_fit["slope"] + 1.0) < 0.2 and head_fit["r2"] > 0.95,
        "plot_top_n": min(plot_top_n, len(rows)),
    }
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Verify Zipf's law on the English word frequency table.")
    parser.add_argument("--input-csv", type=str, default="output/tables/en_word_stats.csv", help="English word statistics CSV")
    parser.add_argument("--table-output-dir", type=str, default="output/tables", help="Directory for Zipf result tables")
    parser.add_argument("--figure-output-dir", type=str, default="output/figures", help="Directory for Zipf figures")
    parser.add_argument("--plot-top-n", type=int, default=3000, help="Number of ranked words to include in the plot")
    parser.add_argument("--fit-top-n", type=int, default=3000, help="Number of top-ranked words used for Zipf linear fitting")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run(
        input_csv=Path(args.input_csv),
        table_output_dir=Path(args.table_output_dir),
        figure_output_dir=Path(args.figure_output_dir),
        plot_top_n=args.plot_top_n,
        fit_top_n=args.fit_top_n,
    )