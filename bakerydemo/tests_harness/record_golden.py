"""원본(2022) 서버의 실제 응답을 기준값 파일로 기록한다. (CLAUDE.md §2-4, §1 해결방향 1)

사용: 원본 서버를 띄워 둔 상태에서 저장소 루트에서
    .\\.venv\\Scripts\\python.exe -m bakerydemo.tests_harness.record_golden [--base http://127.0.0.1:8040]

- GET만 보낸다. 폼 POST는 기록하지 않는다. 단 `/search/?q=…` GET은 앱이 검색 기록을 DB에 쓴다(작업본 DB에 흔적이 남는다).
- 이미 기록된 기준값은 --force 없이는 덮어쓰지 않는다. 목표 판에서 값이 안 맞는다고 다시 기록하지 않는다.
- 표준 라이브러리만 쓴다.
"""
import argparse
import http.client
import json
import os
import re
import sqlite3
import sys
from urllib.parse import urlsplit

from . import golden
from .asserts import api_normalize, page_facts

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(HERE))

EXTRA_PATHS = [
    '/', '/blog/', '/breads/', '/breads/?page=2', '/breads/?page=99', '/breads/?page=abc',
    '/locations/', '/gallery/', '/about/', '/contact-us/',
    '/search/?q=bread', '/search/?q=', '/search/', '/search/?q=bread&page=99', '/search/?q=zzzznomatch',
    '/blog/tags/no-such-tag/', '/this-page-does-not-exist/',
    '/admin/login/', '/admin/',
]
API_PATHS = [
    '/api/v2/pages/?limit=20',
    '/api/v2/pages/?type=breads.BreadPage&limit=20',
    '/api/v2/pages/?type=blog.BlogPage&limit=20',
    '/api/v2/pages/?type=locations.LocationPage&limit=20',
    '/api/v2/images/?limit=20',
    '/api/v2/documents/?limit=20',
]


def fetch(base, path):
    u = urlsplit(base)
    c = http.client.HTTPConnection(u.hostname, u.port, timeout=30)
    c.request('GET', path)
    r = c.getresponse()
    body = r.read().decode('utf-8', 'replace')
    head = {'status': r.status, 'location': r.getheader('Location'),
            'content_type': (r.getheader('Content-Type') or '').split(';')[0]}
    c.close()
    return head, body


def fetch_all_api(base, path):
    """API는 한 번에 20개까지라 offset으로 나눠 받아 합친다."""
    items, offset, head = [], 0, None
    while True:
        head, body = fetch(base, '%s%soffset=%d' % (path, '&' if '?' in path else '?', offset))
        data = json.loads(body)
        items += data['items']
        offset += 20
        if offset >= data['meta']['total_count']:
            data['items'] = items
            return head, data


def record_pages(base):
    paths = list(EXTRA_PATHS)
    for item in fetch_all_api(base, '/api/v2/pages/')[1]['items']:
        p = urlsplit(item['meta']['html_url']).path
        if p not in paths:
            paths.append(p)
    _, blog = fetch(base, '/blog/')
    # 화면의 링크는 끝 슬래시가 없는 형태(/blog/tags/baking)다. 링크 그대로와 정규형을 모두 기록한다.
    for link in sorted(set(re.findall(r'href="(/blog/tags/[\w-]+)/?"', blog))):
        for tag in (link, link + '/'):
            if tag not in paths:
                paths.append(tag)
    out = {}
    for path in paths:
        head, html = fetch(base, path)
        rec = {'status': head['status'], 'location': head['location'] and re.sub(r'^https?://[^/]+', '', head['location'])}
        if head['status'] == 200 and head['content_type'] == 'text/html':
            rec['facts'] = page_facts(html)
        out[path] = rec
    return out


def record_api(base):
    out = {}
    for path in API_PATHS:
        head, data = fetch_all_api(base, path)
        out[path] = {'status': head['status'], 'json': api_normalize(data)}
    return out


def record_data():
    db = os.path.join(REPO_ROOT, 'bakerydemodb')
    con = sqlite3.connect('file:%s?mode=ro' % db.replace('\\', '/'), uri=True)
    q = lambda sql: con.execute(sql).fetchall()
    data = {
        'pages_total': q('select count(*) from wagtailcore_page')[0][0],
        'pages_live': q('select count(*) from wagtailcore_page where live=1')[0][0],
        'images': q('select count(*) from wagtailimages_image')[0][0],
        'documents': q('select count(*) from wagtaildocs_document')[0][0],
        'by_type': {'%s.%s' % (a, m): n for a, m, n in q(
            'select ct.app_label, ct.model, count(*) from wagtailcore_page p '
            'join django_content_type ct on ct.id=p.content_type_id group by 1,2 order by 1,2')},
        'local_migrations': {a: sorted(n for aa, n in q(
            "select app, name from django_migrations where app='%s'" % a)) for a in
            ('base', 'blog', 'breads', 'locations')},
    }
    con.close()
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='http://127.0.0.1:8040')
    ap.add_argument('--force', action='store_true')
    args = ap.parse_args()
    if urlsplit(args.base).hostname not in ('127.0.0.1', 'localhost'):
        sys.exit('로컬 서버만 기록한다.')
    if os.path.exists(os.path.join(golden.GOLDEN_DIR, 'pages.json')) and not args.force:
        sys.exit('기준값이 이미 있다. 원본에서 다시 기록하는 것이 확실할 때만 --force.')
    golden.save('pages', record_pages(args.base))
    golden.save('api', record_api(args.base))
    golden.save('data', record_data())
    print('기록 완료:', golden.GOLDEN_DIR)


if __name__ == '__main__':
    main()
