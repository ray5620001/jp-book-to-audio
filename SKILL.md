---
name: jp-book-to-audio
description: "日文扫描书/词典/笔记从 PDF 到本地发音听力页的完整落地流水线：无文字层 PDF 预检与页图渲染、批量 OCR 出底稿、ruby 注音与多模态校对入库、md 解析成音频清单、edge-tts 断点续跑合成防吞音 mp3、重建音频索引、导出离线网页数据、导出残留汉字待复核清单。当用户要把扫描版日文书籍/OCR 文稿做成带注音和发音的知识库，或给已有日语词典/笔记批量配本地发音、搭离线听力页，或排查音频吞音、0 字节 mp3、缺音频、kana 残留汉字、译文错位时使用。"
---

# 日文扫描书 → 注音入库 → 本地发音听力页

把一本**无文字层的扫描日文书籍**，逐步做成**带 ruby 注音、本地男声发音、可离线抽听**的成品知识库。脚本按阶段拆开，每步可断点续跑、可单独复跑；路径全部由参数传入，换机改路径即可复用。

## 流水线（八步）

1. **预检**：判断 PDF 是否无文字层（`page.get_text()` 字符极少即扫描件），记录页数与版式。
2. **渲染页图**：`scripts/render_pdf.py`，PDF → `p{04d}.png`（默认 200 dpi）。
3. **OCR 底稿**：`scripts/run_ocr.py`，批量 OCR 出逐页 JSON 底稿，断点续跑。
4. **校对注音入库**：对照页图与底稿写成成品 md；`scripts/ruby_tag.py` 辅助自动挂 ruby，待校清单人工/多模态复核。体例见 `references/markdown-conventions.md`。
5. **解析清单**：`scripts/parse_md_list.py`，成品 md → 统一条目 JSON（ruby 归一化、清洗、hash、残留汉字质检）。
6. **重建索引**：`scripts/build_audio_index.py`，清单 + mp3 → `index.json` 台账。
7. **合成发音**：`scripts/synth_tts.py`，edge-tts 断点续跑、非空跳过、3 次重试、不加速防吞音。
8. **导出与复验**：`scripts/export_web_data.py` 导出网页数据；`scripts/review_list.py` 导出残留汉字待复核清单；浏览器复验播放/分组/高亮。

各阶段判定点、断点续跑、排障与常见坑见 `references/pipeline.md`。

## 脚本速查

| 脚本 | 阶段 | 关键参数 |
| --- | --- | --- |
| `render_pdf.py` | PDF→页图 | `--pdf --out --dpi --pages` |
| `run_ocr.py` | 批量 OCR | `--pages --draft --ndl-src` |
| `ruby_tag.py` | 自动注音 | 句子参数 或 `--file` |
| `parse_md_list.py` | md→清单 JSON | `--src --out` |
| `build_audio_index.py` | 重建索引 | `--list --app-root --subdirs 音色:子目录 --out` |
| `synth_tts.py` | 合成 mp3 | `--list --audio-dir --index --edge --voice --file-field --subdir --limit --file-prefix` |
| `export_web_data.py` | 导出网页数据 | `--list --index --app-root --out --var --file-field` |
| `review_list.py` | 待复核清单 | `--list --index --app-root --out --var --file-field` |

## 模板与参考文档

- `assets/listen-page/`：离线听力页模板三件套（`listen.html` / `listen.css` / `listen-app.js`），数据文件 `data.js`（`window.DATA`）由 `export_web_data.py` 生成。复制后按数据集调整标题与变量名。
- `references/pipeline.md`：八步流水线细则、环境依赖、排障与常见坑。
- `references/markdown-conventions.md`：入库 md 体例、ruby 写法、清洗口径、自检清单。
- `references/audio-conventions.md`：音频目录/命名/音色/防吞音/索引字段/回退语音/gitignore 规则。

## 落地要点

- **先质检再合成**：阶段 5 跑完先看缺译文、kana 残留汉字、重复 plain 统计，再进合成。
- **试点先行**：合成先 `--limit 20` 听开头是否吞音、读音是否正确，再全本铺开。
- **断点续跑**：合成与 OCR 都跳过已存在的非空产物；进程中断后直接重跑，不会重做。
- **本地优先、回退兜底**：页面优先播本地 mp3，失败再回退浏览器日语语音；缺音频路径置空。
- **不改已入库正文**：残留汉字、错位注音、缺译文先进待复核清单，人工抽听后再决定是否修订 md。
