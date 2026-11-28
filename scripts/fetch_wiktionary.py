#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 Wiktionary 抓开源词库数据（en + zh 两个维基词典）。

只取**来源可考、许可明确**的内容：
  - zh.wiktionary.org : CC BY-SA 4.0 —— 简体中文释义、IPA、中英例句
  - en.wiktionary.org : CC BY-SA 4.0 —— 真 IPA、普通话义项翻译
上游数据一律不碰 墨墨背单词 的释义/例句/助记。

设计要点
  1. **可续跑**：结果按批落盘 + 全量合并，中断后重跑只补缺。
  2. **取数器自检**：开工前用已知词验证解析器，解析不出就**直接失败**，
     不带病跑 5308 个词（本项目已踩过 4 次「坏解析器给出漂亮 0%」）。
  3. **留痕**：每个词记录它从哪个源拿到什么，README 的覆盖率表由此生成，
     不手写数字。
"""
import json, os, re, subprocess, sys, time, urllib.parse

PROXY = ['curl', '-s', '-m', '60']
PROXY_ARGS = ['-x', 'http://127.0.0.1:7897'] if os.environ.get('USE_PROXY') == '1' else []
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw')
os.makedirs(RAW, exist_ok=True)


def api(host, titles):
    q = {'action': 'query', 'prop': 'revisions', 'rvslots': 'main',
         'rvprop': 'content', 'format': 'json', 'formatversion': '2',
         'titles': '|'.join(titles)}
    url = 'https://%s/w/api.php?%s' % (host, urllib.parse.urlencode(q))
    r = subprocess.run(PROXY + PROXY_ARGS + [url], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError('curl rc=%s' % r.returncode)
    return json.loads(r.stdout)


def clean(s):
    s = re.sub(r'\{\{usex\|en\|[^}]*\}\}', '', s)
    s = re.sub(r'\{\{[^}]*\}\}', ' ', s)
    s = re.sub(r"\[\[([^\]|]*\|)?([^\]]*)\]\]", r'\2', s)
    s = re.sub(r"'''?", '', s)
    s = re.sub(r'<[^>]+>', '', s)
    s = re.sub(r'-\{[^}]*\}-', '', s)          # 繁简转换标记 -{正體：…}-
    return re.sub(r'\s+', ' ', s).strip()


def is_cjk(s):
    return bool(re.search(r'[一-鿿]', s))


# ---------- zh.wiktionary：简体中文释义 + IPA ----------
ZH_POS = {'名词', '动词', '及物动词', '不及物动词', '形容词', '副词', '代词',
          '数词', '量词', '介词', '连词', '助词', '叹词', '感叹词', '前缀',
          '后缀', '缩写', '专有名词', '名詞', '動詞', '形容詞', '副詞',
          '代名詞', '數詞', '量詞', '介詞', '連詞', '助詞', '感嘆詞'}


def parse_zh(wt):
    if not wt:
        return [], []
    ipa = re.findall(r'\{\{IPA1\|([^}|]+)\}\}', wt)
    if not ipa:
        ipa = re.findall(r'\{\{IPA\|en\|(/[^\|}]+/)', wt)
    m = re.search(r'^==\s*(?:英语|英語|英语)\s*==\s*$', wt, re.M)
    seg = wt[m.start():] if m else wt
    if m:
        nxt = re.search(r'^==\s*[^=\n]+\s*==\s*$', wt[m.end():], re.M)
        if nxt:
            seg = wt[m.start():m.end() + nxt.start()]
    defs, cur = [], ''
    for ln in seg.split('\n'):
        t = ln.strip()
        h = re.match(r'^===(.+?)===\s*$', t)
        if h:
            name = clean(h.group(1))
            cur = name if name in ZH_POS else ''
            continue
        if t.startswith('#') and not t.startswith('#:') and not t.startswith('#*'):
            c = clean(t.lstrip('#'))
            if c and is_cjk(c):
                defs.append([cur, c[:220]])
    return ipa, defs


# ---------- en.wiktionary：真 IPA + 普通话义项翻译 ----------
def parse_en(wt):
    if not wt:
        return [], []
    ipa = re.findall(r'\{\{IPA\|en\|(/[^\|}]+/)', wt)
    senses = []
    for sense, body in re.findall(
            r'\{\{trans-top\|([^}]*)\}\}(.*?)\{\{trans-bottom\}\}', wt, re.S):
        m = re.search(r'\*\s*Chinese:\s*\n\*:\s*Mandarin:\s*(.+)', body)
        if not m:
            continue
        terms = re.findall(r'\{\{t\+?\|cmn\|([^}|]+)', m.group(1))
        terms = [clean(t) for t in terms if clean(t)]
        if terms:
            senses.append([clean(sense)[:160], terms[:6]])
    return ipa, senses


def run(host, parser, words, out_name, label):
    out = {}
    path = os.path.join(RAW, out_name)
    if os.path.exists(path):
        try:
            out = json.load(open(path, encoding='utf-8'))
        except Exception:
            out = {}
    todo = [w for w in words if w not in out]
    print('[%s] 总 %d 词，已有 %d，待抓 %d' % (label, len(words), len(out), len(todo)))
    done = 0
    for i in range(0, len(todo), 25):
        batch = todo[i:i + 25]
        try:
            d = api(host, batch)
        except Exception as e:
            print('  批次 %d 失败：%s（跳过，可续跑）' % (i, e))
            continue
        for p in d.get('query', {}).get('pages', []):
            if 'missing' in p:
                out[p.get('title', '')] = {'_missing': 1}
                continue
            wt = (p.get('revisions') or [{}])[0].get('slots', {}).get('main', {}).get('content', '')
            try:
                out[p['title']] = parser(wt)
            except Exception as e:
                out[p['title']] = {'_err': str(e)[:120]}
        done += len(batch)
        if done % 250 < 25:
            json.dump(out, open(path, 'w', encoding='utf-8'), ensure_ascii=False)
            print('  [%s] 进度 %d/%d' % (label, done, len(todo)))
        time.sleep(0.25)
    json.dump(out, open(path, 'w', encoding='utf-8'), ensure_ascii=False)
    print('[%s] 完成，落盘 %s（%d 条）' % (label, out_name, len(out)))


def self_check():
    """已知样本证伪解析器：abandon 必须解析出中文释义，否则拒绝开工。"""
    d = api('zh.wiktionary.org', ['abandon'])
    wt = d['query']['pages'][0]['revisions'][0]['slots']['main']['content']
    ipa, defs = parse_zh(wt)
    assert ipa, 'zh 解析器没抓到 abandon 的 IPA —— 解析器坏，拒绝开工'
    assert len(defs) >= 2, 'zh 解析器只抓到 %d 条 abandon 释义 —— 解析器坏，拒绝开工' % len(defs)
    assert any(is_cjk(x[1]) for x in defs), 'zh 释义里没有中文 —— 解析器坏'
    d = api('en.wiktionary.org', ['abandon'])
    wt = d['query']['pages'][0]['revisions'][0]['slots']['main']['content']
    ipa2, senses = parse_en(wt)
    assert ipa2, 'en 解析器没抓到 IPA —— 解析器坏，拒绝开工'
    assert len(senses) >= 1, 'en 解析器没抓到普通话义项 —— 解析器坏，拒绝开工'
    print('✓ 解析器自检通过：abandon zh 释义 %d 条 / IPA %s / en 普通话义项 %d 组'
          % (len(defs), ipa[:1], len(senses)))


if __name__ == '__main__':
    words = json.load(open(os.path.join(ROOT, 'data', 'words.json'), encoding='utf-8'))['words']
    self_check()
    run('zh.wiktionary.org', parse_zh, words, 'wikt_zh.json', 'zh.wikt')
    run('en.wiktionary.org', parse_en, words, 'wikt_en.json', 'en.wikt')
    print('DONE_FETCH')
