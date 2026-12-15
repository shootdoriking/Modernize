"""화면 기능 — 홈·일반·갤러리·폼·메뉴·404·프런트 계약."""
from django.core import mail
from wagtail.contrib.forms.models import FormSubmission

from bakerydemo.base.models import FormPage
from bakerydemo.tests_harness.asserts import frontend_contract, page_facts
from bakerydemo.tests_harness.base import BakeryTestCase
from bakerydemo.tests_harness.ids import test_id


class PageScreens(BakeryTestCase):

    @test_id('T-HOME-001-FUNC-001', covers=['F-HOME-001'])
    def test_home_screen_matches_original(self):
        # Given: 홈 화면의 원본 기준값
        # When/Then: GET / 의 결과가 기준값과 같다
        self.assert_pages_match_golden_page_paths(['/'])

    @test_id('T-PAGE-001-FUNC-001', covers=['F-PAGE-001'])
    def test_standard_page_matches_original(self):
        self.assert_pages_match_golden_page_paths(['/about/'])

    @test_id('T-PAGE-002-FUNC-001', covers=['F-PAGE-002'])
    def test_gallery_page_matches_original(self):
        self.assert_pages_match_golden_page_paths(['/gallery/'])

    @test_id('T-PAGE-003-FUNC-001', covers=['F-PAGE-003'])
    def test_contact_form_screen_matches_original(self):
        self.assert_pages_match_golden_page_paths(['/contact-us/'])

    @test_id('T-PAGE-006-FUNC-001', covers=['F-PAGE-006'])
    def test_unknown_url_is_404(self):
        self.assert_pages_match_golden_page_paths(['/this-page-does-not-exist/'])

    @test_id('T-PAGE-005-FUNC-001', covers=['F-PAGE-005', 'F-HOME-001', 'F-BLOG-001', 'F-BREAD-001', 'F-LOC-001'])
    def test_top_menu_is_same_on_every_main_screen(self):
        # Given: 주요 화면별 원본 메뉴 항목
        golden_pages = self.golden_pages(lambda p: p in ('/', '/blog/', '/breads/', '/locations/', '/about/'))
        self.assertEqual(len(golden_pages), 5)
        for path, rec in sorted(golden_pages.items()):
            with self.subTest(case_id=path):
                # When
                html = self.client.get(path).content.decode('utf-8')
                nav = page_facts(html)['nav_links']
                # Then
                self.assertEqual(nav, rec['facts']['nav_links'])
                self.assertTrue(nav, '메뉴 항목이 비어 있다')

    @test_id('T-FRONT-001-FUNC-001', covers=['F-FRONT-001'])
    def test_mobile_menu_toggle_markup_contract(self):
        # Given: 홈 화면
        # When
        html = self.client.get('/').content.decode('utf-8')
        contract = frontend_contract(html)
        # Then: 접기 버튼이 메뉴 영역을 가리키고, 접기를 구동하는 스크립트(jQuery·Bootstrap)가 실려 있다.
        #       (스크립트 '버전'은 일부러 검증하지 않는다 — 현대화 대상이다. 실제 접힘 동작은 브라우저 확인 필요)
        self.assertEqual(contract['toggle'], {'data-toggle': 'collapse', 'data-target': '#main-navigation'})
        self.assertTrue(contract['target_exists'])
        self.assertTrue(any('jquery' in s for s in contract['scripts']), contract['scripts'])
        self.assertTrue(any('bootstrap' in s for s in contract['scripts']), contract['scripts'])

    # ---- 보조 --------------------------------------------------------
    def assert_pages_match_golden_page_paths(self, paths):
        self.assert_pages_match_golden(self.golden_pages(lambda p: p in paths))


class ContactForm(BakeryTestCase):
    """폼 제출 — 기준값 파일 없이 fixture 의 폼 정의가 곧 Given 이다(원본 환경에서 관측해 고정)."""

    VALID = {'subject': 'Hello', 'your_name': 'Tester', 'your_email': 'tester@example.com',
             'purpose': 'Question', 'body': 'Is the bread fresh?'}
    # case_id, 바꿀 값, 기대 제출 수, 기대 메일 수, 감사 문구 노출
    CASES = [
        ('valid', {}, 1, 1, True),
        ('missing-subject', {'subject': ''}, 0, 0, False),
        ('bad-email', {'your_email': 'not-an-email'}, 0, 0, False),
        ('bad-purpose', {'purpose': 'Nope'}, 0, 0, False),
    ]

    @test_id('T-PAGE-004-FUNC-001', covers=['F-PAGE-004'])
    def test_contact_form_submission(self):
        url = FormPage.objects.get().url
        self.assertEqual(url, '/contact-us/')
        for case_id, change, submissions, mails, thanks in self.CASES:
            with self.subTest(case_id=case_id):
                # Given
                mail.outbox.clear()
                FormSubmission.objects.all().delete()
                data = dict(self.VALID, **change)
                # When
                response = self.client.post(url, data)
                # Then
                self.assertEqual(response.status_code, 200)
                self.assertEqual(FormSubmission.objects.count(), submissions)
                self.assertEqual(len(mail.outbox), mails)
                self.assertEqual("received your message" in response.content.decode('utf-8'), thanks)
