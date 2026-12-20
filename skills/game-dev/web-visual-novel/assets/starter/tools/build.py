"""웹 비주얼 노벨 빌드: 대본(script/s??.txt) + 설정(game.json) + 번역(i18n/strings.json) → index.html, i18n/<언어>.js

  python3 tools/build.py            # 빌드. 빠진 그림·소리, 빠진 번역은 경고만
  python3 tools/build.py --strict   # 출시용. 경고가 하나라도 있으면 실패(종료 코드 1)

하는 일
  1. 대본을 게임 데이터 S로 바꾸며 문법을 검사합니다 (문법: 아래 GRAMMAR, README.md).
  2. 대본이 장면·인물·효과음·엔딩을 설정과 맞게 쓰는지 검사합니다.
  3. 번역할 문장을 모아 i18n/strings.json 을 고칩니다. 새 문장은 빈 칸으로 더하고, 안 쓰는 문장은
     i18n/unused.json 으로 옮깁니다. 번역은 '종류 + 화자 + 원문'으로 찾으므로 대본 순서가 바뀌어도 이어집니다.
  4. 필요한 그림·소리 목록을 build/assets.json 에 쓰고, 없는 파일을 알려 줍니다 (tools/placeholders.py 가 이 목록을 씁니다).
  5. tools/engine.html 에 데이터를 넣어 index.html 을 만들고, 원문이 아닌 언어마다 i18n/<언어>.js 를 만듭니다.
  6. node 가 있으면 스크립트 문법을 검사합니다.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

GRAMMAR = """
  @장면키 [~효과]        장면 전환 (효과: rain drizzle sleet storm snow petal leaf motes firefly star confetti none)
  @=변형 / @=            같은 장면의 표정 바뀐 그림 bg_장면_변형.jpg (카메라 이어받음) / 원래 그림으로
  @+컷 / @+              같은 장면의 다른 컷 bg_장면_컷.jpg (새 카메라) / 원래 그림으로
  #ch 아무숫자 제목       장 시작 (번호는 자동)
  N: 내레이션 [!효과음]   인물[표정]: 대사 [!효과음]
  ? 질문 / > 문구 | 점수 | 플래그+1 / (두 칸 들여쓰기) 응답 줄
  ?? 마음 높을 때 줄 / ?: 낮을 때 줄 (내레이션)
  ?if 조건 / ?else / ?end      :라벨 / -> 라벨 / ?go 조건 -> 라벨 / $ 플래그=1
  #end 엔딩ID
"""
ACTS = {'battle', 'title'}   # 멈추는 연출: %battle 전투id, %title 큰 글씨 | 작은 글씨
EXPR = ['n', 's', 'l', 'sad', 'cry', 'sur', 'ang', 'emb', 'wor', 'tsm', 'ser', 'tir', 'pout', 'smk', 'thk', 'pan']
FX = {'rain', 'drizzle', 'sleet', 'storm', 'snow', 'petal', 'leaf', 'motes', 'firefly', 'star', 'confetti', 'none'}
LANG_NAMES = {'ko': '한국어', 'en': 'English', 'ja': '日本語', 'zh': '中文', 'es': 'Español', 'fr': 'Français', 'de': 'Deutsch', 'pt': 'Português'}

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
TOOLS = os.path.join(ROOT, 'tools')
BUILD = os.path.join(ROOT, 'build')


class ScriptError(Exception):
    pass


def fail(where, msg):
    raise ScriptError('%s: %s' % (where, msg))


# ---------------------------------------------------------------- 1. 대본 → S
def parse_line(t, where):
    t = t.strip()
    sfx = ''
    m = re.search(r'\s!(\w+)$', t)
    if m:
        sfx, t = m.group(1), t[:m.start()]
    if t.startswith('N: '):
        return ['', t[3:], sfx, '']
    m = re.match(r'^([^:\[]{1,16})(?:\[(\w+)\])?: (.*)$', t)
    if not m:
        fail(where, '알 수 없는 줄입니다. "N: 내레이션" 또는 "인물[표정]: 대사" 형식이어야 합니다: ' + t)
    who, ex, txt = m.group(1), m.group(2) or '', m.group(3)
    if ex and ex not in EXPR:
        fail(where, '모르는 표정 [%s]. 쓸 수 있는 표정: %s' % (ex, ' '.join(EXPR)))
    return [who, txt, sfx, ex]


def parse_flags(s, where):
    out = []
    for tok in s.split():
        m = re.match(r'^(\w+)([+=-])(\d+)$', tok)
        if not m:
            fail(where, '플래그는 이름+1, 이름-1, 이름=1 형식입니다: ' + tok)
        out.append([m.group(1), m.group(2), int(m.group(3))])
    return out


def parse_cond(s, where):
    terms = s.split()
    if not terms:
        fail(where, '조건이 비었습니다')
    for t in terms:
        if not re.match(r'^!?\w+((>=|<=|==|>|<)\d+)?$', t):
            fail(where, '조건은 이름, !이름, 이름>=2 같은 형식입니다: ' + t)
    return terms


def parse_bg(raw):
    parts = raw.strip()[1:].split()
    node = {'bg': parts[0]}
    if len(parts) > 1 and parts[1].startswith('~'):
        node['fx'] = parts[1][1:]
    return node


def parse_script(files, label_fmt, labels_list=None):
    S, labels, gotos = [], {}, []
    cur = opt = iff = blk = None
    chn = 0
    for f in files:
        name = os.path.relpath(f, ROOT)
        for ln, raw in enumerate(open(f, encoding='utf-8'), 1):
            where = '%s:%d' % (name, ln)
            raw = raw.rstrip('\n').rstrip('\r')
            if not raw.strip() or raw.lstrip().startswith('//'):
                continue
            if raw.startswith('  ') and opt is not None:
                r = raw.strip()
                if r.startswith(('@=', '@+')):
                    fail(where, '@= @+ 는 선택지 응답 안에서 쓸 수 없습니다')
                if r.startswith('@'):
                    opt['r'].append(dict(parse_bg(r), _at=where))
                else:
                    opt['r'].append(parse_line(r, where) + [where])
                continue
            if raw.startswith('> '):
                if cur is None:
                    fail(where, '선택지(>)는 질문(?) 바로 아래에 둡니다')
                parts = [p.strip() for p in raw[2:].split(' | ')]
                if len(parts) < 2 or not re.match(r'^-?\d+$', parts[1]):
                    fail(where, '선택지는 "> 문구 | 점수 [| 플래그]" 형식입니다')
                o = {'t': parts[0], 'd': int(parts[1]), 'r': [], '_at': where}
                if len(parts) > 2 and parts[2]:
                    o['f'] = parse_flags(parts[2], where)
                opt = o
                cur['c'].append(o)
                continue
            cur = opt = None
            if blk is not None:
                if raw == '?else':
                    blk['_side'] = 'b'
                    continue
                if raw == '?end':
                    blk.pop('_side')
                    S.append(blk)
                    blk = None
                    continue
                if raw.startswith(('?', '#', ':', '->', '$', '>', '%')):
                    fail(where, '?if 블록 안에는 대사·내레이션·장면 전환만 둡니다 (연출 %% 도 밖에 둡니다)')
                if raw.startswith(('@=', '@+')):
                    fail(where, '@= @+ 는 ?if 블록 안에서 쓸 수 없습니다')
                if raw.startswith('@'):
                    blk[blk['_side']].append(dict(parse_bg(raw), _at=where))
                else:
                    blk[blk['_side']].append(parse_line(raw, where) + [where])
                continue
            if raw.startswith('%'):
                m = re.match(r'^%(\w+)(?:\s+(.*))?$', raw.strip())
                if not m:
                    fail(where, '연출은 "%이름 인자" 형식입니다')
                node = {'act': m.group(1), '_at': where}
                arg = (m.group(2) or '').strip()
                if ' | ' in arg:
                    node['a'], node['b'] = [x.strip() for x in arg.split(' | ', 1)]
                elif arg:
                    node['a'] = arg
                S.append(node)
                continue
            if raw.startswith('@='):
                if not re.match(r'^@=\w*$', raw.strip()):
                    fail(where, '@=변형 이름은 영문·숫자·밑줄만')
                S.append({'v': raw.strip()[2:], '_at': where})
                continue
            if raw.startswith('@+'):
                if not re.match(r'^@\+\w*$', raw.strip()):
                    fail(where, '@+컷 이름은 영문·숫자·밑줄만')
                S.append({'v': raw.strip()[2:], 'cut': 1, '_at': where})
                continue
            if raw.startswith('@'):
                S.append(dict(parse_bg(raw), _at=where))
                continue
            if raw.startswith('#ch '):
                bits = raw.split(' ', 2)
                if len(bits) < 3:
                    fail(where, '"#ch 번호 제목" 형식입니다')
                chn += 1
                S.append({'ch': chn, 't': (labels_list[chn - 1] if labels_list and chn <= len(labels_list) else label_fmt.replace('{n}', str(chn))) + '  ' + bits[2].strip(), '_title': bits[2].strip(), '_at': where})
                continue
            if raw == '#end' or raw.startswith('#end '):
                S.append({'end': raw[5:].strip() or 'A', '_at': where})
                continue
            if raw.startswith(':'):
                k = raw[1:].strip()
                if k in labels:
                    fail(where, '라벨이 두 번 나옵니다: ' + k)
                labels[k] = len(S)
                S.append({'lb': k})
                continue
            if raw.startswith('->'):
                k = raw[2:].strip()
                gotos.append((k, where))
                S.append({'go': k})
                continue
            if raw.startswith('?go '):
                if '->' not in raw:
                    fail(where, '"?go 조건 -> 라벨" 형식입니다')
                c, k = raw[4:].split('->', 1)
                k = k.strip()
                gotos.append((k, where))
                S.append({'go': k, 'if': parse_cond(c, where)})
                continue
            if raw.startswith('?if '):
                blk = {'cnd': parse_cond(raw[4:], where), 'a': [], 'b': [], '_side': 'a', '_at': where}
                continue
            if raw.startswith('$ '):
                S.append({'set': parse_flags(raw[2:], where)})
                continue
            if raw == '?' or raw.startswith('? '):
                cur = {'c': [], '_at': where}
                if raw.startswith('? '):
                    cur['q'] = raw[2:].strip()
                S.append(cur)
                continue
            if raw.startswith('?? '):
                iff = {'iff': [parse_line('N: ' + raw[3:], where) + [where]], '_at': where}
                S.append(iff)
                continue
            if raw.startswith('?: '):
                if iff is None or len(iff['iff']) != 1:
                    fail(where, '?: 는 ?? 바로 다음 줄에 둡니다')
                iff['iff'].append(parse_line('N: ' + raw[3:], where) + [where])
                continue
            S.append(parse_line(raw, where) + [where])
    if blk is not None:
        fail(blk['_at'], '?if 를 닫는 ?end 가 없습니다')
    for k, where in gotos:
        if k not in labels:
            fail(where, '없는 라벨로 갑니다: ' + k)
    for n in S:
        if isinstance(n, dict) and 'iff' in n and len(n['iff']) != 2:
            fail(n['_at'], '?? 다음 줄에 ?: 가 있어야 합니다')
        if isinstance(n, dict) and 'c' in n:
            if not 2 <= len(n['c']) <= 4:
                fail(n['_at'], '선택지는 2~4개여야 합니다')
            for o in n['c']:
                if not o['r']:
                    fail(o['_at'], '선택지마다 응답 줄이 한 줄 이상 있어야 합니다')
    return S


def walk(seq, fn):
    """대본 노드를 엔진과 같은 순서로 훑습니다."""
    for n in seq:
        fn(n)
        if isinstance(n, dict):
            for o in n.get('c') or []:
                walk(o['r'], fn)
            if 'cnd' in n:
                walk(n['a'], fn)
                walk(n['b'], fn)
            if 'iff' in n:
                walk(n['iff'], fn)


def clean(n):
    """빌드용 표식(_at 등)을 떼고 엔진 형식으로 줄입니다."""
    if isinstance(n, list):
        n = n[:4]
        n[3] = n[3] or ''
        while n and n[-1] == '':
            n = n[:-1]
        return n
    out = {k: v for k, v in n.items() if not k.startswith('_')}
    if 'c' in out:
        out['c'] = [dict({'t': o['t'], 'd': o['d'], 'r': [clean(x) for x in o['r']]}, **({'f': o['f']} if o.get('f') else {})) for o in n['c']]
    if 'cnd' in out:
        out['a'] = [clean(x) for x in n['a']]
        out['b'] = [clean(x) for x in n['b']]
    if 'iff' in out:
        out['iff'] = [clean(x) for x in n['iff']]
    return out


# ---------------------------------------------------------------- 2. 번역 문장
def refs(S):
    """엔진의 REFS 순서: 대사 줄, 장 제목, 질문, 선택지 문구."""
    out = []

    def one(seq):
        for n in seq:
            if isinstance(n, list):
                out.append(('line', n[0], n[1], n[4] if len(n) > 4 else '', n))
                continue
            if not isinstance(n, dict):
                continue
            if n.get('act') == 'title' and n.get('b'):
                out.append(('act', '', n['b'], n.get('_at', ''), n))
            if 'ch' in n and 't' in n:
                out.append(('ch', '', n['_title'], n.get('_at', ''), n))
            if 'c' in n:
                if 'q' in n:
                    out.append(('q', '', n['q'], n.get('_at', ''), n))
                for o in n['c']:
                    out.append(('opt', '', o['t'], o.get('_at', ''), o))
                    one(o['r'])
            if 'cnd' in n:
                one(n['a'])
                one(n['b'])
            if 'iff' in n:
                one(n['iff'])
    one(S)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--strict', action='store_true', help='경고가 있으면 실패 (출시용)')
    a = ap.parse_args()

    G = json.load(open(os.path.join(ROOT, 'game.json'), encoding='utf-8'))
    BASE = json.load(open(os.path.join(TOOLS, 'ui_base.json'), encoding='utf-8'))
    LANGS = G['langs']
    SRC = LANGS[0]
    OTHERS = LANGS[1:]
    warns = []

    def warn(msg):
        warns.append(msg)
        print('경고:', msg)

    files = sorted(glob.glob(os.path.join(ROOT, 'script', 's[0-9]*.txt')))
    if not files:
        sys.exit('script/s10.txt 처럼 대본 파일이 있어야 합니다')
    try:
        S = parse_script(files, G['chapter_label'][SRC], (G.get('chapter_labels') or {}).get(SRC))
    except ScriptError as e:
        sys.exit('대본 오류 ' + str(e))

    # ---- 설정과 맞는지
    scenes, chars = G['scenes'], G.get('characters', {})
    endings, sfxs, bgms = G['endings'], G.get('sfx', {}), G.get('bgm', {})
    book = G.get('book_speaker') or ''
    problems = []
    variants = {k: set() for k in scenes}
    used_faces = set()
    speakers = set()
    state = {'bg': None, 'ch': 1}

    def face_set(who, ch):
        lst = chars.get(who, {}).get('faces') or []
        for f in lst:
            if ch <= f.get('until', 10 ** 6):
                return f['set']
        return lst[-1]['set'] if lst else None

    def check(n):
        if isinstance(n, list):
            who, at = n[0], n[4] if len(n) > 4 else ''
            if who and who != book:
                speakers.add(who)
                fs = face_set(who, state['ch'])
                if fs:
                    used_faces.add((fs, n[3] or 'n'))
            if n[2] and n[2] not in sfxs:
                problems.append('%s: 효과음 !%s 이 game.json sfx 에 없습니다' % (at, n[2]))
            return
        at = n.get('_at', '')
        if 'ch' in n and 't' in n:
            state['ch'] = n['ch']
        if 'bg' in n:
            if n['bg'] not in scenes:
                problems.append('%s: 장면 @%s 이 game.json scenes 에 없습니다' % (at, n['bg']))
            else:
                state['bg'] = n['bg']
            if n.get('fx') and n['fx'] not in FX:
                problems.append('%s: 모르는 효과 ~%s' % (at, n['fx']))
        if 'v' in n and n['v']:
            if not state['bg']:
                problems.append('%s: @= @+ 앞에 장면(@장면키)이 먼저 나와야 합니다' % at)
            elif state['bg'] in variants:
                variants[state['bg']].add(n['v'])
        if 'act' in n:
            if n['act'] not in ACTS:
                problems.append('%s: 모르는 연출 %%%s (있는 것: %s)' % (at, n['act'], ' '.join(sorted(ACTS))))
            elif n['act'] == 'battle' and n.get('a') not in G.get('battles', {}):
                problems.append('%s: 전투 %s 가 game.json battles 에 없습니다' % (at, n.get('a')))
            elif n['act'] == 'title' and not n.get('a'):
                problems.append('%s: %%title 큰 글씨 | 작은 글씨' % at)
        if 'end' in n and n['end'] not in endings:
            problems.append('%s: 엔딩 %s 이 game.json endings 에 없습니다' % (at, n['end']))
    walk(S, check)
    if not any(isinstance(n, dict) and 'end' in n for n in S):
        problems.append('대본에 #end 가 하나도 없습니다')
    P = G.get('protagonist')
    if P and P not in chars:
        problems.append('protagonist %s 가 characters 에 없습니다' % P)
    for k, e in endings.items():
        if e['img'] not in scenes:
            problems.append('엔딩 %s 의 img %s 가 scenes 에 없습니다' % (k, e['img']))
        if e.get('bgm') and e['bgm'] not in bgms:
            problems.append('엔딩 %s 의 bgm %s 가 bgm 에 없습니다' % (k, e['bgm']))
    for k, sc in scenes.items():
        if sc.get('bgm') and sc['bgm'] not in bgms:
            problems.append('장면 %s 의 bgm %s 가 bgm 에 없습니다' % (k, sc['bgm']))
        if sc.get('sfx') and sc['sfx'] not in sfxs:
            problems.append('장면 %s 의 sfx %s 가 sfx 에 없습니다' % (k, sc['sfx']))
    if G['cover'] not in scenes:
        problems.append('cover %s 가 scenes 에 없습니다' % G['cover'])
    if G['default_bgm'] not in bgms:
        problems.append('default_bgm %s 가 bgm 에 없습니다' % G['default_bgm'])
    for need in ('choice', 'chapter'):
        if need not in sfxs:
            warn('sfx 에 %s 가 없습니다 (선택지·장 시작 소리)' % need)
    for w in sorted(speakers - set(chars)):
        warn('화자 "%s" 의 이름 번역이 characters 에 없습니다' % w)
    if problems:
        sys.exit('설정 오류\n  ' + '\n  '.join(problems))

    # ---- 화면 문구
    UI = {}
    for l in LANGS:
        UI[l] = dict(BASE.get(l) or BASE['en'])
        for k, v in G.get('ui', {}).items():
            if l in v:
                UI[l][k] = v[l]
        for k in ('title', 'tagline'):
            if not UI[l].get(k):
                warn('ui.%s.%s 가 비었습니다' % (k, l))

    # ---- 번역
    i18n_dir = os.path.join(ROOT, 'i18n')
    os.makedirs(i18n_dir, exist_ok=True)
    sp = os.path.join(i18n_dir, 'strings.json')
    old = json.load(open(sp, encoding='utf-8')) if os.path.exists(sp) else []
    table = {(e['kind'], e.get('who', ''), e[SRC]): e for e in old}
    R = refs(S)
    entries, seen = [], set()
    for kind, who, text, at, _ in R:
        key = (kind, who, text)
        if key in seen:
            continue
        seen.add(key)
        e = table.get(key) or {'kind': kind, 'who': who, SRC: text}
        keep = {k: v for k, v in e.items() if k not in ('kind', 'who', 'at', SRC)}   # langs 에서 잠시 뺀 언어의 번역도 지우지 않음
        e = {'kind': kind, 'who': who, 'at': os.path.basename(at.split(':')[0]) + ':' + at.split(':')[-1] if at else '', SRC: text,
             **keep, **{l: e.get(l, '') for l in OTHERS}}
        entries.append(e)
    unused = [e for k, e in table.items() if k not in seen]
    json.dump(entries, open(sp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    up = os.path.join(i18n_dir, 'unused.json')
    if unused:
        prev = json.load(open(up, encoding='utf-8')) if os.path.exists(up) else []
        keys = {(e['kind'], e.get('who', ''), e[SRC]) for e in prev}
        prev += [e for e in unused if (e['kind'], e.get('who', ''), e[SRC]) not in keys]
        json.dump(prev, open(up, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('대본에서 빠진 문장 %d개를 i18n/unused.json 으로 옮겼습니다' % len(unused))
    tr = {(e['kind'], e['who'], e[SRC]): e for e in entries}
    arrays = {}
    for l in OTHERS:
        arr, missing, bad = [], 0, []
        for kind, who, text, at, node in R:
            t = tr[(kind, who, text)].get(l) or ''
            if not t:
                missing += 1
                t = text
            elif kind == 'line':
                if who == P and re.match(r'^\(.*\)$', text) and not re.match(r'^\(.*\)$', t):
                    bad.append('%s 속마음 괄호가 빠짐: %s' % (at, t))
                for tag in ('smsTag', 'replyTag'):
                    if text.startswith(UI[SRC][tag]) and not t.startswith(UI[l][tag]):
                        bad.append('%s 번역이 "%s"로 시작해야 합니다: %s' % (at, UI[l][tag], t))
            if kind == 'ch':
                ll = (G.get('chapter_labels') or {}).get(l)
                t = (ll[node['ch'] - 1] if ll and node['ch'] <= len(ll) else G['chapter_label'][l].replace('{n}', str(node['ch']))) + '  ' + t
            arr.append(t)
        arrays[l] = arr
        if missing:
            warn('%s 번역이 빈 문장 %d개 (i18n/strings.json 의 "%s" 칸). 원문으로 대신 보입니다' % (l, missing, l))
        for b in bad:
            warn('%s %s' % (l, b))

    # ---- 그림·소리
    S_clean = [clean(n) for n in S]
    assets = []

    def need(path, kind, **meta):
        assets.append(dict(path=path, kind=kind, **meta))
    for k, sc in scenes.items():
        nm = sc['name'].get(SRC, k)
        need('images/anim/bg_%s.jpg' % k, 'scene', key=k, name=nm)
        for v in sorted(variants[k]):
            need('images/anim/bg_%s_%s.jpg' % (k, v), 'scene', key=k + '_' + v, name=nm)
    faces = set(used_faces)
    if P and chars.get(P, {}).get('faces'):
        for f in chars[P]['faces']:
            faces.add((f['set'], 'n'))
    for c in G.get('cast', []):
        faces.add((c['set'], 'l'))
        faces.add((c['set'], 'sad'))
    for fs, ex in sorted(faces):
        need('images/anim/face_%s_%s.webp' % (fs, ex), 'face', set=fs, expr=ex)
    SPR = {w: c['sprite'] for w, c in chars.items() if c.get('sprite')}
    for w, sp in SPR.items():
        for ex in sp['ex']:
            need('images/ch/%s_%s.webp' % (sp['set'], ex), 'sprite', set=sp['set'], expr=ex)
        if sp.get('blink'):
            need('images/ch/%s_blink.webp' % sp['set'], 'sprite', set=sp['set'], expr='blink')
            for ex in sp.get('bex', []):
                if ex not in sp['ex']:
                    sys.exit('설정 오류\n  %s 의 bex 에 ex 에 없는 표정 %s' % (w, ex))
                need('images/ch/%s_%s_blink.webp' % (sp['set'], ex), 'sprite', set=sp['set'], expr=ex + '_blink')
        if sp.get('mex') and not (G.get('stage_meta', {}).get(sp['set'], {}) or {}).get('mouth'):
            sys.exit('설정 오류\n  %s 의 mex(입 벌린 그림)가 있는데 stage_meta.%s.mouth(입 상자)가 없습니다' % (w, sp['set']))
        for ex in sp.get('hex', []):
            if ex not in sp['ex']:
                sys.exit('설정 오류\n  %s 의 hex 에 ex 에 없는 표정 %s' % (w, ex))
            need('images/ch/%s_%s_happy.webp' % (sp['set'], ex), 'sprite', set=sp['set'], expr=ex + '_happy')
        if sp.get('hw'):   # 머리카락 지도(흰색 = 머리카락)
            need('images/ch/%s_hw.webp' % sp['set'], 'sprite', set=sp['set'], expr='hw')
        if sp.get('layers'):
            for part in ('back', 'face', 'hair'):
                need('images/ch/%s_%s.webp' % (sp['set'], part), 'sprite', set=sp['set'], expr=part)
        for ex in sp.get('mex', []):
            if ex not in sp['ex']:
                sys.exit('설정 오류\n  %s 의 mex 에 ex 에 없는 표정 %s' % (w, ex))
            need('images/ch/%s_%s_o.webp' % (sp['set'], ex), 'sprite', set=sp['set'], expr=ex + '_o')
    for bid, b in G.get('battles', {}).items():
        if b['arena'] not in scenes:
            sys.exit('설정 오류\n  전투 %s 의 arena %s 가 scenes 에 없습니다' % (bid, b['arena']))
        if b.get('bgm') and b['bgm'] not in bgms:
            sys.exit('설정 오류\n  전투 %s 의 bgm %s 가 bgm 에 없습니다' % (bid, b['bgm']))
    photos = list(G.get('album', [])) + ['end' + k for k, e in endings.items() if e.get('photo')]
    for p in photos:
        need('images/photo/%s.webp' % p, 'photo', key=p)
    for k, b in bgms.items():
        need(b['file'], 'bgm', key=k)
    for k, s in sfxs.items():
        need(s['file'], 'sfx', key=k)

    def exists(p):
        if os.path.exists(os.path.join(ROOT, p)):
            return True
        if p.endswith('.jpg') and os.path.exists(os.path.join(ROOT, p[:-4] + '.avif')):
            return True
        return False
    for x in assets:
        x['exists'] = exists(x['path'])
    os.makedirs(BUILD, exist_ok=True)
    json.dump(assets, open(os.path.join(BUILD, 'assets.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    lost = [x['path'] for x in assets if not x['exists']]
    if lost:
        warn('없는 파일 %d개: %s%s  → 자리표시는 python3 tools/placeholders.py' % (len(lost), ', '.join(lost[:6]), ' …' if len(lost) > 6 else ''))
    avs = sorted(x['path'] for x in assets if x['path'].endswith('.jpg') and os.path.exists(os.path.join(ROOT, x['path'][:-4] + '.avif')))

    # ---- 데이터
    J = lambda v: json.dumps(v, ensure_ascii=False, separators=(',', ':'))
    BG = {k: dict({'name': sc['name'].get(SRC, k), 'img': 'images/anim/bg_%s.jpg' % k, 'fx': sc.get('fx', 'none')},
                  **({'v': sorted(variants[k])} if variants[k] else {})) for k, sc in scenes.items()}
    ENDS = {k: dict(t=e['t'][SRC], img=e['img'], fx=e.get('fx', 'none'), bgm=e.get('bgm', ''), got=e['got'][SRC], hint=e['hint'][SRC],
                    **({'photo': True} if e.get('photo') else {}), **({'sad': True} if e.get('sad') else {})) for k, e in endings.items()}
    DEF = G.get('default_lang', SRC)
    if DEF not in LANGS:
        sys.exit('설정 오류\n  default_lang %s 가 langs 에 없습니다' % DEF)
    CFG = {'id': G['id'], 'langs': LANGS, 'default_lang': DEF, 'protagonist': P or '', 'book_speaker': book, 'cover': G['cover'], 'default_bgm': G['default_bgm'],
           'heart': G.get('heart', {}), 'album': G.get('album', []), 'cast': G.get('cast', []),
           'sprites': SPR, 'ink': bool(G.get('ink')), 'battles': G.get('battles', {}), 'stage_meta': G.get('stage_meta', {}),
           'stage_off': [k for k, sc in scenes.items() if sc.get('stage') is False]}
    # 갈림길 지도: "장.몇 번째 선택지" → 대본 번호. 없는 선택지·엔딩·노드, 범위 밖 선택지 번호는 빌드를 멈춘다
    RT = G.get('routes')
    if RT:
        cref, chn, kk = {}, 0, 0
        for i, n in enumerate(S):
            if isinstance(n, dict) and n.get('ch'): chn, kk = n['ch'], 0
            if isinstance(n, dict) and n.get('c'): kk += 1; cref['%d.%d' % (chn, kk)] = i
        bad = []
        for nid, nd in RT['nodes'].items():
            if nd['at'] not in cref: bad.append('routes.%s: 선택지 %s 가 대본에 없습니다' % (nid, nd['at'])); continue
            nd['i'] = cref[nd['at']]; nopt = len(S[nd['i']]['c'])
            for e in nd['out']:
                if any(o >= nopt for o in e['opts']): bad.append('routes.%s: 선택지 번호가 %d개를 넘습니다' % (nid, nopt))
                if 'next' in e and e['next'] not in RT['nodes']: bad.append('routes.%s: 다음 노드 %s 가 없습니다' % (nid, e['next']))
                if 'end' in e and e['end'] not in endings: bad.append('routes.%s: 엔딩 %s 가 없습니다' % (nid, e['end']))
        if RT['start'] not in RT['nodes']: bad.append('routes.start %s 가 nodes 에 없습니다' % RT['start'])
        if bad: sys.exit('갈림길 지도 오류\n  ' + '\n  '.join(bad))
        CFG['routes'] = {'start': RT['start'], 'nodes': {k: {'i': v['i'], 'at': v['at'], 'out': v['out']} for k, v in RT['nodes'].items()}}
    I18N = {
        'UI': UI,
        'NAMES': {l: {w: c['names'][l] for w, c in chars.items() if l in c.get('names', {})} for l in OTHERS},
        'BGN': {l: {k: sc['name'][l] for k, sc in scenes.items() if l in sc['name']} for l in OTHERS},
        'BGMN': {l: {k: b['name'][l] for k, b in bgms.items() if l in b.get('name', {})} for l in OTHERS},
        'ENDS': {l: {k: {f: e[f][l] for f in ('t', 'got', 'hint') if l in e[f]} for k, e in endings.items()} for l in OTHERS},
        'AGE': {l: {int(n): v[l] for n, v in G.get('chapters', {}).items() if l in v} for l in OTHERS},
    }
    AGE = {int(n): v.get(SRC, '') for n, v in G.get('chapters', {}).items()}
    FACESETS = {w: [[f.get('until', 10 ** 6), f['set']] for f in c['faces']] for w, c in chars.items() if c.get('faces')}
    data = '\n'.join([
        '// 이 부분은 tools/build.py 가 game.json, script/, i18n/ 으로 만듭니다. 직접 고치지 마세요.',
        'const CFG = %s;' % J(CFG),
        'const S = [\n' + ',\n'.join('  ' + J(n) for n in S_clean) + '\n];',
        'const BG = {\n' + ',\n'.join('  %s:%s' % (J(k), J(v)) for k, v in BG.items()) + '\n};',
        'const BGM = %s;' % J({k: {'name': b.get('name', {}).get(SRC, k), 'file': b['file']} for k, b in bgms.items()}),
        'const SFX = %s;' % J({k: {kk: vv for kk, vv in s.items() if kk in ('file', 'vol', 'fx')} for k, s in sfxs.items()}),
        'const SCENE_AUDIO = %s;' % J({k: [sc.get('bgm', G['default_bgm']), sc.get('sfx', '')] for k, sc in scenes.items()}),
        'const ENDS = %s;' % J(ENDS),
        'const AGE = %s;' % J(AGE),
        'const AVS = new Set(%s);' % J(avs),
        'const OLD = %s;' % J(G.get('jpg_fallback', '')),
        'const FACESETS = %s;' % J(FACESETS),
        'const FACE = Object.fromEntries(Object.entries(FACESETS).map(([w, l]) => [w, ch => (l.find(x => ch <= x[0]) || l[l.length - 1])[1]]));',
        'const I18N = %s;' % J(I18N),
    ])

    tpl = open(os.path.join(TOOLS, 'engine.html'), encoding='utf-8').read()
    theme = G.get('theme') or {}
    css = (':root{' + ';'.join('%s:%s' % (k, v) for k, v in theme.items()) + '}') if theme else ''
    if len(LANGS) < 2:
        css += '.langrow,#langSeg,[data-i="lang"]{display:none}'
    btn = lambda cls: ''.join('<button type="button"%s data-l="%s" lang="%s">%s</button>' % (cls, l, l, LANG_NAMES.get(l, l)) for l in LANGS)
    esc = lambda s: s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    ext = os.path.join(TOOLS, 'ext')
    ext_js = '\n'.join(open(f, encoding='utf-8').read() for f in sorted(glob.glob(os.path.join(ext, '*.js'))))
    skin = os.path.join(ext, 'skin.css')
    tpl = tpl.replace('/*EXT_JS*/', ext_js).replace('/*SKIN*/', open(skin, encoding='utf-8').read() if os.path.exists(skin) else '')
    tpl = tpl.replace('</title>', '</title>\n' + G['head'], 1) if G.get('head') else tpl
    out = (tpl.replace('/*DATA*/', data).replace('/*THEME*/', css)
           .replace('{{LANG}}', DEF).replace('{{THEME_COLOR}}', theme.get('--night', '#10162b'))
           .replace('{{TITLE}}', esc(UI[DEF]['title'])).replace('{{TAGLINE}}', esc(UI[DEF]['tagline']))
           .replace('{{LANG_BUTTONS}}', btn('')).replace('{{LANG_BUTTONS_MENU}}', btn(' class="pillbtn"')))
    left = re.findall(r'\{\{[A-Z_]+\}\}', out)
    if left:
        sys.exit('엔진 틀에 채우지 못한 자리: %s' % left)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(out)
    for l, arr in arrays.items():
        open(os.path.join(i18n_dir, l + '.js'), 'w', encoding='utf-8').write(
            '(window.I18N_T = window.I18N_T || {}).%s = %s;\n' % (l, json.dumps(arr, ensure_ascii=False, indent=0)))
    open(os.path.join(BUILD, 'S.gen.js'), 'w', encoding='utf-8').write('const S = [\n' + ',\n'.join('  ' + J(n) for n in S_clean) + '\n];\n')

    # ---- 문법 검사
    node = shutil.which('node')
    if node:
        js = out.split('<script>')[1].split('</script>')[0]
        tmp = os.path.join(tempfile.gettempdir(), 'vn_check_%s.js' % G['id'])
        open(tmp, 'w', encoding='utf-8').write(js)
        r = subprocess.run([node, '--check', tmp], capture_output=True, text=True)
        if r.returncode:
            sys.exit('index.html 스크립트 문법 오류:\n' + r.stderr[-1500:])
    else:
        warn('node 가 없어 스크립트 문법 검사를 건너뜁니다')

    lines = sum(1 for r in R if r[0] == 'line')
    chs = sum(1 for n in S_clean if isinstance(n, dict) and 'ch' in n)
    ends = sorted({n['end'] for n in S_clean if isinstance(n, dict) and 'end' in n})
    print('장 %d · 번역 대상 %d줄(대사 %d) · 장면 %d · 엔딩 %s · 경고 %d' % (chs, len(R), lines, len(scenes), ','.join(ends), len(warns)))
    print('만듦: index.html' + ''.join(', i18n/%s.js' % l for l in OTHERS))
    if a.strict and warns:
        sys.exit('--strict: 경고 %d개' % len(warns))


if __name__ == '__main__':
    main()
