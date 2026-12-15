"""공통 TestCase — 데이터 적재·환경 설정·기준값 비교를 한 곳에서 한다. (CLAUDE.md §6-3)

Given 데이터는 저장소에 추적되는 fixture(base/fixtures/bakerydemo.json)를 load_initial_data 로 적재한다.
MEDIA_ROOT 는 임시 폴더로 바꿔 실제 media 폴더에 중복 파일이 생기지 않게 한다.
"""
import io
import json
import re
import shutil
import tempfile

from django.core.management import call_command
from django.test import TestCase, override_settings

from . import golden
from .asserts import api_normalize, page_facts

_HOST = re.compile(r'^https?://[^/]+')


class BakeryTestCase(TestCase):
    @classmethod
    def setUpClass(cls):
        cls._media = tempfile.mkdtemp(prefix='bakery-media-')
        cls._override = override_settings(MEDIA_ROOT=cls._media)
        cls._override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._override.disable()
        shutil.rmtree(cls._media, ignore_errors=True)

    @classmethod
    def setUpTestData(cls):
        call_command('load_initial_data', stdout=io.StringIO())

    # ---- 기준값 ------------------------------------------------------
    @staticmethod
    def golden_pages(predicate):
        pages = golden.load('pages')
        return {p: rec for p, rec in pages.items() if predicate(p)}

    def assert_pages_match_golden(self, paths_to_rec):
        """Given 기준값 → When GET → Then 상태코드·이동 위치·화면 사실이 같다."""
        self.assertTrue(paths_to_rec, '기준값 대상이 비어 있다')
        for path, rec in sorted(paths_to_rec.items()):
            with self.subTest(case_id=path):
                response = self.client.get(path)             # When
                self.assertEqual(response.status_code, rec['status'])   # Then
                location = response.get('Location')
                self.assertEqual(location and _HOST.sub('', location), rec['location'])
                if 'facts' in rec:
                    self.assertEqual(page_facts(response.content.decode('utf-8')), rec['facts'])

    def fetch_all_api(self, path):
        """API 는 한 번에 20개라 offset 으로 나눠 받아 합친다(기록기와 같은 방식)."""
        items, offset = [], 0
        while True:
            response = self.client.get('%s%soffset=%d' % (path, '&' if '?' in path else '?', offset))
            data = json.loads(response.content)
            items += data['items']
            offset += 20
            if offset >= data['meta']['total_count']:
                data['items'] = items
                return response.status_code, api_normalize(data)

    def assert_api_matches_golden(self, predicate):
        recs = {p: r for p, r in golden.load('api').items() if predicate(p)}
        self.assertTrue(recs, '기준값 대상이 비어 있다')
        for path, rec in sorted(recs.items()):
            with self.subTest(case_id=path):
                status, data = self.fetch_all_api(path)
                self.assertEqual(status, rec['status'])
                self.assertEqual(data, rec['json'])
