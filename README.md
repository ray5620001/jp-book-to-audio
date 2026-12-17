# jp-book-to-audio

![JP Book to Audio 横幅](docs/images/banner.webp)

把一本**无文字层的扫描日文书籍**，逐步做成**带 ruby 注音、本地 TTS 发音、可离线抽听**的知识库成品的一套可复用脚本与规范。

脚本按阶段拆开，每步可断点续跑、可单独复跑；所有路径由命令行参数传入，不写死盘号与库根，换机后改路径即可复用。

## 离线听力页

成品为纯本地离线网页：词条与例句分组展示，每条配本地 edge-tts 发音，支持筛选、逐条朗读、播放全部与停止；本地缺音频时回退浏览器日语语音。

![离线听力页界面](docs/images/listen-page.png)

## 流水线（八步）

1. **预检**：判断 PDF 是否无文字层，记录页数与版式。
2. **渲染页图**：PDF → `p{04d}.png`（默认 200 dpi）。
3. **OCR 底稿**：批量 OCR 出逐页 JSON 底稿，断点续跑。
4. **校对注音入库**：对照页图与底稿写成成品 md；自动挂 ruby，待校清单人工/多模态复核。
5. **解析清单**：成品 md → 统一条目 JSON（ruby 归一化、清洗、hash、残留汉字质检）。
6. **重建索引**：清单 + mp3 → `index.json` 台账。
7. **合成发音**：edge-tts 断点续跑、非空跳过、重试、不加速防吞音。
8. **导出与复验**：导出网页数据与残留汉字待复核清单，浏览器复验播放/分组/高亮。

```mermaid
flowchart LR
    A["1 预检<br/>判断扫描件 / 版式"] --> B["2 渲染页图<br/>PDF → PNG"]
    B --> C["3 OCR 底稿<br/>逐页 JSON，断点续跑"]
    C --> D["4 校对注音入库<br/>对照页图写成成品 md"]
    D --> E["5 解析清单<br/>归一化 / 清洗 / 质检"]
    E --> F["6 重建索引<br/>mp3 台账"]
    F --> G["7 合成发音<br/>edge-tts 防吞音"]
    G --> H["8 导出与复验<br/>网页数据 + 待复核清单"]
```

## 目录结构

```
jp-book-to-audio/
├── SKILL.md                  # 技能总控说明（流水线 + 脚本速查 + 落地要点）
├── scripts/
│   ├── render_pdf.py         # PDF → 页图
│   ├── run_ocr.py            # 批量 OCR 底稿
│   ├── ruby_tag.py           # 日文句子自动挂 ruby
│   ├── parse_md_list.py      # 成品 md → 条目清单 JSON
│   ├── build_audio_index.py  # 重建音频索引台账
│   ├── synth_tts.py          # edge-tts 批量合成 mp3
│   ├── export_web_data.py    # 清单 + 索引 → 网页数据 JS
│   └── review_list.py        # 残留汉字待复核清单
├── references/
│   ├── pipeline.md           # 八步细则、环境依赖、排障与常见坑
│   ├── markdown-conventions.md # 入库 md 体例、ruby 写法、清洗口径
│   └── audio-conventions.md  # 音频目录/命名/音色/防吞音/索引字段
└── assets/
    └── listen-page/          # 离线听力页模板（html / css / js）
```

## 环境与依赖

- Python 3.12
- Python 包：`pymupdf`、`sudachipy`、`jaconv`（含 Sudachi 词典）
- edge-tts（Python 包或独立 exe 均可）
- OCR 引擎：NDLOCR-Lite 源码目录（路径作为 `--ndl-src` 传入）；换引擎只需替换调用命令

## 快速使用

各脚本参数与判定点详见 `references/pipeline.md`。典型顺序：

```bash
# 1. 渲染样张
python scripts/render_pdf.py --pdf book.pdf --out work/pages --dpi 200 --pages 0 1 2

# 2. 批量 OCR 底稿
python scripts/run_ocr.py --pages work/pages --draft work/ocr_draft --ndl-src /path/to/ndlocr/src

# 3. 人工/多模态校对写成成品 md（体例见 references/markdown-conventions.md）

# 4. 解析清单并质检
python scripts/parse_md_list.py --src work/book.md --out work/audio_list.json

# 5. 重建索引
python scripts/build_audio_index.py --list work/audio_list.json --app-root work --subdirs male:book --out work/index.json

# 6. 试点合成（先 --limit 20 听是否吞音）
python scripts/synth_tts.py --list work/audio_list.json --audio-dir work/audio --index work/index.json --subdir book --voice ja-JP-KeitaNeural --limit 20

# 7. 导出网页数据
python scripts/export_web_data.py --list work/audio_list.json --index work/index.json --app-root work --out work/data.js

# 8. 导出残留汉字待复核清单
python scripts/review_list.py --list work/audio_list.json --index work/index.json --app-root work --out work/review.js
```

## 落地要点

- **先质检再合成**：解析完先看缺译文、kana 残留汉字、重复 plain 统计，再进合成。
- **试点先行**：合成先 `--limit 20` 听开头是否吞音、读音是否正确，再全本铺开。
- **断点续跑**：合成与 OCR 都跳过已存在的非空产物；中断后直接重跑，不会重做。
- **本地优先、回退兜底**：页面优先播本地 mp3，失败再回退浏览器日语语音；缺音频路径置空。
- **不改已入库正文**：残留汉字、错位注音、缺译文先进待复核清单，人工抽听后再决定是否修订 md。
- **体例适配**：`parse_md_list.py` 默认词典体例；语法句型书、会话书、阅读文章书版式不同，解析正则需按实际版式调整（见 `references/pipeline.md`）。

## 说明

本仓库只沉淀流水线脚本、规范与页面模板，不含任何书籍原文、音频或个人笔记。
