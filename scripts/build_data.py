#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把开源可用的数据源合成前端用的 data.js。

【本脚本的许可纪律 —— 写死在这里，改数据源前先读这段】
  只允许进 data.js 的来源：
    · 词头（哪些词属六级大纲）—— 事实性信息，不受著作权保护
    · eslsoft/engra  —— MIT（LICENSE 原文在 third_party/engra/LICENSE.txt）
  **不允许**进 data.js 的来源：
    · 任何背单词 App 的释义/例句/助记（含墨墨背单词）
    · 无 license 声明的第三方词根表（本项目实测：Match-Root 无 license，
      其 456 条根义已在 data/root_gloss_engra.json 构建阶段剔除）
    · CC BY-SA 的来源（会把整份 data.js 变成同许可 + 强制署名 + 下游传染；
      覆盖率只多 ~3%，不划算。要补缺请另开 supplement 目录单独许可）

【为什么宁可留空也不补】
  本项目一贯口径：宁可空着，不给你错的、也不给你没权利给的。
  缺释义/缺音标的词如实留空，覆盖率表由本脚本生成、不手写。
"""
import csv, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, 'data')


def norm_ph(s):
    """engra 的音标用 ASCII 撇号标重音（ә'tend），规范化成真 IPA（əˈtend）。"""
    if not s:
        return ''
    s = str(s).strip().strip('"').strip('[]［］')
    s = s.replace('ә', 'ə').replace('ɡ', 'ɡ').replace('ʼ', "'")
    s = re.sub(r"(?<![A-Za-zəɑɔɛɪʊʌæɜɚ])'(?=[a-zəɑɔɛɪʊʌæɜɚ])", 'ˈ', s)   # 词首重音 'tendənsi
    s = re.sub(r"(?<=[a-zəɑɔɛɪʊʌæɜɚ])'(?=[a-zəɑɔɛɪʊʌæɜɚ])", 'ˈ', s)       # 词中重音 ə'tend
    return s.strip()


def norm_m(s):
    """释义：CSV 里是字面 \\n，换成空格（页面按单行渲染）。"""
    if not s:
        return ''
    s = str(s).replace('\\n', ' ').replace('\n', ' ')
    s = re.sub(r'\s+', ' ', s).strip()
    return s[:200]


def main():
    words = json.load(open(os.path.join(D, 'words.json'), encoding='utf-8'))['words']
    engr = json.load(open(os.path.join(D, 'engra_words.json'), encoding='utf-8'))
    rwords = json.load(open(os.path.join(D, 'engra_rootwords.json'), encoding='utf-8'))
    rgloss = json.load(open(os.path.join(D, 'root_gloss_engra.json'), encoding='utf-8'))

    # ---- 逐词装配 + 来源留痕 ----
    rows, prov = [], {'ph': 0, 'm': 0, 'x': 0, 'g': 0, 'r': 0, 'none': 0}
    fam = {}
    for w in words:
        e = engr.get(w.lower()) or {}
        rw = rwords.get(w.lower()) or {}
        ph = norm_ph(e.get('ph', '') or (rw.get('ph') or [''])[0])
        m = norm_m(e.get('m', '') or (rw.get('m') or [''])[0])
        x = norm_m(''.join(rw.get('mn') or [])) or ''
        root = (e.get('r', '') or '').strip().split(',')[0].strip().lower()
        if not root:
            root = (rw.get('root') or [''])[0].strip().lower()
        g = rgloss.get(root, '') if root else ''
        if ph: prov['ph'] += 1
        if m: prov['m'] += 1
        if x: prov['x'] += 1
        if root: prov['r'] += 1
        if g: prov['g'] += 1
        if not (ph or m or x or root): prov['none'] += 1
        rows.append({'t': 'w', 'w': w, 'ph': ph, 'm': m, 'x': x, 'r': root, 'g': g})
        if root:
            fam.setdefault(root, []).append(w)

    # ---- 按词根家族排（有家族的在前，无根的在后），保持工具原有的树状观感 ----
    by_word = {r['w']: r for r in rows}
    ordered = []
    for rk in sorted(fam, key=lambda k: (-len(fam[k]), k)):
        ordered.append({'t': 'h', 'k': rk, 'g': rgloss.get(rk, ''), 'n': len(fam[rk])})
        for w in fam[rk]:
            ordered.append(by_word[w])
    rest = [r for r in rows if not r['r']]
    if rest:
        ordered.append({'t': 'h', 'k': '', 'g': '无词根（靠死记）', 'n': len(rest), 'plain': 1})
        ordered.extend(rest)

    n = len(words)
    for r in ordered:
        if r.get('t') == 'w':
            r['s'] = 'f' if r['r'] else 'n'
    out = os.path.join(D, 'data.js')
    with open(out, 'w', encoding='utf-8') as f:
        f.write('/* 本文件由 scripts/build_data.py 生成 —— 勿手改。\n')
        f.write('   数据来源：eslsoft/engra (MIT) + 六级大纲词头（事实性信息）。\n')
        f.write('   不含任何背单词 App 的内容。许可与来源明细见 README.md「数据来源与许可」。*/\n')
        f.write('const DATA = ')
        json.dump(ordered, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')

    cov = {k: (v / n * 100) for k, v in prov.items()}
    rep = {
        'total_words': n,
        'families': len(fam),
        'no_root': len(rest),
        'coverage_pct': {k: round(v, 1) for k, v in cov.items()},
        'coverage_cnt': prov,
        'bytes': os.path.getsize(out),
    }
    json.dump(rep, open(os.path.join(ROOT, 'data', 'coverage.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('data.js  落盘 %d 字节' % rep['bytes'])
    print('词 %d  词根家族 %d  无根 %d' % (n, len(fam), len(rest)))
    print('覆盖率（分母 %d）:' % n)
    for k, lab in (('m', '释义'), ('ph', '音标'), ('r', '词根'), ('g', '根义'), ('x', '拆解')):
        print('   %-4s %-6d = %.1f%%' % (lab, prov[k], cov[k]))
    print('   全空的词 %d = %.1f%%' % (prov['none'], cov['none']))
    print('DONE_BUILD')


if __name__ == '__main__':
    main()
