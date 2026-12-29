import unittest
from pdf_export_check import fixture, origin, verify

class PdfExportCheckTests(unittest.TestCase):
    def test_exact_page_order(self):
        self.assertEqual(verify(fixture([300,320,340,360])), [(300,600),(320,600),(340,600),(360,600)])

    def test_detects_reordering(self):
        with self.assertRaises(ValueError):
            verify(fixture([340,360,300,320]))

    def test_detects_page_loss(self):
        with self.assertRaises(ValueError):
            verify(fixture([300,320,340]))

    def test_detects_page_resizing(self):
        with self.assertRaises(ValueError):
            verify(fixture([300,320,340,361]))

    def test_rejects_nonlocal_destinations(self):
        for url in ('https://toolify.elion7721.workers.dev','http://127.0.0.1.evil.example:8000','http://127.0.0.1:8000/a','http://localhost:8000','http://127.0.0.1','http://u@127.0.0.1:8000'):
            with self.subTest(url=url), self.assertRaises(ValueError):
                origin(url)
        self.assertEqual(origin('http://127.0.0.1:8000/'),'http://127.0.0.1:8000')

if __name__ == '__main__':
    unittest.main()
