"""기능·테스트 ID 추적성 자동 검증. (CLAUDE.md §5-4)

사용 (저장소 루트에서, Django 없이 단독 실행):
    python bakerydemo/tests_harness/check_traceability.py

검사: 1 형식 · 2 중복 · 3 누락/불일치 · 4 끊어진 참조 · 5 ID 재사용(삭제된 ID 포함) · 6 용어 사전.
하나라도 위반이면 종료 코드 1. 표준 라이브러리만 쓴다(Python 3.10 · 3.12 모두).
"""
import ast
import json
import os
import re
import subprocess
import sys

if hasattr(sys.stdout, 'reconfigure'):  # cp949 콘솔에서도 한글·기호가 깨지지 않게
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
TRACE = os.path.join(REPO, 'docs', 'traceability')
TEST_DIRS = [os.path.join(REPO, 'bakerydemo', 'tests_e2e')]

F_RE = re.compile(r'^F-([A-Z]+)-(\d{3})$')
T_RE = re.compile(r'^T-([A-Z]+)-(\d{3})-([A-Z]+)-(\d{3})$')
STATUSES = {'active', 'planned', 'retired'}


def _load(name, rel=None):
    with open(os.path.join(rel or TRACE, name), encoding='utf-8') as f:
        return json.load(f)


def declared_in_code():
    """tests_e2e 안의 @test_id(...) 선언을 AST로 읽는다(import 없이). -> [(tid, covers, relpath, func)]"""
    found = []
    for base in TEST_DIRS:
        for root, _, files in os.walk(base):
            for fn in sorted(files):
                if not fn.endswith('.py'):
                    continue
                path = os.path.join(root, fn)
                rel = os.path.relpath(path, REPO).replace(os.sep, '/')
                tree = ast.parse(open(path, encoding='utf-8').read(), filename=rel)
                for node in ast.walk(tree):
                    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        continue
                    for dec in node.decorator_list:
                        if isinstance(dec, ast.Call) and getattr(dec.func, 'id', getattr(dec.func, 'attr', '')) == 'test_id':
                            tid = ast.literal_eval(dec.args[0]) if dec.args else None
                            covers = None
                            for kw in dec.keywords:
                                if kw.arg == 'covers':
                                    covers = ast.literal_eval(kw.value)
                            if covers is None and len(dec.args) > 1:
                                covers = ast.literal_eval(dec.args[1])
                            found.append((tid, covers, rel, node.name))
    return found


def committed_ids(relname):
    """HEAD에 커밋된 레지스트리의 ID 목록(없으면 None). 삭제 후 재사용 검사용."""
    try:
        out = subprocess.run(['git', 'show', 'HEAD:docs/traceability/' + relname], cwd=REPO,
                             capture_output=True, text=True, encoding='utf-8', timeout=20)
        if out.returncode != 0:
            return None
        return json.loads(out.stdout)
    except Exception:
        return None


def check():
    errs = []
    vocab = _load('vocabulary.json')
    features = _load('features.json')['features']
    tests = _load('tests.json')['tests']
    code = declared_in_code()

    def err(kind, msg):
        errs.append('[%s] %s' % (kind, msg))

    # 1 형식 + 6 사전 ------------------------------------------------------
    for f in features:
        m = F_RE.match(f['id'])
        if not m:
            err('형식', '기능 ID 형식 위반: %r' % f['id'])
            continue
        if m.group(1) not in vocab['domains']:
            err('사전', '%s: DOMAIN %s 이(가) 용어 사전에 없다' % (f['id'], m.group(1)))
        if f.get('domain') != m.group(1):
            err('사전', '%s: domain 필드(%s)가 ID와 다르다' % (f['id'], f.get('domain')))
        if f.get('status') not in STATUSES:
            err('형식', '%s: status %r' % (f['id'], f.get('status')))
    for t in tests:
        m = T_RE.match(t['id'])
        if not m:
            err('형식', '테스트 ID 형식 위반: %r' % t['id'])
            continue
        if m.group(1) not in vocab['domains']:
            err('사전', '%s: DOMAIN %s 이(가) 용어 사전에 없다' % (t['id'], m.group(1)))
        if m.group(3) not in vocab['types']:
            err('사전', '%s: TYPE %s 이(가) 용어 사전에 없다' % (t['id'], m.group(3)))
        if t.get('type') != m.group(3):
            err('사전', '%s: type 필드(%s)가 ID와 다르다' % (t['id'], t.get('type')))
        if 'F-%s-%s' % (m.group(1), m.group(2)) not in t.get('covers', []):
            err('형식', '%s: covers 에 주 대상 기능 F-%s-%s 가 없다' % (t['id'], m.group(1), m.group(2)))
    for tid, covers, rel, fn in code:
        if not isinstance(tid, str) or not T_RE.match(tid):
            err('형식', '%s::%s 코드의 테스트 ID 형식 위반: %r' % (rel, fn, tid))
        for c in covers or []:
            if not F_RE.match(str(c)):
                err('형식', '%s::%s covers 형식 위반: %r' % (rel, fn, c))

    # 2 중복 ----------------------------------------------------------------
    def dups(ids):
        seen, d = set(), set()
        for i in ids:
            (d if i in seen else seen).add(i)
        return sorted(d)
    for d in dups(f['id'] for f in features):
        err('중복', '기능 ID 중복(레지스트리): %s' % d)
    for d in dups(t['id'] for t in tests):
        err('중복', '테스트 ID 중복(레지스트리): %s' % d)
    for d in dups(c[0] for c in code):
        err('중복', '테스트 ID 중복(코드 선언): %s' % d)

    # 3 누락 / 불일치 --------------------------------------------------------
    fmap = {f['id']: f for f in features}
    tmap = {t['id']: t for t in tests}
    cmap = {c[0]: c for c in code}
    for t in tests:
        if t['status'] == 'active' and not t.get('covers'):
            err('누락', '%s: covers 가 비어 있다' % t['id'])
        if t['status'] == 'active' and t['id'] not in cmap:
            err('누락', '%s: 레지스트리에만 있고 코드에 @test_id 선언이 없다' % t['id'])
        if t['id'] in cmap and sorted(cmap[t['id']][1] or []) != sorted(t.get('covers', [])):
            err('불일치', '%s: covers 가 코드(%s)와 레지스트리(%s)에서 다르다' % (t['id'], cmap[t['id']][1], t.get('covers')))
        if t['id'] in cmap and cmap[t['id']][2] != t.get('path'):
            err('불일치', '%s: 경로가 코드(%s)와 레지스트리(%s)에서 다르다' % (t['id'], cmap[t['id']][2], t.get('path')))
    for tid in cmap:
        if tid not in tmap:
            err('누락', '%s: 코드에 선언돼 있으나 tests.json 에 없다' % tid)
    covered = {c for t in tests if t['status'] == 'active' for c in t.get('covers', [])}
    for f in features:
        if f['status'] == 'active' and f['id'] not in covered:
            err('누락', '%s: active 기능인데 이를 검증하는 active 테스트가 없다' % f['id'])

    # 4 끊어진 참조 ------------------------------------------------------------
    for t in tests:
        for c in t.get('covers', []):
            if c not in fmap:
                err('끊어진 참조', '%s: covers 의 %s 가 features.json 에 없다' % (t['id'], c))
            elif fmap[c]['status'] == 'retired' and t['status'] == 'active':
                err('끊어진 참조', '%s: retired 기능 %s 를 검증한다' % (t['id'], c))
        if not os.path.isfile(os.path.join(REPO, t.get('path', ''))):
            err('끊어진 참조', '%s: 경로가 없다 %s' % (t['id'], t.get('path')))
    for tid, covers, rel, fn in code:
        for c in covers or []:
            if c not in fmap:
                err('끊어진 참조', '%s::%s covers 의 %s 가 features.json 에 없다' % (rel, fn, c))
    for f in features:
        for s in f.get('sources', []):
            if not os.path.exists(os.path.join(REPO, s)):
                err('끊어진 참조', '%s: sources 경로가 없다 %s' % (f['id'], s))
        if f['status'] != 'retired' and not f.get('sources'):
            err('누락', '%s: sources 가 비어 있다' % f['id'])

    # 5 ID 재사용 -----------------------------------------------------------
    for f in features:
        if f['status'] == 'retired':
            for t in tests:
                if t['status'] == 'active' and f['id'] in t.get('covers', []):
                    pass  # 위 4번에서 보고
    for t in tests:
        if t['status'] == 'retired' and t['id'] in cmap:
            err('재사용', '%s: retired 인 테스트 ID 가 코드에 다시 선언돼 있다' % t['id'])
    for name, key, cur in (('features.json', 'features', fmap), ('tests.json', 'tests', tmap)):
        old = committed_ids(name)
        if old:
            for item in old[key]:
                if item['id'] not in cur:
                    err('재사용', '%s: 커밋된 레지스트리에 있던 ID 가 지워졌다(삭제 대신 status=retired 로 남긴다)' % item['id'])
                elif item['status'] == 'retired' and cur[item['id']]['status'] != 'retired':
                    err('재사용', '%s: retired 였던 ID 가 다시 %s 가 됐다' % (item['id'], cur[item['id']]['status']))
    return errs, len(features), len(tests), len(code)


def main():
    errs, nf, nt, nc = check()
    if errs:
        print('추적성 검증 실패 — 위반 %d건' % len(errs))
        for e in errs:
            print('  ' + e)
        return 1
    print('추적성 검증 통과 — 기능 %d · 테스트 %d · 코드 선언 %d' % (nf, nt, nc))
    return 0


if __name__ == '__main__':
    sys.exit(main())
