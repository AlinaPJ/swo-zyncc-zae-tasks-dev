# %%
from operator import attrgetter

from taskrunner.test.utils import ZaeTestCase

from inventory import bibliography


class BibTest(ZaeTestCase):
    def test_init(self):
        self.assertEqual('https://httpd.apache.org', bibliography.Bib.APACHE_HTTP_SERVER)
        self.assertEqual('APACHE_HTTP_SERVER', bibliography.Bib.APACHE_HTTP_SERVER.name)

    def test_sorted(self):
        self.assertEqual(sorted(bibliography.Bib, key=attrgetter('name')), list(bibliography.Bib))

    def test_bibliography(self):
        for member in bibliography.Bib:
            with self.subTest(member=member.name):
                self.assertTrue(member.value.startswith(('https://', 'http://')), msg='Expected a http(s) url')
