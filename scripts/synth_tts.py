#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
阶段 6：edge-tts 批量合成本地 mp3（断点续跑、防吞音）。

- 喂 TTS：默认用清洗后的 kana；剔除星号/圈码/括号提示，波浪号统一 〜。
- 命名：<hash>.mp3（hash 基于 plain，稳定可复算，复用条目共享音频）。
- 断点续跑：mp3 已存在且非空则跳过；3 次重试；不加语速（防吞音）。
- 每写一条即落盘索引，进程中断后可直接重跑，非空旧文件自动跳过。

示例：
    python synth_tts.py --list work/dict_audio.json --audio-dir "80 本地应用/audio/dict" \
        --index "80 本地应用/audio/dict/index.json" --edge "C:/Python312/Scripts/edge-tts.exe"
    python synth_tts.py ... --limit 20          # 试点前 20 条
    python synth_tts.py ... --file-prefix あ行  # 只合成某分册
"""
import argparse
import json
import re
import subprocess
import time
from pathlib import Path

PAREN_RE = re.compile(r"（[^）]*）|\([^)]*\)")
CIRCLE_RE = re.compile(r"[①②③④⑤⑥⑦⑧⑨⑩]")


def clean_tts(t: str) -> str:
    t = t.replace("*", "")
    t = CIRCLE_RE.sub("", t)
    t = PAREN_RE.sub("", t)
    t = t.replace("～", "〜")
    return t.strip()


def main():
    ap = argparse.ArgumentParser(description="edge-tts 批量合成 mp3")
    ap.add_argument("--list", required=True, dest="list_path")
    ap.add_argument("--audio-dir", required=True)
    ap.add_argument("--index", required=True)
    ap.add_argument("--edge", required=True, help="edge-tts.exe 路径")
    ap.add_argument("--voice", default="ja-JP-KeitaNeural")
    ap.add_argument("--file-field", default="male", help="索引中写回的路径字段名")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--file-prefix", default="", help="只合成某分册文件名前缀")
    ap.add_argument("--subdir", default=None,
                    help="音频子目录名（相对 audio/）；缺省取 audio-dir 末级目录名")
    ap.add_argument("--retries", type=int, default=3)
    args = ap.parse_args()

    entries = json.loads(Path(args.list_path).read_text(encoding="utf-8"))
    if args.file_prefix:
        entries = [e for e in entries if e.get("file", "").startswith(args.file_prefix)]
    if args.limit:
        entries = entries[: args.limit]

    audio_dir = Path(args.audio_dir)
    index_path = Path(args.index)
    audio_dir.mkdir(parents=True, exist_ok=True)
    subdir = args.subdir or audio_dir.name
    index = json.loads(index_path.read_text(encoding="utf-8")) if index_path.exists() else {}

    ok = fail = skip = 0
    fails = []

    def rel(e, rel_file):
        return {
            "kind": e.get("kind", ""),
            "file": e.get("file", ""),
            "speaker": e.get("speaker", ""),
            "head": e.get("head", ""),
            "plain": e.get("plain", ""),
            "kana": e.get("kana", ""),
            "trans": e.get("trans", ""),
            args.file_field: rel_file,
        }

    for e in entries:
        text = clean_tts(e.get("kana") or e.get("plain") or "")
        if not text:
            fail += 1
            fails.append((e.get("head", ""), "空文本"))
            continue
        h = e["hash"]
        out = audio_dir / f"{h}.mp3"
        if out.exists() and out.stat().st_size > 0:
            skip += 1
            index[h] = rel(e, f"audio/{subdir}/{out.name}")
            continue

        err = ""
        for attempt in range(args.retries):
            try:
                res = subprocess.run(
                    [args.edge, "--voice", args.voice, "--text", text, "--write-media", str(out)],
                    capture_output=True, text=True, timeout=60,
                )
                err = (res.stderr or "").strip()[:120]
                if res.returncode != 0 or not out.exists() or out.stat().st_size == 0:
                    raise RuntimeError(err or "合成失败")
                break
            except Exception as ex:
                err = str(ex)
                time.sleep(2)
        if err:
            fail += 1
            fails.append((e.get("head", ""), err))
            print(f"  失败 {e.get('head', '')}: {err}")
        else:
            ok += 1
            index[h] = rel(e, f"audio/{subdir}/{out.name}")
        index_path.write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
        time.sleep(0.12)

    print(f"完成：新合成 {ok}，跳过 {skip}，失败 {fail}；索引 {len(index)} 条")
    if fails:
        print("失败清单：")
        for i, err in fails:
            print(f"  {i} :: {err}")


if __name__ == "__main__":
    main()
