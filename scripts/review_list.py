#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
阶段 8：导出待复核清单 JS —— 读音串（kana）残留汉字的条目，供逐条抽听。

- 例句 kana 含汉字 → 标签“裸汉字例句”；词条 kana 含汉字 → 标签“词条混汉字”。
- 附本地音频路径（取自索引）；缺失则置空，页面回退浏览器语音。
- 数据以最新清单 JSON 重新过滤，不沿用旧的错位导出。

示例：
    python review_list.py --list work/dict_audio.json \
        --index "80 本地应用/audio/dict/index.json" --app-root "80 本地应用" \
        --out "80 本地应用/review.js" --var REVIEW
"""
import argparse
import json
import re
from pathlib import Path

HAN = re.compile(r"[一-鿿]")


def main():
    ap = argparse.ArgumentParser(description="导出待复核清单 JS")
    ap.add_argument("--list", required=True, dest="list_path")
    ap.add_argument("--index", required=True)
    ap.add_argument("--app-root", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--var", default="REVIEW")
    ap.add_argument("--file-field", default="male")
    args = ap.parse_args()

    app_root = Path(args.app_root)
    entries = json.loads(Path(args.list_path).read_text(encoding="utf-8"))
    index_path = Path(args.index)
    index = json.loads(index_path.read_text(encoding="utf-8")) if index_path.exists() else {}

    out = []
    for e in entries:
        kana = e.get("kana") or ""
        if not HAN.search(kana):
            continue
        if e.get("kind") == "example":
            tag = "裸汉字例句"
        elif e.get("kind") == "word":
            tag = "词条混汉字"
        else:
            continue
        rel = index.get(e["hash"], {})
        file = rel.get(args.file_field, "")
        if file:
            mp = app_root / file
            if not mp.exists() or mp.stat().st_size == 0:
                file = ""
        out.append({
            "book": e.get("file", ""),
            "kind": e.get("kind", ""),
            "tag": tag,
            "speaker": e.get("speaker", ""),
            "head": e.get("head", ""),
            "plain": e.get("plain", ""),
            "kana": kana,
            "trans": e.get("trans", ""),
            "file": file,
        })

    payload = f"// 自动生成（待复核清单），可再生，请勿手改。\nwindow.{args.var} = "
    payload += json.dumps(out, ensure_ascii=False, indent=0) + ";\n"
    Path(args.out).write_text(payload, encoding="utf-8")

    n_ex = sum(1 for x in out if x["kind"] == "example")
    n_w = sum(1 for x in out if x["kind"] == "word")
    n_file = sum(1 for x in out if x["file"])
    print(f"待复核条目: {len(out)}（例句 {n_ex} / 词条 {n_w}），含本地音频 {n_file}")
    print(f"输出 {args.out}")


if __name__ == "__main__":
    main()
