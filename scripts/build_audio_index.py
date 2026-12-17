#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
阶段 5：从清单 JSON 重建音频索引 index.json（台账固化）。

- 按 hash 去重，复用条目共享同一音频。
- 每个音色对应一条路径字段；分别校验 mp3 存在且非空，缺失的一档置空，
  网页回退浏览器语音合成。
- trans 以清单为准；元数据（head/plain/kana/speaker/head 等）随索引保留。

示例（单音色男声，子目录 dict）：
    python build_audio_index.py --list work/dict_audio.json --app-root "80 本地应用" \
        --subdirs male:dict --out "80 本地应用/audio/dict/index.json"

示例（双音色：女声 baodian / 男声 baodian_male）：
    python build_audio_index.py --list work/baodian_audio.json --app-root "80 本地应用" \
        --subdirs female:baodian male:baodian_male --out "80 本地应用/audio/baodian/index.json"
"""
import argparse
import json
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description="重建音频索引 index.json")
    ap.add_argument("--list", required=True, dest="list_path", help="清单 JSON")
    ap.add_argument("--app-root", required=True, help="网页/音频根目录（含 audio/）")
    ap.add_argument("--subdirs", nargs="+", required=True,
                    help="音色字段:音频子目录，如 male:dict；可多项")
    ap.add_argument("--out", required=True, help="index.json 输出路径")
    args = ap.parse_args()

    app_root = Path(args.app_root)
    entries = json.loads(Path(args.list_path).read_text(encoding="utf-8"))

    subs = []
    for item in args.subdirs:
        field, sub = item.split(":", 1)
        subs.append((field, sub))

    index = {}
    miss = {field: 0 for field, _ in subs}
    for e in entries:
        h = e["hash"]
        if h in index:
            continue
        rec = {
            "kind": e.get("kind", ""),
            "file": e.get("file", ""),
            "speaker": e.get("speaker", ""),
            "head": e.get("head", ""),
            "plain": e.get("plain", ""),
            "kana": e.get("kana", ""),
            "trans": e.get("trans", ""),
        }
        for field, sub in subs:
            mp3 = app_root / "audio" / sub / f"{h}.mp3"
            if mp3.exists() and mp3.stat().st_size > 0:
                rec[field] = f"audio/{sub}/{h}.mp3"
            else:
                rec[field] = ""
                miss[field] += 1
        index[h] = rec

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")

    wt = sum(1 for v in index.values() if v.get("trans"))
    print(f"条目 {len(entries)}  唯一索引 {len(index)}  带译文 {wt}")
    for field, _ in subs:
        print(f"  缺 {field}: {miss[field]}")
    print(f"输出 {out}")


if __name__ == "__main__":
    main()
