"""검증기 자체 점검 — 레지스트리 사본에 일부러 위반을 넣어 check_traceability 가 잡는지 본다.

사용: python bakerydemo/tests_harness/selftest_harness.py   (표준 라이브러리만, 실제 레지스트리는 건드리지 않는다)
"""
import copy
import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_traceability as ct  # noqa: E402

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def run(mutate, committed=None):
    tmp = tempfile.mkdtemp(prefix='trace-selftest-')
    try:
        for n in ('features.json', 'tests.json', 'vocabulary.json'):
            shutil.copy(os.path.join(ct.TRACE, n), tmp)
        data = {n: json.load(open(os.path.join(tmp, n), encoding='utf-8')) for n in ('features.json', 'tests.json', 'vocabulary.json')}
        mutate(data)
        for n, d in data.items():
            json.dump(d, open(os.path.join(tmp, n), 'w', encoding='utf-8'), ensure_ascii=False)
        orig_trace, orig_committed = ct.TRACE, ct.committed_ids
        ct.TRACE = tmp
        ct.committed_ids = (lambda name: committed[name]) if committed else (lambda name: None)
        try:
            return ct.check()[0]
        finally:
            ct.TRACE, ct.committed_ids = orig_trace, orig_committed
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def real():
    return {n: json.load(open(os.path.join(ct.TRACE, n), encoding='utf-8')) for n in ('features.json', 'tests.json')}


CASES = []


def case(kind, desc):
    def deco(fn):
        CASES.append((kind, desc, fn))
        return fn
    return deco


@case('형식', '소문자·자릿수 틀린 기능 ID')
def _(d): d['features.json']['features'][0]['id'] = 'F-home-1'


@case('중복', '기능 ID 중복')
def _(d): d['features.json']['features'][1]['id'] = d['features.json']['features'][0]['id']


@case('중복', '테스트 ID 중복(레지스트리)')
def _(d): d['tests.json']['tests'][1]['id'] = d['tests.json']['tests'][0]['id']


@case('누락', 'active 기능에서 테스트를 떼어냄')
def _(d):
    for t in d['tests.json']['tests']:
        t['covers'] = [c for c in t['covers'] if c != 'F-LOC-002']


@case('누락', '코드에 선언된 테스트를 레지스트리에서 지움')
def _(d): d['tests.json']['tests'].pop()


@case('끊어진 참조', '없는 기능을 covers 로 가리킴')
def _(d): d['tests.json']['tests'][0]['covers'].append('F-HOME-999')


@case('끊어진 참조', '없는 소스 경로')
def _(d): d['features.json']['features'][0]['sources'].append('bakerydemo/nope.py')


@case('사전', '사전에 없는 DOMAIN')
def _(d): d['vocabulary.json']['domains'].pop('LOC')


@case('사전', '사전에 없는 TYPE')
def _(d): d['vocabulary.json']['types'].pop('REG')


@case('재사용', '삭제된 retired ID 가 코드에 다시 선언됨')
def _(d): d['tests.json']['tests'][0]['status'] = 'retired'


def main():
    bad = 0
    for kind, desc, fn in CASES:
        errs = run(fn)
        hit = [e for e in errs if e.startswith('[%s]' % kind)]
        ok = bool(hit)
        bad += not ok
        print('%s %-10s %s' % ('잡힘' if ok else '놓침', kind, desc))
    # 5-b: 커밋된 레지스트리에 있던 ID 를 지우면 잡아야 한다
    snap = real()
    errs = run(lambda d: d['features.json']['features'].append({
        'id': 'F-HOME-002', 'domain': 'HOME', 'name': 'x', 'status': 'planned', 'sources': ['manage.py'], 'spec': 'x'}),
        committed={'features.json': {'features': snap['features.json']['features'] + [
            {'id': 'F-HOME-777', 'status': 'active'}]}, 'tests.json': snap['tests.json']})
    ok = any(e.startswith('[재사용]') and 'F-HOME-777' in e for e in errs)
    bad += not ok
    print('%s %-10s %s' % ('잡힘' if ok else '놓침', '재사용', '커밋된 ID 를 retired 처리 없이 삭제'))
    # 실제 committed_ids 가 한글 JSON 을 읽어 오는지(인코딩 오류로 조용히 None 이 되면 5번 검사가 꺼진다)
    in_git = os.path.isdir(os.path.join(ct.REPO, '.git'))
    got = ct.committed_ids('features.json')
    ok = (got is not None) if in_git else True
    bad += not ok
    print('%s %-10s %s' % ('통과' if ok else '실패', '재사용', 'HEAD 의 레지스트리를 실제로 읽는다(git 저장소일 때)'))
    # 정상 사본은 통과해야 한다
    ok = run(lambda d: None) == []
    bad += not ok
    print('%s %-10s %s' % ('통과' if ok else '실패', '정상', '변형 없는 사본'))
    print('자체 점검 %s' % ('통과' if not bad else '실패 %d건' % bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
