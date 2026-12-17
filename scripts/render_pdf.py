#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
阶段 1：把扫描版 PDF 逐页渲染成 PNG 页图，供 OCR 与多模态校对使用。
- 无文字层的扫描书也适用；先判断 PDF 是否自带文字层（见 pipeline.md）。
- 命名 p{04d}.png（从 0 起），与 run_ocr.py 的底稿命名一一对应。

示例：
    python render_pdf.py --pdf "D:/books/xxx.pdf" --out "D:/work/xxx/pages"
    python render_pdf.py --pdf xxx.pdf --out pages --dpi 180 --pages 0 1 2
"""
import argparse
from pathlib import Path

import pymupdf


def main():
    ap = argparse.ArgumentParser(description="PDF 渲染为 PNG 页图")
    ap.add_argument("--pdf", required=True, help="输入 PDF 路径")
    ap.add_argument("--out", required=True, help="页图输出目录")
    ap.add_argument("--dpi", type=int, default=200, help="渲染分辨率，默认 200")
    ap.add_argument("--pages", nargs="*", default=None,
                    help="只渲染指定页码（0 起，空格分隔）；缺省全部")
    args = ap.parse_args()

    src = Path(args.pdf)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    only = set(args.pages) if args.pages else None

    doc = pymupdf.open(src)
    print(f"pages: {doc.page_count}  dpi: {args.dpi}")
    for i, page in enumerate(doc):
        if only and str(i) not in only:
            continue
        pix = page.get_pixmap(dpi=args.dpi)
        pix.save(out / f"p{i:04d}.png")
    doc.close()
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
