import os
import sqlite3
import tempfile
import unittest

import app as tours


class PublicRouteTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_database = tours.DATABASE
        tours.DATABASE = os.path.join(self.temp_dir.name, 'test.db')
        tours.init_db()
        tours.app.config['TESTING'] = True
        self.client = tours.app.test_client()

    def tearDown(self):
        tours.DATABASE = self.original_database
        self.temp_dir.cleanup()

    def test_packages_clamps_page_numbers_to_available_results(self):
        with sqlite3.connect(tours.DATABASE) as db:
            total_packages = db.execute(
                'SELECT COUNT(*) FROM tour_packages WHERE active = 1'
            ).fetchone()[0]
        last_page = (total_packages + 5) // 6

        for requested_page, expected_page in (('0', 1), ('-3', 1), ('999', last_page), ('invalid', 1)):
            with self.subTest(page=requested_page):
                response = self.client.get('/packages', query_string={'page': requested_page})

                self.assertEqual(response.status_code, 200)
                self.assertIn(f'class="page-link active">{expected_page}</a>'.encode(), response.data)
                self.assertIn(b'class="package-card', response.data)

    def test_admin_credentials_are_loaded_from_environment(self):
        self.assertEqual(tours.ADMIN_USERNAME, os.environ.get('IKAMBA_ADMIN_USERNAME'))
        self.assertEqual(tours.ADMIN_PASSWORD, os.environ.get('IKAMBA_ADMIN_PASSWORD'))

    def test_packages_page_uses_shared_scroll_reveal(self):
        response = self.client.get('/packages')

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'class="package-card fade-in-up"', response.data)
        self.assertIn(b'new IntersectionObserver', response.data)

    def test_homepage_uses_shared_scroll_reveal(self):
        response = self.client.get('/')

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'class="hero-banner-content fade-in"', response.data)
        self.assertIn(b'class="hero-banner-visual fade-in-up"', response.data)
        self.assertIn(b'/static/ikamba-hero.jpeg', response.data)
        self.assertIn(b'class="hero-visual-caption"', response.data)
        self.assertIn(b'new IntersectionObserver', response.data)

        image_response = self.client.get('/static/ikamba-hero.jpeg')
        self.assertEqual(image_response.status_code, 200)
        self.assertTrue(image_response.content_type.startswith('image/'))
        image_response.close()


if __name__ == '__main__':
    unittest.main()