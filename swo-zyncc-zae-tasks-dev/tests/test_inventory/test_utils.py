# %%
from zae_data_models import files, infrastructure

from taskrunner.test.utils import ZaeTestCase

from inventory import utils


class Nato(utils.StrOrderedEnum):
    ALFA = 'A'
    CHARLIE = 'C'
    KILO = 'K'
    ZULU = 'Z'


class Greek(utils.StrOrderedEnum):
    PI = 'π'


class StrOrderedEnumTest(ZaeTestCase):
    def test_order(self):
        """Test order between Enums."""
        self.assertEqual(Nato.ALFA, Nato.ALFA)

        self.assertLess(Nato.ALFA, Nato.CHARLIE)
        self.assertLessEqual(Nato.ALFA, Nato.CHARLIE)
        self.assertGreater(Nato.CHARLIE, Nato.ALFA)
        self.assertGreaterEqual(Nato.CHARLIE, Nato.ALFA)

        self.assertLessEqual(Nato.ALFA, Nato.ALFA)
        self.assertGreaterEqual(Nato.CHARLIE, Nato.CHARLIE)

        self.assertGreater(Nato.CHARLIE, Greek.PI)
        self.assertGreater(Nato.ZULU, Greek.PI)

    def test_order_strings(self):
        """Test order between an Enum and a string."""
        with self.subTest('Compares str() when comparing to a string'):
            self.assertLess('A', Nato.CHARLIE)
            self.assertGreater('P', Nato.CHARLIE)
            self.assertGreater('a', Nato.CHARLIE)

        with self.subTest('Order is unimportant'):
            self.assertGreater(Nato.CHARLIE, 'A')
            self.assertLess(Nato.CHARLIE, 'P')

        with self.subTest('Not equal to value'):
            self.assertNotEqual('C', Nato.CHARLIE)

        with self.subTest('Not equal to str()'):
            self.assertNotEqual('Nato.ALFA', Nato.ALFA)
            self.assertNotEqual('Nato.CHARLIE', Nato.CHARLIE)

    def test_order_unsupported(self):
        with self.subTest('Can not compare to integer'):
            with self.assertRaises(TypeError):
                self.assertLess(Nato.ALFA, 1)

        with self.subTest('Can not compare to float'):
            with self.assertRaises(TypeError):
                self.assertLess(Nato.ALFA, 1.0)

        with self.subTest('Can not compare to NoneType'):
            with self.assertRaises(TypeError):
                self.assertLess(Nato.ALFA, None)

        with self.subTest('Can not compare to list'):
            with self.assertRaises(TypeError):
                self.assertLess(Nato.ALFA, [None])

    def test_sort(self):
        self.assertEqual(
            [Nato.ALFA, Nato.CHARLIE, Nato.KILO, Nato.ZULU],
            sorted([Nato.ALFA, Nato.KILO, Nato.ZULU, Nato.CHARLIE]),
        )

    def test_sort_different_subclasses(self):
        self.assertEqual(
            [Greek.PI, Nato.ALFA, Nato.ZULU],
            sorted([Nato.ALFA, Greek.PI, Nato.ZULU]),
        )

    def test_sort_with_strings(self):
        self.assertEqual(
            [Greek.PI, 'Hallo', Nato.ALFA, Nato.ZULU],
            sorted([Nato.ALFA, Greek.PI, 'Hallo', Nato.ZULU]),
        )

    def test_str(self):
        self.assertEqual('Greek.PI', str(Greek.PI))
        self.assertEqual('Nato.KILO', str(Nato.KILO))


class ExtractMachineNameFromEvidenceSetTest(ZaeTestCase):
    def test_extract_name(self):
        names = [
            # Suffix
            'bashir-cpuq.txt',
            'bashir.tar',
            'bashir_CPU_all-masked',
            # Prefix
            'mwCollection-bashir',
            'Collection-bashir',
            # Both
            'mwCollection-bashir.tar',
            'Collection-bashir_Java',
        ]
        for name in names:
            evidence_set = files.EvidenceSet(name=name, path='')
            with self.subTest(evidence_set_name=name):
                self.assertEqual(
                    'bashir',
                    utils.extract_machine_name_from_evidence_set(evidence_set),
                )

    def test_case_sensitive(self):
        """Removed suffixes and prefixes are case sensitive."""
        names = [
            # Suffix
            'bashir.TAR',
            # Prefix
            'mwcollection-bashir',
        ]
        for name in names:
            evidence_set = files.EvidenceSet(name=name, path='')
            with self.subTest(evidence_set_name=name):
                self.assertEqual(
                    name,
                    utils.extract_machine_name_from_evidence_set(evidence_set),
                )

    def test_order(self):
        """Suffixes are removed in specific order."""
        name = 'Collection-mwCollection-bashir.tar-masked'
        evidence_set = files.EvidenceSet(name=name, path='')
        self.assertEqual(
            'mwCollection-bashir.tar',
            utils.extract_machine_name_from_evidence_set(evidence_set),
        )


class GetMachineNameFieldTest(ZaeTestCase):
    def test_name(self):
        with self.subTest('No fields'):
            machine = infrastructure.AbstractMachine()
            self.assertEqual('name', utils.get_machine_name_field(machine))

        with self.subTest('Just name field'):
            machine = infrastructure.AbstractMachine(name='bashir')
            self.assertEqual('name', utils.get_machine_name_field(machine))

        with self.subTest('Name and other fields'):
            machine = infrastructure.AbstractMachine(name='bashir', ip_address='1.7.0.1', uuid='9')
            self.assertEqual('name', utils.get_machine_name_field(machine))

        with self.subTest('Resolved conflict in name and other fields'):
            machine = infrastructure.ConsolidatedAbstractMachine(
                _conflicts=['name'],
                name='bashir',
                ip_address='1.7.0.1',
                uuid='9',
            )
            self.assertEqual('name', utils.get_machine_name_field(machine))

        with self.subTest('Unresolved conflict in name and other fields'):
            machine = infrastructure.ConsolidatedAbstractMachine(
                _conflicts=['name'],
                name=None,
                ip_address='1.7.0.1',
                uuid='9',
            )
            self.assertEqual('name', utils.get_machine_name_field(machine))

    def test_ip_address(self):
        with self.subTest('Just IP address field'):
            machine = infrastructure.AbstractMachine(ip_address='1.7.0.1')
            self.assertEqual('ip_address', utils.get_machine_name_field(machine))

        with self.subTest('IP address and other field'):
            machine = infrastructure.AbstractMachine(ip_address='1.7.0.1', uuid='9')
            self.assertEqual('ip_address', utils.get_machine_name_field(machine))

        with self.subTest('Resolved conflict in IP address and other field'):
            machine = infrastructure.ConsolidatedAbstractMachine(
                _conflicts=['ip_address', 'uuid'],
                ip_address='1.7.0.1',
                uuid='9',
            )
            self.assertEqual('ip_address', utils.get_machine_name_field(machine))

        with self.subTest('Unresolved conflict in IP address and other field'):
            machine = infrastructure.ConsolidatedAbstractMachine(
                _conflicts=['ip_address', 'uuid'],
                ip_address=None,
                uuid='9',
            )
            self.assertEqual('ip_address', utils.get_machine_name_field(machine))

    def test_uuid(self):
        with self.subTest('Just uuid field'):
            machine = infrastructure.AbstractMachine(uuid='9')
            self.assertEqual('uuid', utils.get_machine_name_field(machine))

    def test_vm_name(self):
        with self.subTest('Just uuid field'):
            machine = infrastructure.AbstractMachine(vm_name='holodeck')
            self.assertEqual('vm_name', utils.get_machine_name_field(machine))

    def test_no_machine(self):
        machine = None
        self.assertEqual('name', utils.get_machine_name_field(machine))
