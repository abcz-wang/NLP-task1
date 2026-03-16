from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


NOISE_PATTERNS = [
    r"关于人民网",
    r"报社招聘",
    r"招聘英才",
    r"广告服务",
    r"合作加盟",
    r"版权服务",
    r"数据服务",
    r"网站声明",
    r"网站律师",
    r"信息保护",
    r"联系我们",
    r"举报电话",
    r"举报邮箱",
    r"服务邮箱",
    r"互联网新闻信息服务许可证",
    r"增值电信业务经营许可证",
    r"广播电视节目制作经营许可证",
    r"信息网络传播视听节目许可证",
    r"网络文化经营许可证",
    r"网络出版服务许可证",
    r"京ICP备",
    r"京ICP证",
    r"京公网安备",
    r"版权所有",
    r"Copyright",
    r"PDF下载",
    r"上一期",
    r"下一期",
    r"人民日报手机报",
    r"移动用户",
    r"联通用户",
    r"ios版",
    r"android版",
    r"微信小程序",
    r"人民日报图文数据库",
    r"人民网_网上的人民日报",
    r"人民日报-人民网",
    r"分享让更多人看到",
    r"新华社记者.*摄",
    r"人民网服务邮箱",
    r"人民日报违法和不良信息举报电话",
    r"人 民 网 股 份 有 限 公 司",
    r"人民日报\d{4}年\d{2}月\d{2}日",
]
NOISE_RE = re.compile("|".join(NOISE_PATTERNS), re.IGNORECASE)
MULTISPACE_RE = re.compile(r"[ \t\u3000\xa0]+")
MULTINEWLINE_RE = re.compile(r"\n{3,}")
CONTROL_RE = re.compile(r"[\u200b\u200c\u200d\ufeff]")


def looks_like_navigation(line: str) -> bool:
    if NOISE_RE.search(line):
        return True
    if len(line) <= 2:
        return True
    if line.count("|") >= 2:
        return True
    if len(re.findall(r"[A-Za-z0-9@:/._-]+", line)) > 8 and len(line) < 120:
        return True
    if line.startswith("第") and "版" in line and len(line) < 20:
        return True
    return False


def should_skip_source(source_name: str, text: str) -> bool:
    lower_name = source_name.lower()
    if "layout" in lower_name:
        return True
    if "index" in lower_name and "_n1_" not in lower_name:
        return True
    if "rmrb_pc_layout" in lower_name:
        return True
    if "人民日报图文数据库" in text and "上一期" in text and "下一期" in text:
        return True
    return False


def clean_chinese_text(text: str, source_name: str = "") -> str:
    if source_name and should_skip_source(source_name, text):
        return ""

    text = CONTROL_RE.sub("", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = MULTISPACE_RE.sub(" ", text)

    lines: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if looks_like_navigation(line):
            continue
        line = re.sub(r"\s+", "", line)
        line = re.sub(r"([，。！？；：、“”‘’（）《》])\1+", r"\1", line)
        if len(line) < 8:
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
    skipped_files = 0

    with metadata_path.open("w", encoding="utf-8") as meta_fp:
        for path in sorted(input_dir.glob("*.txt")):
            total_files += 1
            cleaned = clean_chinese_text(
                path.read_text(encoding="utf-8", errors="ignore"),
                source_name=path.name,
            )
            if len(cleaned) < min_chars:
                skipped_files += 1
                continue

            output_path = output_dir / path.name
            output_path.write_text(cleaned + "\n", encoding="utf-8")
            char_count = len(re.findall(r"[\u4e00-\u9fff]", cleaned))
            meta_fp.write(
                json.dumps(
                    {
                        "source_file": path.name,
                        "cleaned_file": output_path.name,
                        "chars": len(cleaned),
                        "hanzi": char_count,
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
            kept_files += 1
            print(f"[clean_zh] kept {kept_files}: {path.name}")

    return {"total_files": total_files, "kept_files": kept_files, "skipped_files": skipped_files}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Clean raw Chinese corpus files.")
    parser.add_argument("--input-dir", type=str, default="data/raw/zh", help="Raw Chinese text directory")
    parser.add_argument("--output-dir", type=str, default="data/cleaned/zh", help="Cleaned Chinese text directory")
    parser.add_argument("--min-chars", type=int, default=80, help="Minimum characters required after cleaning")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    summary = process_directory(Path(args.input_dir), Path(args.output_dir), args.min_chars)
    print(json.dumps(summary, ensure_ascii=False, indent=2))