"""@test_id 데코레이터 — 테스트 ID와 검증 대상 기능 ID를 코드에 선언한다. (CLAUDE.md §5-3)

선언은 함수명·파일 위치와 분리되어 있으므로 리팩터링해도 ID가 유지된다.
Django 태그도 붙으므로 `manage.py test --tag F-BLOG-001` 로 선별 실행할 수 있다.
표준 라이브러리만 쓴다(하네스 정적 검사가 이 파일을 import하지 않고 AST로 읽는다).
"""
import re

FEATURE_RE = re.compile(r'^F-[A-Z]+-\d{3}$')
TEST_RE = re.compile(r'^T-([A-Z]+)-(\d{3})-([A-Z]+)-(\d{3})$')


def test_id(tid, covers):
    """tid: 'T-BLOG-001-FUNC-001', covers: ['F-BLOG-001', ...] (다대다)"""
    if not TEST_RE.match(tid):
        raise ValueError('테스트 ID 형식 위반: %r' % (tid,))
    covers = list(covers)
    if not covers or not all(FEATURE_RE.match(c) for c in covers):
        raise ValueError('covers 형식 위반: %r' % (covers,))

    def decorate(func):
        func.test_id = tid
        func.covers = covers
        tags = set(getattr(func, 'tags', set()))
        tags.add(tid)
        tags.update(covers)
        func.tags = tags  # django.test.tag 와 같은 속성
        return func
    return decorate
