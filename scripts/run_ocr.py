#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
阶段 2：对页图目录批量跑 OCR，生成逐页 JSON 底稿（断点续跑）。

默认对接 NDLOCR-Lite（目录内含 src/ocr.py）；其它 OCR 引擎只需替换
调用命令，底稿命名保持 <页图名>.json 即可被后续步骤识别。

断点续跑：已存在非空底稿的页跳过，只把待处理页图复制到临时目录再识别，
避免重复调用引擎。

示例：
    python run_ocr.py --pages pages --draft ocr_draft --ndl-src /path/to/ndlocr/src
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description="批量 OCR 页图，生成 JSON 底稿")
    ap.add_argument("--pages", required=True, help="页图目录（p*.png）")
    ap.add_argument("--draft", required=True, help="OCR 底稿输出目录")
    ap.add_argument("--ndl-src", required=True, help="NDLOCR-Lite 源码目录（含 ocr.py）")
    args = ap.parse_args()

    pages_dir = Path(args.pages)
    draft_dir = Path(args.draft)
    ndl_src = Path(args.ndl_src)
    ocr_py = ndl_src / "ocr.py"
    draft_dir.mkdir(parents=True, exist_ok=True)

    pending = []
    for img in sorted(pages_dir.glob("p*.png")):
        draft = draft_dir / f"{img.stem}.json"
        if not draft.exists() or draft.stat().st_size == 0:
            pending.append(img)

    if not pending:
        print("无待处理页（底稿齐全）")
        return

    tmp = pages_dir.parent / "ocr_pending"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True, exist_ok=True)
    for img in pending:
        shutil.copy2(img, tmp / img.name)

    print(f"[ocr] 待处理 {len(pending)} 页")
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ndl_src) + os.pathsep + env.get("PYTHONPATH", "")
    cmd = [sys.executable, str(ocr_py), "--sourcedir", str(tmp), "--output", str(draft_dir)]
    subprocess.run(cmd, cwd=str(ndl_src), env=env, check=True)
    print(f"[ocr] 完成；底稿目录 {draft_dir}")


if __name__ == "__main__":
    main()
