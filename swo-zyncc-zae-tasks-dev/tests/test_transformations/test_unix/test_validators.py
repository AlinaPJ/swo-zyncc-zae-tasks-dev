# %%
from datetime import datetime, timedelta, timezone
from unittest import mock

from zae_data_models import relations

from taskrunner.test.factories import files_factories, unix_factories
from taskrunner.test.utils import ArangoZaeTestCase

from transformations.exceptions import IgnoranceError, ValidationError
from transformations.unix import validators


class ValidatorsTest(ArangoZaeTestCase):
    def test_is_dash_or_integer(self):
        values = ['0', '12', '-']
        for value in values:
            with self.subTest(value=value):
                validators.is_dash_or_integer(value, raw_data_model=None)

    def test_not_is_dash_or_integer(self):
        values = ['1.21', ' 12', 'foo', 'nul', 'three', '-12', '']
        for value in values:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    validators.is_dash_or_integer(value, raw_data_model=None)

    def test_is_combined_physical_machine_model(self):
        prtdiag_raw_data_model = unix_factories.PrtdiagFactory()
        with self.subTest('Valid machine vendor and model without related Virtinfo'):
            validators.is_combined_physical_machine_model('dell poweredge m630', prtdiag_raw_data_model)

        with self.subTest('Separated by multiple spaces and leading trailing spaces without related Virtinfo'):
            validators.is_combined_physical_machine_model('  dell   poweredge m630 ', prtdiag_raw_data_model)

        with self.subTest('Vendor and model in wrong order without related Virtinfo'):
            with self.assertRaises(ValidationError):
                validators.is_combined_physical_machine_model('poweredge m630 dell', prtdiag_raw_data_model)

        with self.subTest('Separated by something other than spaces without related Virtinfo'):
            with self.assertRaises(ValidationError):
                validators.is_combined_physical_machine_model('dell - poweredge m630', prtdiag_raw_data_model)

        with self.subTest('Invalid vendor without related Virtinfo'):
            with self.assertRaises(ValidationError):
                validators.is_combined_physical_machine_model('hal poweredge m630', prtdiag_raw_data_model)

        evidence_file = files_factories.EvidenceFileFactory()
        virtinfo_raw_data_model = unix_factories.VirtinfoFactory(domain_name='non-primary')

        self.db.save_relation(prtdiag_raw_data_model, relations.FoundIn(), evidence_file)
        self.db.save_relation(virtinfo_raw_data_model, relations.FoundIn(), evidence_file)

        with self.subTest('Invalid entry as related virtinfo does not prove primary'):
            with self.assertRaises(IgnoranceError):
                validators.is_combined_physical_machine_model('dell poweredge m630', prtdiag_raw_data_model)

        self.db.update(virtinfo_raw_data_model._id, {'domain_name': 'primary'})

        with self.subTest('Valid machine vendor and model with related Virtinfo'):
            validators.is_combined_physical_machine_model('dell poweredge m630', prtdiag_raw_data_model)

        with self.subTest('Separated by multiple spaces and leading trailing spaces with related Virtinfo'):
            validators.is_combined_physical_machine_model('  dell   poweredge m630 ', prtdiag_raw_data_model)

        with self.subTest('Vendor and model in wrong order with related Virtinfo'):
            with self.assertRaises(ValidationError):
                validators.is_combined_physical_machine_model('poweredge m630 dell', prtdiag_raw_data_model)

        with self.subTest('Separated by something other than spaces with related Virtinfo'):
            with self.assertRaises(ValidationError):
                validators.is_combined_physical_machine_model('dell - poweredge m630', prtdiag_raw_data_model)

        with self.subTest('Invalid vendor with related Virtinfo'):
            with self.assertRaises(ValidationError):
                validators.is_combined_physical_machine_model('hal poweredge m630', prtdiag_raw_data_model)

    def test_parse_alternative_datetime(self):
        values = [
            (
                datetime(2021, 12, 1, 11, 11, 11, tzinfo=timezone(timedelta(hours=-5), name='EST')),
                'Tue Dec  1 11:11:11 EST 2021',
            ),
            (datetime(2022, 7, 14, 7, 11, 50), '14-7-2022 07:11:50'),
            (datetime(2000, 1, 2, 0, 0, 0), '02-Jan-00'),
            (datetime(2000, 1, 2, 0, 0, 0), '2-JAN-00'),
        ]

        for expected, value in values:
            with self.subTest(value=value):
                self.assertEqual(expected, validators.parse_alternative_datetime(value))

        invalid_values = [
            '2010-10-10_10:10:10',
            '2000-01-02_03:04:05',
            '2000-1-2_3:4:5',
        ]
        for invalid_value in invalid_values:
            with self.subTest(invalid_value=invalid_value):
                with self.assertRaises(ValidationError):
                    validators.parse_alternative_datetime(invalid_value)


class ValidatorsDatabaseTest(ArangoZaeTestCase):
    def test_related_zonename(self):
        zoneadm = mock.Mock(_id='zoneadm_1', zonename='enterprise')

        with mock.patch.object(validators.db, 'get_related', return_value=[]):
            with self.assertRaisesRegex(ValidationError, 'no related Zonename record'):
                validators.related_zonename(zoneadm._id, zoneadm)

        with mock.patch.object(validators.db, 'get_related', return_value=[mock.Mock()]):
            validators.related_zonename(zoneadm._id, zoneadm)

    def test_related_dmidecode_type_1_indicates_physical(self):
        evidence_file = files_factories.EvidenceFileFactory()
        dmi4 = unix_factories.DmiType4DecodedValuesFactory()
        self.db.save_relation(dmi4, relations.FoundIn(), evidence_file)

        with self.subTest('No related DMI Type 1 entry'):
            with self.assertRaisesRegex(IgnoranceError, 'no related DMI Type 1'):
                validators.related_dmidecode_type_1_indicates_physical(dmi4._id, dmi4)

        dmi1 = unix_factories.DmiType1DecodedValuesFactory(
            manufacturer='lenovo',
            product_name='10aas1md00',
        )
        self.db.save_relation(dmi1, relations.FoundIn(), evidence_file)

        with self.subTest('Is not a virtual machine 2'):
            validators.related_dmidecode_type_1_indicates_physical(dmi4._id, dmi4)

        self.db.update(dmi1._id, {'manufacturer': 'xen', 'product_name': 'hvm domu'})

        with self.subTest('Is a virtual machine'):
            with self.assertRaisesRegex(IgnoranceError, 'This is a virtual machine'):
                validators.related_dmidecode_type_1_indicates_physical(dmi4._id, dmi4)

        self.db.update(dmi1._id, {'manufacturer': 'amazon ec2', 'product_name': 'c5.2xlarge'})

        with self.subTest('Is a cloud machine'):
            with self.assertRaisesRegex(IgnoranceError, 'This is a cloud machine'):
                validators.related_dmidecode_type_1_indicates_physical(dmi4._id, dmi4)

    def test_ovs_agent_log_line(self):
        evidence_file = files_factories.EvidenceFileFactory()
        ovs_agent_log1 = unix_factories.OvsAgentLogFactory(
            line="[2020-03-02 21:02:51 7006] DEBUG (service:75) async call start: migrate_vm('f8a36b3c1ef44ece8db0b7cb0b6af648', '4f06373f9e4149e4930bc9bc00eaf845', '111.11.11.111', True, False)",
        )
        ovs_agent_log2 = unix_factories.OvsAgentLogFactory(
            line='[2020-03-02 21:03:11 7007] DEBUG (base:263) async call complete: func: migrate_vm pid: 7007 status: 0 output: ',
        )
        self.db.save_relation(ovs_agent_log1, relations.FoundIn(), evidence_file)
        self.db.save_relation(ovs_agent_log2, relations.FoundIn(), evidence_file)

        with self.subTest('migration successful'):
            validators.ovs_agent_log_line(ovs_agent_log1.line, ovs_agent_log1)

        self.db.update(
            ovs_agent_log2._id,
            {
                'line': "[2020-03-02 21:03:12 7573] DEBUG (service:75) async call start: migrate_vm('e848a21759b547f4b2fc08d40b3a4171', '3f037815e42c47fc9c771f5cf02deb65', '111.11.11.111', True, False)",
            },
        )

        with self.subTest('No matching line found'):
            with self.assertRaises(ValidationError):
                validators.ovs_agent_log_line(ovs_agent_log1.line, ovs_agent_log1)

    def test_is_alphanumeric_including_dots(self):
        values = [
            'bashir',
            'ds9',
            '1701',
            '50893.5',
            '1.7.0.1',
        ]
        for value in values:
            with self.subTest(value=value):
                validators.is_alphanumeric_including_dots(value, None)

        invalid_values = [
            '',
            '.',
            '.bashir',
            'bashir.',
            '1701-A',
        ]
        for invalid_value in invalid_values:
            with self.subTest(invalid_value=invalid_value):
                with self.assertRaises(ValidationError):
                    validators.is_alphanumeric_including_dots(invalid_value, None)
