from taskrunner.test.utils import ZaeTestCase

from discovery import utils


class UtilsTest(ZaeTestCase):
    utf8_safe = 'asdf1234asdf1234'
    utf8_unsafe = 'adsf1234\udcf9asdf1234'

    def test_has_utf8_encoding_error(self):
        with self.subTest('Utf-8 encodable string returns false'):
            result = utils.has_utf8_encoding_error(self.utf8_safe)
            self.assertIsNone(result)

        with self.subTest('String with utf-8 unencodable character returns a caught UnicodeEncodeError'):
            result = utils.has_utf8_encoding_error(self.utf8_unsafe)
            self.assertIsInstance(result, UnicodeEncodeError)

    def test_escape_unencodable_character(self):
        with self.subTest('Replacing unencodable character with escaped version returns string with escaped character'):
            result = utils.escape_unencodable_character(self.utf8_unsafe, '\udcf9')
            self.assertEqual(
                result,
                'adsf1234\\udcf9asdf1234',
            )
