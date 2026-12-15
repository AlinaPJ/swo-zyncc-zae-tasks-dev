from io import StringIO

from taskrunner.test.utils import ZaeTestCase

from raw_data_loading import exceptions, xml_utils

SAMPLE_CONFIG_XML = """
    <?xml version='1.0'?>
    <domain xmlns="http://xmlns.oracle.com/weblogic/domain" xmlns:sec="http://xmlns.oracle.com/weblogic/security">
      <name>Domain</name>
      <domain-version>1.70.1</domain-version>
      <app-deployment>
        <name>Deep Space</name>
        <target>Admin</target>
        <module-type>ear</module-type>
        <source-path>/over/here</source-path>
        <deployment-order>9</deployment-order>
        <security-dd-model>DDOnly</security-dd-model>
        <staging-mode>nostage</staging-mode>
      </app-deployment>
    </domain>
""".strip()

UNKNOWN_NAMESPACE_XML = """
    <?xml version='1.0'?>
    <domain xmlns="http://example.com/namespace">
      <name>Domain</name>
    </domain>
""".strip()

INVALID_XML = 'This is not an XML file'


class XMLUtilsTestCase(ZaeTestCase):
    def test_get_root(self):
        with self.subTest('Get root of an XML document'):
            xml_file = StringIO(SAMPLE_CONFIG_XML)
            root = xml_utils.get_root(xml_file)
            self.assertEqual('{http://xmlns.oracle.com/weblogic/domain}domain', root.tag)

        with self.subTest('Raise error if XML syntax is invalid'):
            xml_file = StringIO(INVALID_XML)
            with self.assertRaises(exceptions.InvalidSyntaxError):
                xml_utils.get_root(xml_file)

    def test_perform_xpath(self):
        xml_file = StringIO(SAMPLE_CONFIG_XML)
        root = xml_utils.get_root(xml_file)

        with self.subTest('Without namespaces'):
            elements = xml_utils.perform_xpath(root, '/domain/name')
            self.assertEqual(0, len(elements))

        with self.subTest('With namespaces'):
            elements = xml_utils.perform_xpath(root, '/wl_dom:domain/wl_dom:name')
            self.assertEqual(1, len(elements))

        with self.subTest('Continue from a previously matched element'):
            app_deploments = xml_utils.perform_xpath(root, '/wl_dom:domain/wl_dom:app-deployment')
            app_names = xml_utils.perform_xpath(app_deploments[0], 'wl_dom:name/text()')
            self.assertEqual('Deep Space', app_names[0])

        with self.subTest('Error for unknown namespaces'):
            xml_file = StringIO(UNKNOWN_NAMESPACE_XML)
            root = xml_utils.get_root(xml_file)
            with self.assertRaises(KeyError):
                xml_utils.perform_xpath(root, '/domain')
