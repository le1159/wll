#!/usr/bin/env python3
"""按照 Orthogroup 列筛选 1:1 ortholog。"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path


MULTI_SEP_CHARS = [",", ";", " ", "\t"]


def detect_delimiter(path: Path) -> str:
    sample = path.read_text(encoding="utf-8", errors="ignore")[:5000]
    if "\t" in sample:
        return "\t"
    return ","


def split_genes(cell: str) -> list[str]:
    cell = (cell or "").strip()
    if not cell:
        return []

    parts = [cell]
    for sep in MULTI_SEP_CHARS:
        next_parts: list[str] = []
        for p in parts:
            next_parts.extend(p.split(sep))
        parts = next_parts

    return [p for p in (x.strip() for x in parts) if p]



def main() -> None:
    parser = argparse.ArgumentParser(
        description="从 Orthogroup 表中筛选 1:1 ortholog（每个物种列恰好 1 个基因）。"
    )
    parser.add_argument("input", type=Path, help="输入表格（csv/tsv）")
    parser.add_argument("-o", "--output", type=Path, default=Path("one_to_one_orthologs.tsv"), help="输出文件路径")
    parser.add_argument(
        "--orthogroup-col",
        default="Orthogroup",
        help="Orthogroup 列名，默认 Orthogroup",
    )
    parser.add_argument(
        "--species-cols",
        nargs="*",
        default=None,
        help="指定参与判断的物种列（默认使用除 Orthogroup 外的所有列）",
    )
    parser.add_argument(
        "--delimiter",
        choices=[",", "\\t"],
        default=None,
        help="输入分隔符，默认自动检测",
    )
    args = parser.parse_args()

    if not args.input.exists():
        raise FileNotFoundError(f"输入文件不存在: {args.input}")

    delimiter = args.delimiter or detect_delimiter(args.input)

    with args.input.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, delimiter=delimiter)
        if reader.fieldnames is None:
            raise ValueError("输入文件缺少表头")

        if args.orthogroup_col not in reader.fieldnames:
            raise ValueError(
                f"未找到 Orthogroup 列 '{args.orthogroup_col}'。可用列: {', '.join(reader.fieldnames)}"
            )

        species_cols = args.species_cols or [
            c for c in reader.fieldnames if c != args.orthogroup_col
        ]
        missing = [c for c in species_cols if c not in reader.fieldnames]
        if missing:
            raise ValueError(f"以下物种列不存在: {', '.join(missing)}")

        selected: list[dict[str, str]] = []
        total = 0
        for row in reader:
            total += 1
            if all(len(split_genes(row.get(col, ""))) == 1 for col in species_cols):
                selected.append(row)

    out_delim = "\t"
    with args.output.open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=[args.orthogroup_col] + species_cols, delimiter=out_delim)
        writer.writeheader()
        for row in selected:
            writer.writerow({k: row.get(k, "") for k in [args.orthogroup_col] + species_cols})

    print(
        f"完成：共 {total} 个 Orthogroup，筛出 {len(selected)} 个 1:1 ortholog。\n"
        f"输出文件：{args.output}"
    )


if __name__ == "__main__":
    main()
