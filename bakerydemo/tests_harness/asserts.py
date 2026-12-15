"""공통 검증 — 화면에서 '밖에서 보이는 사실'만 뽑는다. (CLAUDE.md §6-2, §6-3)

기록기(record_golden.py)와 테스트가 같은 함수를 써서 기대값과 실제값이 같은 잣대로 만들어진다.
표준 라이브러리만 쓴다.
"""
import re
from html.parser import HTMLParser

_HOST_RE = re.compile(r'https?://[^/"\s]+')


def strip_host(text):
    """절대 URL의 호스트를 지운다(서버 주소가 달라도 비교되도록)."""
    return _HOST_RE.sub('', text)


class _Facts(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ''
        self.h1 = []
        self.h2 = []
        self.a_count = 0
        self.img_count = 0
        self.nav_links = []
        self.scripts = []
        self.toggle = None
        self.ids = set()
        self._stack = []        # (tag, 수집 대상 이름)
        self._nav_depth = 0
        self._buf = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get('id'):
            self.ids.add(a['id'])
        if tag == 'a':
            self.a_count += 1
        if tag == 'img':
            self.img_count += 1
        if tag == 'script' and a.get('src'):
            self.scripts.append(a['src'].split('?')[0].rsplit('/', 1)[-1])
        if tag == 'button' and 'navbar-toggle' in (a.get('class') or '').split():
            self.toggle = {'data-toggle': a.get('data-toggle'), 'data-target': a.get('data-target')}
        if tag == 'nav' and a.get('id') == 'main-navigation':
            self._nav_depth = 1
        elif self._nav_depth and tag == 'nav':
            self._nav_depth += 1
        if tag in ('title', 'h1', 'h2') or (tag == 'a' and self._nav_depth):
            self._buf = (tag, [])

    def handle_endtag(self, tag):
        if self._nav_depth and tag == 'nav':
            self._nav_depth -= 1
        if self._buf and self._buf[0] == tag:
            text = ' '.join(''.join(self._buf[1]).split())
            if tag == 'title':
                self.title = text
            elif tag == 'h1':
                self.h1.append(text)
            elif tag == 'h2':
                self.h2.append(text)
            elif tag == 'a':
                self.nav_links.append(text)
            self._buf = None

    def handle_data(self, data):
        if self._buf is not None:
            self._buf[1].append(data)


def page_facts(html):
    """HTML 한 장에서 외부 관측 사실만 뽑는다."""
    p = _Facts()
    p.feed(html)
    return {
        'title': p.title,
        'h1': p.h1,
        'h2': p.h2,
        'a_count': p.a_count,
        'img_count': p.img_count,
        'nav_links': p.nav_links,
    }


def frontend_contract(html):
    """모바일 메뉴 접기가 기대는 마크업·스크립트 계약."""
    p = _Facts()
    p.feed(html)
    return {
        'toggle': p.toggle,
        'target_exists': bool(p.toggle and p.toggle['data-target'].lstrip('#') in p.ids),
        'scripts': p.scripts,
    }


def api_normalize(data):
    """API JSON에서 호스트를 지우고 비교 가능한 모양으로 만든다."""
    import json
    return json.loads(strip_host(json.dumps(data, sort_keys=True)))
