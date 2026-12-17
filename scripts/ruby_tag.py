#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
阶段 3：对日文句子自动挂 ruby 注音，并输出待校清单。

- SudachiPy 分词；jaconv 片假→平假。
- 含汉字的形态素挂 ruby；纯数字/编号/片假名词不注音。
- 用言（动词/形容词）剥离送假名，汉字词干挂注，读音列入待校。
- 输出：ruby 串 + 待校清单（用言、读音存疑），供人工/多模态复核后入库。

依赖：sudachipy、jaconv（以及 Sudachi 词典，随 SudachiPy 安装）。

示例：
    python ruby_tag.py "日本語の勉強を始めた"
    python ruby_tag.py --file sentences.txt
"""
import argparse
import re
import sys

import jaconv
from sudachipy import Dictionary

tok = Dictionary().tokenizer()

KANJI = re.compile(r"[一-龿々〆ヵヶ]")
HIRA_TAIL = re.compile(r"[ぁ-ゖー]+$")


def split_stem(surf):
    """拆 (汉字词干, 送假名词尾)。无送假名则词尾为空。"""
    m = HIRA_TAIL.search(surf)
    if m:
        tail = m.group(0)
        stem = surf[: -len(tail)]
        if KANJI.search(stem):
            return stem, tail
    return surf, ""


def strip_reading(reading, n):
    """读音去末尾 n 个假名（粗略，拗音/长音按字符）。"""
    if n <= 0:
        return reading
    return reading[:-n] if len(reading) >= n else reading


def tag(sentence):
    out = []
    flags = []
    for m in tok.tokenize(sentence):
        surf = m.surface()
        if not KANJI.search(surf):
            out.append(surf)
            continue
        read = jaconv.kata2hira(m.reading_form())
        pos0 = m.part_of_speech()[0]
        stem, tail = split_stem(surf)
        if tail:  # 用言，剥离送假名
            stem_read = strip_reading(read, len(tail))
            out.append(f"<ruby>{stem}<rt>{stem_read}</rt></ruby>{tail}")
            flags.append(f"[用言待校] {surf}（読 {read}）→ 幹 {stem_read}")
        else:
            out.append(f"<ruby>{stem}<rt>{read}</rt></ruby>")
            if pos0 not in ("名詞", "接尾辞", "接頭辞"):
                flags.append(f"[复核] {surf}（{pos0}，読 {read}）")
    return "".join(out), flags


def main():
    ap = argparse.ArgumentParser(description="日文句子自动挂 ruby 注音")
    ap.add_argument("sentences", nargs="*", help="一句或多句日文")
    ap.add_argument("--file", help="每行一句的文本文件")
    args = ap.parse_args()

    sentences = list(args.sentences)
    if args.file:
        sentences.extend(ln.strip() for ln in open(args.file, encoding="utf-8") if ln.strip())

    for sent in sentences:
        ruby, flags = tag(sent)
        print("文:", sent)
        print("ruby:", ruby)
        for f in flags:
            print("   ", f)
        print("-" * 50)


if __name__ == "__main__":
    main()
