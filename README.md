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
├── requirements.txt          # Python 依赖清单
├── LICENSE                   # MIT 许可证
├── examples/                 # 最小样例（sample.md + 解析清单 JSON）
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

- Python 3.12+（脚本在 3.13 下实测可运行）。
- 安装 Python 依赖：

  ```bash
  pip install -r requirements.txt
  ```

  包含 `pymupdf`、`sudachipy`、`sudachidict-core`（Sudachi 词典）、`jaconv`。
- edge-tts：可用 pip 安装 `edge-tts`，或使用独立可执行文件；合成脚本 `--edge` 传入其入口（exe 路径或 PATH 中的命令名）。
- OCR 引擎：NDLOCR-Lite 源码目录，路径作为 `--ndl-src` 传入；换引擎只需替换调用命令，底稿命名保持 `<页图名>.json`。

> 隐私边界：edge-tts 仅在合成阶段联网调用在线语音服务，词条读音会离开本机；生成后 mp3 留在本地，页面回放离线，未生成音频时回退本机系统日语语音。

## 快速使用

仓库 `examples/` 附一页样例 `sample.md` 与解析后的 `sample_audio_list.json`，可在不准备真实书籍的情况下跑通解析、索引与导出阶段。各脚本参数与判定点详见 `references/pipeline.md`。典型顺序：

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

## 定位与相关项目

本技能是一条"扫描日文书 → 离线听力页"的本地流水线：不做在线查词，不绑定 Anki，成品为纯静态离线页面。周边项目各覆盖链条中的一段，定位与成品形态不同：

- **OCR + 离线阅读器**：[kha-white/mokuro](https://github.com/kha-white/mokuro) —— 漫画页图 OCR 生成静态 HTML，配合弹窗词典查词；面向"读"，无逐词条 TTS 与词条/例句入库体例。
- **沉浸式学习应用**：[Fushi](https://fushi.moe/zh-cn/)、jidoujisho 等 —— 完整应用，点词查词、制卡、Anki 导出；本技能只产出可离线静态页，不内置查词与复习体系。
- **文本转语音**：[TextToVoicevox](https://alternativeto.net/software/texttovoicevox/about/)、RubiMask 等 —— 整段朗读并导出音频；无条目级 hash 索引、缺音频回退与残留汉字待复核质检。
- **挖词制卡**：[anki-miner](https://pypi.org/project/anki-miner/)、Yomitan、Ajatt-Tools Japanese 等 —— 终点是 Anki 牌组；本技能终点是静态听力页，不依赖 Anki。
- **OCR 引擎**：[ndl-lab/ndlocr_cli](https://github.com/ndl-lab/ndlocr_cli) 为上游 OCR 引擎依赖，本技能仅封装其调用，底稿命名保持 `<页图名>.json`。

## 许可

本项目以 MIT 许可证发布，见 `LICENSE`。第三方依赖各自遵循其原有许可与归属：

| 依赖 | 用途 | 许可证 | 来源 |
|---|---|---|---|
| PyMuPDF（pymupdf） | PDF 渲染页图 | AGPL-3.0 / Artifex 商业许可双轨 | [PyPI](https://pypi.org/project/pymupdf/) |
| SudachiPy | 日文形态素解析、注音切分 | Apache-2.0 | [GitHub](https://github.com/WorksApplications/sudachi.rs) |
| sudachidict-core | Sudachi 核心词典 | Apache-2.0 | [GitHub](https://github.com/WorksApplications/SudachiDict) |
| jaconv | 假名与罗马字转换 | MIT | [GitHub](https://github.com/ikegami-yukino/jaconv) |
| edge-tts（可选） | 在线 TTS 合成 | LGPL-3.0-only AND MIT | [GitHub](https://github.com/rany2/edge-tts) |
| NDLOCR-Lite（外部前置） | 扫描页 OCR 底稿 | CC BY 4.0 | 外部源码目录，由 `--ndl-src` 传入 |

> 注意：PyMuPDF 为 AGPL-3.0 与 Artifex 商业许可双轨授权，闭源商业使用需另行取得商业许可。NDLOCR-Lite 不随本仓库分发，其许可证以其源码目录内的 LICENSE 为准。

## 说明

本仓库只沉淀流水线脚本、规范与页面模板，不含任何书籍原文、音频或个人笔记。
