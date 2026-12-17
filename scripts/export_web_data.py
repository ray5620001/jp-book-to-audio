#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
阶段 7：清单 JSON + 音频索引 → 内联网页数据 JS（window.<VAR>）。

- 按索引把本地 mp3 路径回填到每条；mp3 缺失或为 0 字节时路径置空，
  页面回退浏览器语音合成。
- 输出为自动生成的内联数据文件，勿手改；重跑本脚本即可再生。

示例：
    python export_web_data.py --list work/dict_audio.json \
        --index "80 本地应用/audio/dict/index.json" \
        --app-root "80 本地应用" --out "80 本地应用/dict.js" --var DICT
"""
import argparse
import json
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description="导出网页内联数据 JS")
    ap.add_argument("--list", required=True, dest="list_path")
    ap.add_argument("--index", required=True)
    ap.add_argument("--app-root", required=True, help="网页/音频根目录（校验 mp3 用）")
    ap.add_argument("--out", required=True)
    ap.add_argument("--var", default="DATA", help="window 变量名，默认 DATA")
    ap.add_argument("--file-field", default="male", help="索引里取路径的字段")
    args = ap.parse_args()

    app_root = Path(args.app_root)
    entries = json.loads(Path(args.list_path).read_text(encoding="utf-8"))
    index_path = Path(args.index)
    index = json.loads(index_path.read_text(encoding="utf-8")) if index_path.exists() else {}

    out = []
    miss = 0
    for e in entries:
        rel = index.get(e["hash"], {})
        file = rel.get(args.file_field, "")
        if file:
            mp = app_root / file
            if not mp.exists() or mp.stat().st_size == 0:
                file = ""
        if not file:
            miss += 1
        out.append({
            "book": e.get("file", ""),
            "kind": e.get("kind", ""),
            "speaker": e.get("speaker", ""),
            "head": e.get("head", ""),
            "plain": e.get("plain", ""),
            "kana": e.get("kana", ""),
            "trans": e.get("trans", ""),
            "file": file,
        })

    payload = f"// 自动生成（网页数据），可再生，请勿手改。\nwindow.{args.var} = "
    payload += json.dumps(out, ensure_ascii=False, indent=0) + ";\n"
    Path(args.out).write_text(payload, encoding="utf-8")

    print(f"条目 {len(out)}  缺音频 {miss}")
    print(f"输出 {args.out}")


if __name__ == "__main__":
    main()
