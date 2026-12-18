#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
阶段 4：把已入库的 md 词典/笔记解析成统一音频条目清单 JSON（不合成，先解析核对）。

默认词典体例（与入库 md 一致）：
- 词条标题：### 词目假名【汉字表记】；其后第一段普通中文为释义。
- 例句：- A：/ - B：日文（含 ruby）；紧跟 `译文：` 行配对中文。
- ruby 归一化：plain 留汉字，kana 用 rt 读音替换 ruby 整体。
- 清洗：去星号/圈码/整段括号舞台提示，波浪号统一 〜。

字段：file, kind(word/example), speaker, head, kanji, plain, kana, trans,
hash(md5(plain)[:10]，稳定可复算)。

质检输出：词条/例句计数、例句含译文、kana 残留汉字、词条假名残留汉字、
重复 plain 组数，并列出残留汉字条目供复核。

示例：
    python parse_md_list.py --src ./work/book.md --out ./work/audio_list.json
"""
import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

RUBY_RE = re.compile(r"<ruby>(.*?)<rt>(.*?)</rt></ruby>")
KANA_RE = re.compile(r"[ぁ-んァ-ヶー]")
KANJI_RE = re.compile(r"[一-龯]")
TRANS_PREFIX = re.compile(r"^译文[：:]\s*")
PAREN_RE = re.compile(r"（[^）]*）|\([^)]*\)")
CIRCLE_RE = re.compile(r"[①②③④⑤⑥⑦⑧⑨⑩]")
LABEL_RE = re.compile(r"^\*\*【(用法|解说|表记|例句)】\*\*")


def plain_text(s):
    return RUBY_RE.sub(lambda m: m.group(1), s)


def kana_text(s):
    return RUBY_RE.sub(lambda m: m.group(2), s)


def clean_tts(t):
    t = t.replace("*", "")
    t = CIRCLE_RE.sub("", t)
    t = PAREN_RE.sub("", t)
    t = t.replace("～", "〜")
    return t.strip()


def parse_file(path: Path):
    entries = []
    lines = path.read_text(encoding="utf-8").splitlines()
    fm_end = -1
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                fm_end = i
                break
    cur_word = None
    last_ex = None
    for idx, raw in enumerate(lines):
        line = raw.rstrip()
        if idx <= fm_end:
            continue
        if line.strip() == "---":
            continue
        if line.startswith(">") or "返回：" in line:
            continue
        c = line.strip()
        if not c or c.startswith("|"):
            continue

        if c.startswith("### "):
            head = c[4:].strip()
            m = re.match(r"^(.*?)【(.*)】\s*$", head)
            kana, kanji = (m.group(1).strip(), m.group(2).strip()) if m else (head, "")
            h = hashlib.md5(kana.encode("utf-8")).hexdigest()[:10]
            cur_word = {"file": path.stem, "kind": "word", "speaker": "",
                        "head": head, "kanji": kanji,
                        "plain": kana, "kana": kana, "trans": "", "hash": h}
            entries.append(cur_word)
            last_ex = None
            continue
        if c.startswith("#"):
            continue

        if TRANS_PREFIX.match(c):
            if last_ex:
                last_ex["trans"] = TRANS_PREFIX.sub("", c).strip()
            continue

        m = re.match(r"^[-–—]\s*([AB])[：:]\s*(.*)$", c)
        if m:
            sp, body = m.group(1), m.group(2).strip()
            plain = plain_text(body)
            kana = kana_text(body)
            h = hashlib.md5(plain.encode("utf-8")).hexdigest()[:10]
            ex = {"file": path.stem, "kind": "example", "speaker": sp,
                  "head": cur_word["head"] if cur_word else "",
                  "plain": plain, "kana": kana, "trans": "", "hash": h}
            entries.append(ex)
            last_ex = ex
            continue

        if LABEL_RE.match(c):
            continue

        if cur_word and not cur_word["trans"]:
            cur_word["trans"] = c
            continue

    return entries


def collect(src: Path):
    if src.is_file():
        return [src]
    return sorted(p for p in src.glob("*.md") if not p.name.startswith("00"))


def main():
    ap = argparse.ArgumentParser(description="md → 音频条目清单 JSON")
    ap.add_argument("--src", required=True, help="md 文件或分册目录")
    ap.add_argument("--out", required=True, help="输出清单 JSON 路径")
    args = ap.parse_args()

    src = Path(args.src)
    entries = []
    for f in collect(src):
        entries.extend(parse_file(f))

    words = [e for e in entries if e["kind"] == "word"]
    exs = [e for e in entries if e["kind"] == "example"]
    with_trans = sum(1 for e in exs if e["trans"])
    ex_kana_kanji = [e for e in exs if KANJI_RE.search(clean_tts(e["kana"]))]
    w_kana_kanji = [e for e in words if KANJI_RE.search(e["kana"])]
    dup = Counter(e["plain"] for e in entries)
    dups = {k: v for k, v in dup.items() if v > 1}

    print(f"分册数: {len(collect(src))}  词条: {len(words)}  例句: {len(exs)}  合计: {len(entries)}")
    print(f"例句含译文: {with_trans}  例句 kana 残留汉字: {len(ex_kana_kanji)}")
    print(f"词条假名残留汉字: {len(w_kana_kanji)}  重复 plain: {len(dups)} 组")
    print("\n--- 词条残留汉字 ---")
    for w in w_kana_kanji:
        print(f"  {w['head']}")
    print("\n--- 例句残留汉字样例（前 12）---")
    for e in ex_kana_kanji[:12]:
        print(f"  [{e['file']} {e['speaker']}] {clean_tts(e['kana'])}")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(entries, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n输出: {out}")


if __name__ == "__main__":
    main()
