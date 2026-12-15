"""외부 연동 API · 관리자 · DB 데이터."""
from django.contrib.auth import get_user_model
from django.db.migrations.recorder import MigrationRecorder
from wagtail.core.models import Page
from wagtail.documents.models import Document
from wagtail.images.models import Image

from bakerydemo.tests_harness import golden
from bakerydemo.tests_harness.base import BakeryTestCase
from bakerydemo.tests_harness.ids import test_id


class Api(BakeryTestCase):

    @test_id('T-API-001-INT-001', covers=['F-API-001'])
    def test_pages_api_matches_original(self):
        # 전체 목록 · 유형별 필터(빵·블로그·매장)
        self.assert_api_matches_golden(lambda p: p.startswith('/api/v2/pages/'))

    @test_id('T-API-002-INT-001', covers=['F-API-002'])
    def test_images_api_matches_original(self):
        self.assert_api_matches_golden(lambda p: p.startswith('/api/v2/images/'))

    @test_id('T-API-003-INT-001', covers=['F-API-003'])
    def test_documents_api_matches_original(self):
        self.assert_api_matches_golden(lambda p: p.startswith('/api/v2/documents/'))


class Admin(BakeryTestCase):

    @test_id('T-ADMIN-001-FUNC-001', covers=['F-ADMIN-001'])
    def test_login_screen_and_anonymous_redirect(self):
        recs = self.golden_pages(lambda p: p in ('/admin/login/', '/admin/'))
        self.assertEqual(len(recs), 2)
        self.assert_pages_match_golden(recs)

    @test_id('T-ADMIN-002-FUNC-001', covers=['F-ADMIN-002'])
    def test_login_opens_dashboard_and_page_explorer(self):
        # Given: 관리자 계정
        get_user_model().objects.create_superuser('tester', 'tester@example.com', 'pw-for-test-only')
        # When: 로그인
        response = self.client.post('/admin/login/', {'username': 'tester', 'password': 'pw-for-test-only'})
        # Then: 대시보드로 이동하고, 대시보드와 페이지 탐색 화면이 열린다
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], '/admin/')
        for path in ('/admin/', '/admin/pages/', '/admin/images/'):
            with self.subTest(case_id=path):
                self.assertEqual(self.client.get(path).status_code, 200)

    @test_id('T-ADMIN-002-FUNC-002', covers=['F-ADMIN-002'])
    def test_wrong_password_does_not_log_in(self):
        get_user_model().objects.create_superuser('tester', 'tester@example.com', 'pw-for-test-only')
        response = self.client.post('/admin/login/', {'username': 'tester', 'password': 'wrong'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get('/admin/').status_code, 302)


class Data(BakeryTestCase):

    @test_id('T-DATA-001-REG-001', covers=['F-DATA-001'])
    def test_row_counts_match_original(self):
        # Given: 원본 DB 집계
        expected = golden.load('data')
        # When
        by_type = {}
        for page in Page.objects.all().specific():
            key = type(page)._meta.label_lower
            by_type[key] = by_type.get(key, 0) + 1
        # Then
        self.assertEqual(Page.objects.count(), expected['pages_total'])
        self.assertEqual(Page.objects.live().count(), expected['pages_live'])
        self.assertEqual(Image.objects.count(), expected['images'])
        self.assertEqual(Document.objects.count(), expected['documents'])
        self.assertEqual(by_type, {k: v for k, v in expected['by_type'].items()})

    @test_id('T-DATA-002-REG-001', covers=['F-DATA-002'])
    def test_local_app_migrations_match_original(self):
        # Given: 원본에서 적용된 이 프로젝트 앱의 마이그레이션 목록
        expected = golden.load('data')['local_migrations']
        # When / Then: 이름이 하나도 빠지거나 바뀌지 않았다
        for app, names in sorted(expected.items()):
            with self.subTest(case_id=app):
                applied = sorted(MigrationRecorder.Migration.objects.filter(app=app).values_list('name', flat=True))
                self.assertEqual(applied, names)
