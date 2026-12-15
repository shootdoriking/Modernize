"""콘텐츠 화면 — 블로그·빵·매장·검색. 기대값은 원본 서버에서 기록한 기준값(golden/pages.json)이다."""
import re

from bakerydemo.tests_harness.base import BakeryTestCase
from bakerydemo.tests_harness.ids import test_id


def _is(pattern):
    rx = re.compile(pattern)
    return lambda path: bool(rx.match(path))


class ContentScreens(BakeryTestCase):

    @test_id('T-BLOG-001-FUNC-001', covers=['F-BLOG-001'])
    def test_blog_list_matches_original(self):
        self.assert_pages_match_golden(self.golden_pages(_is(r'^/blog/$')))

    @test_id('T-BLOG-002-FUNC-001', covers=['F-BLOG-002'])
    def test_every_blog_post_matches_original(self):
        recs = self.golden_pages(_is(r'^/blog/(?!tags/)[\w-]+/$'))
        self.assertEqual(len(recs), 6)
        self.assert_pages_match_golden(recs)

    @test_id('T-BLOG-003-FUNC-001', covers=['F-BLOG-003'])
    def test_blog_tag_archive_and_unknown_tag_redirect(self):
        recs = self.golden_pages(_is(r'^/blog/tags/'))
        self.assertTrue(any(r['status'] == 302 for r in recs.values()), '없는 태그의 리다이렉트 기준값이 필요하다')
        self.assertTrue(any(r['status'] == 200 for r in recs.values()), '태그 보관함 기준값이 필요하다')
        self.assert_pages_match_golden(recs)

    @test_id('T-BREAD-001-FUNC-001', covers=['F-BREAD-001'])
    def test_bread_list_and_pagination_match_original(self):
        # 정상 쪽, 범위 밖 쪽(마지막 쪽으로 보정), 숫자 아님(1쪽으로 보정)
        recs = self.golden_pages(_is(r'^/breads/(\?page=.*)?$'))
        self.assertEqual(len(recs), 4)
        self.assert_pages_match_golden(recs)

    @test_id('T-BREAD-002-FUNC-001', covers=['F-BREAD-002'])
    def test_every_bread_matches_original(self):
        recs = self.golden_pages(_is(r'^/breads/[\w-]+/$'))
        self.assertEqual(len(recs), 11)
        self.assert_pages_match_golden(recs)

    @test_id('T-LOC-001-FUNC-001', covers=['F-LOC-001'])
    def test_location_list_matches_original(self):
        self.assert_pages_match_golden(self.golden_pages(_is(r'^/locations/$')))

    @test_id('T-LOC-002-FUNC-001', covers=['F-LOC-002'])
    def test_every_location_matches_original(self):
        recs = self.golden_pages(_is(r'^/locations/[\w-]+/$'))
        self.assertEqual(len(recs), 6)
        self.assert_pages_match_golden(recs)

    @test_id('T-SEARCH-001-FUNC-001', covers=['F-SEARCH-001'])
    def test_search_matches_original(self):
        # 결과 있음 · 빈 검색어 · 검색어 없음 · 범위 밖 쪽 · 결과 없음
        recs = self.golden_pages(_is(r'^/search/'))
        self.assertEqual(len(recs), 5)
        self.assert_pages_match_golden(recs)
