#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从个人版 HTML 派生出**开源版**工具。

派生纪律（改之前先读）：
  1. 个人版里所有第三方内容必须**物理删掉**，不是隐藏、不是留空：
       · `const EG   = {...}`  例句（第三方 App 导出）      → 整行删除
       · `const MNEM = {...}`  助记（第三方 App 导出）      → 整行删除
       · 例句展开/朗读的全部 UI 与事件                      → 整块删除
     理由：留着哪怕不渲染，代码里仍含第三方原文，仓库就是分发。
  2. 每处替换**断言命中次数**，多一处少一处都直接报错退出 —— 不靠肉眼。
  3. 派生完强制自检：全文件 grep 不得再出现 EG/MNEM/exspk/toggleEg 等标识符。
  4. 不改个人版本体。本脚本只读它。
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = '/Users/ll-player/Desktop/六级/六级词汇_词根版.html'
OUT = os.path.join(ROOT, 'index.html')

src = open(SRC, encoding='utf-8').read()
orig_len = len(src)
log = []


def cut(pattern, repl, times=1, flags=0, label=''):
    """按正则替换，并断言命中次数恰好是 times。"""
    global src
    n = len(re.findall(pattern, src, flags))
    if n != times:
        print('✗ [%s] 期望命中 %d 次，实为 %d 次 —— 中止' % (label, times, n))
        print('   模式:', pattern[:90])
        sys.exit(1)
    src = re.sub(pattern, repl, src, flags=flags)
    log.append('  ✓ %-28s 删/改 %d 处' % (label, times))


print('源文件 %s（%d 字节）—— 只读，不改' % (SRC, orig_len))

# ---------- 1. 数据块：DATA 换成开源数据，EG / MNEM 整行删 ----------
# 【为什么按行不按正则】这三个都是单行巨型常量（合计 ~1.9MB）。
# 用跨行正则 `\[.*?\]` 匹配 DATA 时，若词表文本里恰好有 `]`，
# 非贪婪会一路吃到后面的 `];`，把 EG/MNEM 行一起吞掉（首次实跑已实锤）。
# 单行按前缀定位，一次一行，不会跨界。
data_js = open(os.path.join(ROOT, 'data', 'data.js'), encoding='utf-8').read()
new_data = re.sub(r'^/\*.*?\*/\s*', '', data_js, flags=re.S).strip()
if not new_data.startswith('const DATA'):
    print('✗ data.js 结构不符，中止'); sys.exit(1)

lines = src.split('\n')


def replace_line(prefix, repl_lines, label):
    hits = [i for i, ln in enumerate(lines) if ln.startswith(prefix)]
    if len(hits) != 1:
        print('✗ [%s] 期望 %d 行以 %r 开头，实为 %d —— 中止' % (label, 1, prefix, len(hits)))
        sys.exit(1)
    i = hits[0]
    lines[i:i + 1] = repl_lines
    log.append('  ✓ %-28s 定位第 %d 行（原 %d 字节）' % (label, i + 1, len(lines[i]) if repl_lines == [''] else sum(len(x) for x in repl_lines)))


replace_line('const DATA = ', [new_data], 'DATA → 开源数据')
replace_line('const EG = ', [''], 'EG(例句)整行删除')
replace_line('const MNEM = ', [''], 'MNEM(助记)整行删除')
src = '\n'.join(lines)

# ---------- 2. mnOf 不再读 MNEM ----------
cut(r"function mnOf\(w, fx\)\{.*?\n\}\n",
    "function mnOf(w, fx){      // 开源版：助记只用词根拆解（engra, MIT），无第三方助记表\n"
    "  return fx ? {t: '词根', x: fx} : {t: '', x: ''};\n}\n",
    1, re.S, 'mnOf 去 MNEM')

# ---------- 3. build()：去「例」按钮 ----------
cut(r"\+\(EG\[d\.w\] \? '<b class=\"eg\" title=\"例句\">例</b>' : ''\)\+", '+', 1, 0, 'build 去「例」按钮')

# ---------- 4. 例句展开整块删（EG_FOLD/collapseEg/armEgTimer/toggleEg） ----------
cut(r"/\* -+ 例句展开 -+ \*/\nconst EG_FOLD = .*?\nfunction toggleEg\(i\)\{.*?\n\}\n",
    '', 1, re.S, '例句展开功能整块删除')

# ---------- 5. visible() 里跟例句行显隐的那行 ----------
cut(r"\n *if\(rows\[i\]\.egTr\) rows\[i\]\.egTr\.style\.display = v \? '' : 'none';.*\n", '\n', 1, 0, 'visible 去 egTr')

# ---------- 6. studyRender / rvRender 里的例句块 ----------
# 【坑】行尾用 `.*\n` 配 re.S 是贪婪的：会一路吃到文件最后一个换行，
#       第二处就再也匹配不到（首次实跑：期望 2 实得 1）。用 [^\n]*\n 锁住本行。
cut(r"\n *const e = EG\[r\.w\];\n *if\(e\) h \+= '<span class=\"x egx\">.*?</span></span>';[^\n]*\n",
    '\n', 2, re.S, '卡片去例句块(两处)')

# ---------- 7. 事件：exspk / toggleEg / 两个卡片例句🔊 ----------
cut(r"\n *const exspk = e\.target\.closest\('\.exspk'\);.*?if\(en\) speakSentence\(en\.textContent\);.*?\n *\}\n", '\n', 1, re.S, '表格行 exspk 处理')
cut(r"\n *if\(e\.target\.closest\('\.eg'\)\)\{ toggleEg\(i\); return; \}\n", '\n', 1, 0, '「例」点击处理')
cut(r"\ndocument\.getElementById\('rv-m'\)\.addEventListener\('click', e=>\{.*?\n\}\);\n", '\n', 1, re.S, 'rv-m 例句🔊 处理')
cut(r"\ndocument\.getElementById\('st-m'\)\.addEventListener\('click', e=>\{.*?\n\}\);\n", '\n', 1, re.S, 'st-m 例句🔊 处理')

# ---------- 8. speakSentence 及其注释 ----------
cut(r"/\* 例句朗读：.*?\nfunction speakSentence\(s\)\{.*?\n\}\n", '', 1, re.S, 'speakSentence 删除')

# ---------- 9. 死样式 ----------
cut(r"\.exspk\{[^}]*\}\n\.exspk:hover\{[^}]*\}\ntr\.ex \.exspk\{[^}]*\}\n\.stk \.mn \.x\.egx \.exspk\{[^}]*\}\n", '', 1, 0, 'exspk 死样式')
cut(r"\.stk \.mn \.x\.egx\{[^}]*\}\n\.stk \.mn \.x\.egx \.egz\{[^}]*\}\n", '', 1, 0, 'egx 死样式')

# ---------- 10. localStorage 键分命名空间 ----------
# 【护栏】开源版与个人版若在同一浏览器里打开，共用存储键会互相覆盖进度
#        （两份的词表并不完全相同，串了会把对方的标记写坏）。
#        改成 cet6open-*，物理隔离。
# 【踩坑 2026-11-28】第一版只列了 4 个键，漏了 'cet6-rev-v1'（快速复习队列，
#   是当天新加的功能引入的）→ 开源版与个人版的快速复习队列会互相覆盖。
#   教训：隔离清单要按「grep 全部 localStorage 字面键」生成，不能凭记忆列。
for old, new in (("'cet6-triage-v2'", "'cet6open-triage-v1'"),
                 ("'cet6-srs-v1'", "'cet6open-srs-v1'"),
                 ("'cet6-tts-v1'", "'cet6open-tts-v1'"),
                 ("'cet6-pos-v1'", "'cet6open-pos-v1'"),
                 ("'cet6-rev-v1'", "'cet6open-rev-v1'")):
    cut(re.escape(old), new, 1, 0, '存储键隔离 ' + old.strip("'"))

# ---------- 11. 标题改名，避免与个人版混淆 ----------
cut(r'<title>六级词汇 · 词根词缀版</title>',
    '<title>六级词汇 · 词根词缀版（开源数据版）</title>', 1, 0, '标题标注开源版')
cut(r'<h1>六级词汇 · 词根词缀版<small id="hsub"></small></h1>',
    '<h1>六级词汇 · 词根词缀版<small id="hsub"></small>'
    '<small style="font-size:12px;color:#9aa3ad;font-weight:400;margin-left:10px">开源数据版</small></h1>',
    1, 0, '页头标注开源版')

open(OUT, 'w', encoding='utf-8').write(src)

# ---------- 强制自检：第三方标识符必须零残留 ----------
# 只列**第三方内容**的标识符。mnOf 不在此列：它是本工具自己的函数，
# 派生时已改写成只读词根拆解、不再碰任何第三方助记表。
BANNED = ['MNEM', 'EG_FOLD', 'collapseEg', 'armEgTimer', 'toggleEg', 'speakSentence',
          'exspk', 'egx', 'egTr', 'egIdx', 'usex',
          'cet6-triage-v2', 'cet6-srs-v1', 'cet6-tts-v1', 'cet6-pos-v1', 'cet6-rev-v1']   # 旧存储键也不许剩
bad = []
for b in BANNED:
    # 只查非数据区（DATA 行除外），避免词表里恰好含这些字母组合
    hits = [i + 1 for i, ln in enumerate(src.split('\n'))
            if b in ln and not ln.lstrip().startswith('"t"') and not ln.lstrip().startswith('{"t"')]
    if hits:
        bad.append((b, hits[:5]))
# EG 是两个字母，单独严查（词表里可能有 eg 开头的词）
for i, ln in enumerate(src.split('\n')):
    if re.search(r'\bEG\b', ln) and not ln.lstrip().startswith(('{"t"', 'const DATA')):
        bad.append(('EG(独立词)', [i + 1]))

print()
for x in log:
    print(x)
print()
print('派生完成：%s' % OUT)
print('  %d 字节  （源 %d → %d，减少 %.1f%%）'
      % (os.path.getsize(OUT), orig_len, len(src), (1 - len(src) / orig_len) * 100))
if bad:
    print('\n✗ 第三方标识符仍有残留，未通过：')
    for b, h in bad:
        print('   %-16s 行 %s' % (b, h))
    sys.exit(1)
print('✓ 第三方标识符零残留（查了 %d 个）' % (len(BANNED) + 1))
print('DONE_DERIVE')
