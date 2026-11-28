#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 README.md。

【为什么用脚本生成而不用手写】
  README 里的覆盖率、条目数必须与 data/coverage.json **逐位一致**。
  手写数字一定会漂（本项目历史上「底账自报误数」已经踩过一次）。
  改了数据就重跑本脚本，README 随之更新。
"""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cov = json.load(open(os.path.join(ROOT, 'data', 'coverage.json'), encoding='utf-8'))
prov = json.load(open(os.path.join(ROOT, 'data', 'provenance.json'), encoding='utf-8'))
c, n = cov['coverage_cnt'], cov['total_words']
# 以下数字一律取自落盘的审计记录，不在本脚本里手写（改了数据源就改 provenance.json）
MR_TOTAL = prov['match_root']['根义表总键数']
MR_DROPPED = prov['match_root']['其中仅来自该项目的键数']


def pct(k):
    return '%.1f%%' % (c[k] / n * 100)


def md5(path):
    try:
        return subprocess.run(['md5', '-q', path], capture_output=True, text=True).stdout.strip()[:12]
    except Exception:
        return '?'


OUT = os.path.join(ROOT, 'README.md')
txt = f"""# 六级词汇 · 词根词缀版（开源数据版）

一个纯前端、离线可用的六级词汇工具：初筛打标、间隔复习（SRS）、随机速览、**自动发音速刷**。
单文件 `index.html`，双击即用，进度存浏览器本地，不联网、不上传。

> **数据全部来自可自由分发的来源。本仓库不含任何背单词 App 的释义 / 例句 / 助记。**

---

## 界面一览

| | |
|:---:|:---:|
| ![初筛](docs/screenshots/01-初筛.png) | ![攻克](docs/screenshots/02-攻克.png) |
| **初筛** —— 全表打标，按词根家族分组，助记列是词根拆解 | **攻克** —— 间隔复习卡片 |
| ![速览](docs/screenshots/03-速览.png) | ![快速复习](docs/screenshots/05-快速复习-释义已出.png) |
| **速览** —— 「模糊 + 不知道」随机快扫 | **快速复习** —— 自动发音 → 自动出释义 → 自动下一个 |

## 用法

1. 下载 `index.html`，双击用浏览器打开。
2. 顶部四个板块：
   - **初筛** —— 全表打标（<kbd>1</kbd> 熟知 / <kbd>2</kbd> 模糊 / <kbd>3</kbd> 不知道 / <kbd>0</kbd> 清除）
   - **攻克** —— 间隔复习（5 分 → 30 分 → 2 时 → 8 时 → 1 天 → 2 天 → 4 天 → 7 天 → 15 天 → 30 天）
   - **速览** —— 「模糊 + 不知道」随机快扫
   - **快速复习** —— 自动发音 → 念完自动出释义与词根拆解 → 2 秒后自动切下一个；每天 0 点重排
3. 底栏可换发音源（系统语音 / 在线美音 / 在线英音）、嗓音、语速。

键盘：<kbd>空格</kbd> 暂停或继续 · <kbd>←</kbd><kbd>→</kbd> 换词 · <kbd>S</kbd> 重播本词。

---

## 数据来源与许可

| 内容 | 来源 | 许可 | 说明 |
|---|---|---|---|
| 词头（哪些词属六级大纲） | 大学英语六级考试大纲 | **事实性信息，不受著作权保护** | 只取词头字符串 |
| **释义** | [eslsoft/engra](https://github.com/eslsoft/engra) | **MIT** | `dict/words.csv` 的 `meaning` |
| **音标** | 同上 | **MIT** | `dict/words.csv` 的 `phonetic`，已规范化为标准 IPA（见下） |
| **词根拆解（注记）** | 同上 | **MIT** | `dict/roots/*.yml` 的 `mnemonic` |
| **词根 / 词族归属** | 同上 | **MIT** | `dict/words.csv` 的 `roots` |
| **词根释义** | 同上 | **MIT** | `dict/roots/*.yml` 的 `meaning` |
| 工具代码、构建脚本、文档 | 本仓库 | **MIT** | 见 `LICENSE` |

上游许可原文在 `third_party/engra/LICENSE.txt`（MIT，Copyright © 2023 Ambor）。

### 逐词覆盖率（机器生成，分母 {n}）

| 字段 | 有内容 | 占比 |
|---|---:|---:|
| 释义 | {c['m']} | **{pct('m')}** |
| 音标 | {c['ph']} | **{pct('ph')}** |
| 词根归属 | {c['r']} | {pct('r')} |
| 词根释义 | {c['g']} | {pct('g')} |
| 词根拆解 | {c['x']} | {pct('x')} |
| 以上全无 | {c['none']} | {pct('none')} |

共 **{n}** 词、**{cov['families']}** 个词根家族、**{cov['no_root']}** 词无词根（单列在末尾）。

### 音标记法的规范化

上游 engrā 的音标用的是混合记法，本仓库统一成标准 IPA（`scripts/build_data.py` 里有实测归纳的对照表）：

| engrā | 标准 IPA | 实测条数 |
|---|---|---:|
| `'` 或 `ˈ`（主重音，两种混写） | `ˈ` U+02C8 | 3503 |
| `:`（元音长度） | `ː` U+02D0 | 1338 |
| `,` 或段首 `.`（次重音） | `ˌ` U+02CC | 231 |
| `ә` | `ə` | — |

多音词用 `. ` 分隔（如 `ˈminit. maiˈnjuːt`）。这些只是**记法转换**，不改动任何发音本身。

> 缺释义 / 缺音标的词**如实留空**，没有从任何地方补。宁可空着，不给错的、也不给没权利给的。

---

## ⚠️ 关于数据来源，我们必须说清楚的两件事

这两条是我们在整理过程中**自己查出来**的，不写出来不厚道：

1. **engra 自述其词根数据部分爬取自公开渠道。** 其 README 的待办清单里有一条已完成项：

   > `- [x] 从公开渠道爬取单词词根的数据并补充到词根库中`

   我们**未独立核实**其 `words.csv` 中音标与释义的原始出处。因此本仓库的
   数据**不声称来源完全无瑕疵**，使用者请自行判断。
   （作为对照：我们也评估过 ECDICT，因其 README 明写释义取自第三方词汇表、
   音标由爬虫取得，故**未采用**。）

2. **我们刻意丢弃了另一批数据。** 个人版工具里有一个词根释义表，其中
   **{MR_DROPPED} 条只来自 `lnkDrop/Match-Root`，而该项目没有 license 声明**。
   本仓库只保留 engrā 原生的根义，那 {MR_DROPPED} 条**已全部剔除**——这正是
   「词根释义」覆盖率只有 {pct('g')} 的原因。

### 明确不包含

- ✗ 任何背单词 App（含墨墨背单词）的**释义、例句、助记、音标**
- ✗ 无 license 声明的第三方词根表
- ✗ 需要 CC BY-SA 传染的来源（会把整份数据变成同许可 + 强制署名 + 下游传染；
  覆盖率只多几个百分点，不划算。要补缺请自行接入并单独声明许可）

本仓库的数据文件只含 **MIT 来源 + 事实性信息**，因此可以整体按 MIT 分发。

---

## 与个人版的区别

| | 个人版（未开源） | 本仓库 |
|---|---|---|
| 释义 / 音标 | 背单词 App 导出 | engrā（MIT） |
| 助记 | 背单词 App 导出 | 只有词根拆解（engrā, MIT） |
| 例句 | 背单词 App 导出 | **不收录** |
| 词根拆解 | engrā | engrā（同源） |
| localStorage 键 | `cet6-*` | `cet6open-*`（**互不覆盖**） |

两份工具可以在同一个浏览器里同时使用，进度互不干扰。

---

## 从源码重建

```bash
python3 scripts/build_data.py      # 合成 data/data.js + data/coverage.json
python3 scripts/derive_tool.py     # 由个人版派生出 index.html（只读个人版，不改它）
python3 scripts/make_readme.py     # 按 coverage.json 重新生成本 README
```

`scripts/derive_tool.py` 里写死了派生纪律：第三方常量整行删除（不是隐藏）、
每处替换断言命中次数、派生后强制 grep 零残留、localStorage 键隔离。
改数据源之前请先读该脚本开头的注释。

---

## English summary

A single-file, offline, front-end vocabulary tool for the Chinese CET-6 exam:
triage marking, spaced repetition, random quick-scan, and an **auto-pronouncing
flashcard mode**. Progress is stored in browser localStorage; nothing is uploaded.

**Data provenance.** Headwords are facts (the official CET-6 syllabus).
Definitions, phonetics, root decomposition, root assignment and root glosses all
come from [eslsoft/engra](https://github.com/eslsoft/engra) under the **MIT
License** (see `third_party/engra/LICENSE.txt`). Tool code is MIT (see `LICENSE`).

**This repository deliberately contains no content from any commercial
vocabulary app** — no definitions, no example sentences, no mnemonics.

**Known limitations, stated plainly.** Coverage is {pct('m')} for definitions and
{pct('ph')} for phonetics; missing fields are left blank rather than filled from
sources we cannot license. Upstream states in its README that part of its root
data was crawled from public channels; we did not independently verify the
original source of every phonetic/definition, and we make no claim that this data
is free of all third-party rights. We additionally discarded {MR_DROPPED} root glosses
that came only from a project with no license declaration.

---

*README 由 `scripts/make_readme.py` 生成，数字取自 `data/coverage.json`。改数据后请重跑。*
"""

open(OUT, 'w', encoding='utf-8').write(txt)
print('README.md 落盘 %d 字节' % os.path.getsize(OUT))
print('  释义 %s  音标 %s  根义 %s' % (pct('m'), pct('ph'), pct('g')))
print('DONE_README')
