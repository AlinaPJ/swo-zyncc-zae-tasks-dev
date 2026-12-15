# %%
from taskrunner.test.factories import files_factories, sap_factories
from taskrunner.test.utils import ArangoZaeTestCase

from transformations.exceptions import IgnoranceError, ValidationError
from transformations.sap import validators


class ValidatorsTest(ArangoZaeTestCase):
    def test_validate_system_configuration(self):
        with self.subTest('Test validation of where system configuration is missing'):
            raw_data_model = self.create_raw_data_model_and_system_configuration(evidence_set_id='wrong')
            with self.assertRaisesRegex(
                ValidationError,
                f"Related SystemConfiguration does not exist for evidence set: '{raw_data_model._evidence_set_id}'",
            ):
                validators.validate_system_configuration(None, raw_data_model)

        with self.subTest('Test validation of system configuration with missing id'):
            raw_data_model = self.create_raw_data_model_and_system_configuration(system_id=None)
            with self.assertRaisesRegex(ValidationError, 'Related SystemConfiguration is missing its id or number'):
                validators.validate_system_configuration(None, raw_data_model)

        with self.subTest('Test validation of system configuration with invalid id'):
            raw_data_model = self.create_raw_data_model_and_system_configuration(system_id='abcd')
            with self.assertRaisesRegex(ValidationError, 'Related SystemConfiguration contains an id that is too long'):
                validators.validate_system_configuration(None, raw_data_model)

        with self.subTest('Test validation of system configuration with invalid number'):
            raw_data_model = self.create_raw_data_model_and_system_configuration(system_number='ddd')
            with self.assertRaisesRegex(ValidationError, "Value 'ddd' contains non-decimal characters or is empty"):
                validators.validate_system_configuration(None, raw_data_model)

    def test_is_date_or_null(self):
        values = [None, '0000-00-00', '00000000', '2024-04-20']
        for value in values:
            with self.subTest(value=value):
                validators.is_date_or_null(value, None)

    def test_is_date_or_null_invalid(self):
        values = ['00-00', '%', '3000', '2010-13-13']
        for value in values:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    validators.is_date_or_null(value, None)

    def test_is_engine_generic_id_or_ignore(self):
        for value in ['engs0000000100', 'ENGC0000001300']:
            with self.subTest(value=value):
                validators.is_engine_generic_id_or_ignore(value, None)

        for value in [None, '', '0001300', 'usrn0000000071', 'chkp000000usrd']:
            with self.subTest(value=value):
                with self.assertRaises(IgnoranceError):
                    validators.is_engine_generic_id_or_ignore(value, None)

    def create_raw_data_model_and_system_configuration(self, system_id='abc', system_number='56', evidence_set_id=None):
        evidence_set = files_factories.EvidenceSetFactory()
        raw_data_model = sap_factories.Usr02Factory(_evidence_set_id=evidence_set._id)
        sap_factories.SystemConfigurationFactory(
            sap_system_id=system_id,
            system_number=system_number,
            _evidence_set_id=evidence_set_id or evidence_set._id,
        )

        return raw_data_model
