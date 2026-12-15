# %%
from zae_data_models import files, oracle_db, relations

from taskrunner.test.utils import ArangoZaeTestCase

from transformations.exceptions import ValidationError
from transformations.oracle_db import validators


class ValidatorsTest(ArangoZaeTestCase):
    def test_is_standard_database_version(self):
        values = ['11.11.11.11.11', '12.0.1.2.0']
        for value in values:
            with self.subTest(value=value):
                validators.is_standard_database_version(value, None)

    def test_not_is_standard_database_version(self):
        values = ['11.11.11', '12.0.1.2e', 'latest']
        for value in values:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    validators.is_standard_database_version(value, None)

    def test_host_name_is_same_in_vinstance_and_gvinstance(self):
        evidence_file = files.EvidenceFile(path='')

        common_fields = {
            '_evidence_set_id': 'files_evidence_set/1',
            '_reference_key': {
                'MACHINE_ID': 'bashir',
                'DB_NAME': 'katherine',
                'TIMESTAMP': '2023-20-12_:12:12',
                'INSTANCE_NAME': 'KATHERINE',
            },
            'instance_name': 'katherine',
        }

        v_instance = oracle_db.VInstance(**common_fields, host_name='uss.voyager')
        self.db.save_relation(v_instance, relations.FoundIn(), evidence_file)

        gv_instance = oracle_db.GvInstance(**common_fields, host_name='cerritos')
        self.db.save_relation(gv_instance, relations.FoundIn(), evidence_file)

        with self.subTest('Host name differs, and GvInstance host name has no domain'):
            with self.assertRaises(ValidationError):
                validators.check_host_name(gv_instance.host_name, raw_data_model=gv_instance)

        gv_instance = oracle_db.GvInstance(**common_fields, host_name='uss.defiant')
        self.db.save_relation(gv_instance, relations.FoundIn(), evidence_file)

        with self.subTest('GvInstance host_name has different domain name'):
            with self.assertRaises(ValidationError):
                validators.check_host_name(gv_instance.host_name, raw_data_model=gv_instance)

        gv_instance = oracle_db.GvInstance(**common_fields, host_name='uss.voyager')
        self.db.save_relation(gv_instance, relations.FoundIn(), evidence_file)

        with self.subTest('Host names are same'):
            validators.check_host_name(gv_instance.host_name, raw_data_model=gv_instance)

        gv_instance.host_name = 'uss'
        self.db.update(gv_instance._id, {'host_name': 'uss'})

        with self.subTest('Host name in GvInstance has same name but is missing domain name'):
            validators.check_host_name(gv_instance.host_name, raw_data_model=gv_instance)

    def test_host_name_ip_is_same_in_vinstance_and_gvinstance(self):
        evidence_file = files.EvidenceFile(path='')

        common_fields = {
            '_evidence_set_id': 'files_evidence_set/1',
            '_reference_key': {
                'MACHINE_ID': 'bashir',
                'DB_NAME': 'katherine',
                'TIMESTAMP': '2023-20-12_:12:12',
                'INSTANCE_NAME': 'KATHERINE',
            },
            'instance_name': 'katherine',
        }

        v_instance = oracle_db.VInstance(**common_fields, host_name='192.10.1.1')
        self.db.save_relation(v_instance, relations.FoundIn(), evidence_file)

        gv_instance = oracle_db.GvInstance(**common_fields, host_name='1.7.0.1')
        self.db.save_relation(gv_instance, relations.FoundIn(), evidence_file)

        with self.subTest('No GvInstance matching VInstance host name'):
            with self.assertRaises(ValidationError):
                validators.check_host_name(gv_instance.host_name, raw_data_model=gv_instance)

        gv_instance = oracle_db.GvInstance(**common_fields, host_name='192.10.1.1')
        self.db.save_relation(gv_instance, relations.FoundIn(), evidence_file)

        with self.subTest('GvInstance and VInstance have matching host names'):
            validators.check_host_name(gv_instance.host_name, raw_data_model=gv_instance)
