"""변경 영향 기반 테스트 선별. (CLAUDE.md §6-5)

사용 (저장소 루트에서):
    python bakerydemo/tests_harness/select_tests.py                 # 작업 트리 변경(HEAD 대비 + 새 파일)
    python bakerydemo/tests_harness/select_tests.py --files a.py b.html
    python bakerydemo/tests_harness/select_tests.py --all            # 전체 회귀(최종 통합 시)

변경 파일 → 영향 기능(sources 접두 일치) → 그 기능을 검증하는 테스트 → `manage.py test --tag ...` 명령을 출력한다.
매핑이 없는 파일을 바꾸면 전체 실행으로 바꾸고 매핑 누락을 알린다. 표준 라이브러리만 쓴다.
"""
import argparse
import json
import os
import subprocess
import sys

if hasattr(sys.stdout, 'reconfigure'):  # cp949 콘솔에서도 한글·기호가 깨지지 않게
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
TRACE = os.path.join(REPO, 'docs', 'traceability')

IGNORE_PREFIXES = ('docs/', 'CLAUDE.md', 'readme.md', 'contributing.md', '.gitignore', '.gitattributes', 'LICENSE')
ALL_PREFIXES = ('bakerydemo/tests_harness/', 'bakerydemo/tests_e2e/golden/',
                'bakerydemo/tests_e2e/__init__.py', 'requirements/',
                'bakerydemo/settings/', 'manage.py')


def load(name):
    with open(os.path.join(TRACE, name), encoding='utf-8') as f:
        return json.load(f)


def git_changed():
    def run(*a):
        return subprocess.run(['git'] + list(a), cwd=REPO, capture_output=True, text=True).stdout.split('\n')
    files = run('diff', '--name-only', 'HEAD') + run('ls-files', '--others', '--exclude-standard')
    return sorted({f.strip() for f in files if f.strip()})


def select(changed):
    features = [f for f in load('features.json')['features'] if f['status'] == 'active']
    tests = [t for t in load('tests.json')['tests'] if t['status'] == 'active']
    run_all, unmapped, feats, picked = False, [], set(), set()
    for path in changed:
        p = path.replace('\\', '/')
        if p.startswith(IGNORE_PREFIXES):
            continue
        if p.startswith(ALL_PREFIXES):
            run_all = True
            continue
        hit = False
        for f in features:
            if any(p == s or (s.endswith('/') and p.startswith(s)) for s in f['sources']):
                feats.add(f['id'])
                hit = True
        for t in tests:                       # 테스트 파일 자체를 바꾼 경우
            if p == t['path']:
                picked.add(t['id'])
                hit = True
        if not hit:
            unmapped.append(p)
    for t in tests:
        if feats & set(t['covers']):
            picked.add(t['id'])
    if unmapped:
        run_all = True
    return run_all, sorted(feats), sorted(picked), unmapped, len(tests)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--files', nargs='*')
    ap.add_argument('--all', action='store_true')
    a = ap.parse_args()
    changed = a.files if a.files is not None else git_changed()
    run_all, feats, picked, unmapped, total = select(changed)
    if a.all:
        run_all = True
    print('변경 파일: %d개' % len(changed))
    if unmapped:
        print('매핑 누락(어떤 기능의 sources 에도 없는 파일 → 전체 실행으로 대체): ' + ', '.join(unmapped))
    if run_all:
        print('선별 결과: 전체 %d개' % total)
        print('명령: .\\.venv\\Scripts\\python.exe manage.py test bakerydemo.tests_e2e --noinput')
    elif not picked:
        print('선별 결과: 영향받는 테스트 없음(문서·설정 파일만 변경)')
    else:
        print('영향 기능: ' + ', '.join(feats))
        print('선별 결과: %d개 / 전체 %d개' % (len(picked), total))
        print('명령: .\\.venv\\Scripts\\python.exe manage.py test bakerydemo.tests_e2e --noinput ' +
              ' '.join('--tag ' + t for t in picked))
    return 0


if __name__ == '__main__':
    sys.exit(main())
