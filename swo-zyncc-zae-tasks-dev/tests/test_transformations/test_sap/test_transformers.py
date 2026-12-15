# %%
from datetime import UTC, date, datetime

from taskrunner.test.factories import sap_factories
from taskrunner.test.utils import ArangoZaeTestCase

from transformations.sap import transformers


class TransformersTest(ArangoZaeTestCase):
    def test_get_oldest_sap_measurement_date(self):
        with self.subTest('No MeasurementInformation'):
            today = datetime.now(UTC).date()
            self.assertEqual(
                today,
                transformers.get_oldest_sap_measurement_date().date(),
            )

        sap_factories.MeasurementInformationFactory(
            measurement_date='20220603',
        )
        self.clear_caches()

        with self.subTest('Single MeasurementInformation'):
            self.assertEqual(
                date(2022, 6, 3),
                transformers.get_oldest_sap_measurement_date().date(),
            )

        sap_factories.MeasurementInformationFactory(
            measurement_date='19900101',
        )
        sap_factories.MeasurementInformationFactory(
            measurement_date='20230709',
        )
        self.clear_caches()

        with self.subTest('Multiple MeasurementInformations'):
            self.assertEqual(
                date(1990, 1, 1),
                transformers.get_oldest_sap_measurement_date().date(),
            )
