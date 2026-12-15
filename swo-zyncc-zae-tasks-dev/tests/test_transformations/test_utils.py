# %%
import copy

from types import SimpleNamespace

from zae_data_models import oracle_db

from taskrunner.task_utils.impacts import Impact
from taskrunner.test.factories import files_factories, oracle_db_factories
from taskrunner.test.utils import ArangoZaeTestCase, ZaeTestCase

from inventory.bibliography import Bib
from transformations import exceptions, utils


def noop(*args, **kwargs):
    """Do nothing."""


def return_messages(*args, **kwargs):
    return ['Doctor Van Gogh']


def raise_ignorance(*args, **kwargs):
    raise exceptions.IgnoranceError('This is an ignorance error')


def raise_validation(*args, **kwargs):
    raise exceptions.ValidationError('This is a validation error')


def raise_transformer(*args, **kwargs):
    raise exceptions.TransformerError('This is a transformer error')


def raise_loader(*args, **kwargs):
    raise exceptions.LoaderError('This is a loader error')


def raise_transformation(*args, **kwargs):
    raise exceptions.TransformationError('This is a transformation error')


def raise_other_exception(*args, **kwargs):
    raise RuntimeError('This is unexpected')


class EscapeKeysTests(ZaeTestCase):
    def test_escape_keys(self):
        with self.subTest('Empty lookup table'):
            self.assertEqual({}, utils.escape_keys({}))

        with self.subTest('Lookup table with nothing to escape'):
            table = {'bashir': {'name': 'julian'}}
            self.assertEqual(table, utils.escape_keys(table))

        with self.subTest('Lookup table with values to escape'):
            self.assertEqual(
                {r'1\.7\.0\.1': {'name': 'enterprise'}},
                utils.escape_keys({'1.7.0.1': {'name': 'enterprise'}}),
            )

        with self.subTest('Sort entries by original key length'):
            self.assertEqual(
                {
                    r'NCC\-74656': {'name': 'voyager'},
                    r'NCC\-1701': {'name': 'enterprise'},
                    r'1\.7\.0\.1': {'name': 'enterprise'},
                },
                utils.escape_keys(
                    {
                        'NCC-74656': {'name': 'voyager'},
                        '1.7.0.1': {'name': 'enterprise'},
                        'NCC-1701': {'name': 'enterprise'},
                    },
                ),
            )


class ProcessRawDataTests(ArangoZaeTestCase):
    def test_empty_catalog(self):
        results = utils.process_raw_data([])
        self.assertEqual([], results)

    def test_process_raw_data(self):
        raw_data = oracle_db_factories.VInstanceFactory(host_name=None, instance_name=None)
        base_catalog = {
            'name': 'Doctor Bashir, I Presume',
            'model_class': oracle_db.VInstance,
            'loader': noop,
        }

        with self.subTest('No matching objects'):
            catalog = [
                {
                    **base_catalog,
                    'filters': {
                        'host_name__ne': None,
                    },
                },
            ]
            results = utils.process_raw_data(copy.deepcopy(catalog))
            self.assertEqual(0, results[0]['counts']['total_extracted_objects'])
            self.assertEqual(Impact.SUCCESS, results[0]['impact'])
            self.assertEqual(['No data found for this section'], results[0]['messages'])

        with self.subTest('Everything is valid, transformed, and loaded'):
            catalog = [
                {
                    **base_catalog,
                },
            ]
            results = utils.process_raw_data(copy.deepcopy(catalog))
            self.assertEqual(1, results[0]['counts']['total_extracted_objects'])
            self.assertEqual(1, results[0]['counts']['transformed'])
            self.assertEqual(Impact.SUCCESS, results[0]['impact'])
            self.assertEqual([], results[0]['messages'])

        with self.subTest('Validator returned messages but not invalid'):
            catalog = [
                {
                    **base_catalog,
                    'validators': {
                        'host_name': return_messages,
                    },
                },
            ]
            results = utils.process_raw_data(copy.deepcopy(catalog))
            self.assertEqual(1, results[0]['counts']['total_extracted_objects'])
            self.assertEqual(1, results[0]['counts']['transformed'])
            self.assertEqual(Impact.WARNING, results[0]['impact'])
            self.assertEqual(['Doctor Van Gogh'], results[0]['messages'])

        with self.subTest('Value on a field indicates it can be ignored'):
            catalog = [
                {
                    **base_catalog,
                    'filters': {},
                    'validators': {
                        'host_name': raise_ignorance,
                    },
                    'transformers': {},
                },
            ]
            results = utils.process_raw_data(copy.deepcopy(catalog))
            self.assertEqual(1, results[0]['counts']['total_extracted_objects'])
            self.assertEqual(1, results[0]['counts']['ignorance_error'])
            self.assertEqual(Impact.SUCCESS, results[0]['impact'])
            self.assertEqual([], results[0]['messages'])

        with self.subTest('Validator messages are not included for ignored'):
            catalog = [
                {
                    **base_catalog,
                    'validators': {
                        'host_name': return_messages,
                        'instance_name': raise_ignorance,
                    },
                },
            ]
            results = utils.process_raw_data(copy.deepcopy(catalog))
            self.assertEqual(1, results[0]['counts']['total_extracted_objects'])
            self.assertEqual(1, results[0]['counts']['ignorance_error'])
            self.assertEqual(Impact.SUCCESS, results[0]['impact'])
            self.assertEqual([], results[0]['messages'])

        with self.subTest('Invalid value on a field'):
            catalog = [
                {
                    **base_catalog,
                    'validators': {
                        'host_name': raise_validation,
                    },
                },
            ]
            results = utils.process_raw_data(copy.deepcopy(catalog))
            self.assertEqual(1, results[0]['counts']['total_extracted_objects'])
            self.assertEqual(1, results[0]['counts']['validation_error'])
            self.assertEqual(Impact.ERROR, results[0]['impact'])
            self.assertEqual(1, len(results[0]['messages']))

        with self.subTest('Ignorance error wins over validation error'):
            catalog = [
                {
                    **base_catalog,
                    'validators': {
                        'host_name': raise_validation,
                        'instance_name': raise_ignorance,
                    },
                },
            ]
            results = utils.process_raw_data(copy.deepcopy(catalog))
            self.assertEqual(1, results[0]['counts']['total_extracted_objects'])
            self.assertEqual(1, results[0]['counts']['ignorance_error'])
            self.assertEqual(0, results[0]['counts']['validation_error'])
            self.assertEqual(Impact.SUCCESS, results[0]['impact'])
            self.assertEqual([], results[0]['messages'])

        with self.subTest('Error in transformation of value on a field'):
            catalog = [
                {
                    **base_catalog,
                    'transformers': {
                        'host_name': raise_transformer,
                    },
                },
            ]
            results = utils.process_raw_data(copy.deepcopy(catalog))
            self.assertEqual(1, results[0]['counts']['total_extracted_objects'])
            self.assertEqual(1, results[0]['counts']['transformer_error'])
            self.assertEqual(Impact.ERROR, results[0]['impact'])
            self.assertEqual(1, len(results[0]['messages']))

        with self.subTest('Ignorance error wins over transformation error'):
            catalog = [
                {
                    **base_catalog,
                    'transformers': {
                        'host_name': raise_transformer,
                        'instance_name': raise_ignorance,
                    },
                },
            ]
            results = utils.process_raw_data(copy.deepcopy(catalog))
            self.assertEqual(1, results[0]['counts']['total_extracted_objects'])
            self.assertEqual(1, results[0]['counts']['ignorance_error'])
            self.assertEqual(0, results[0]['counts']['transformer_error'])
            self.assertEqual(Impact.SUCCESS, results[0]['impact'])
            self.assertEqual([], results[0]['messages'])

        with self.subTest('Error in loader'):
            catalog = [
                {
                    **base_catalog,
                    'loader': raise_loader,
                },
            ]
            results = utils.process_raw_data(copy.deepcopy(catalog))
            self.assertEqual(1, results[0]['counts']['total_extracted_objects'])
            self.assertEqual(1, results[0]['counts']['loader_error'])
            self.assertEqual(Impact.ERROR, results[0]['impact'])
            self.assertEqual(1, len(results[0]['messages']))

        with self.subTest('Transformation error during loading'):
            catalog = [
                {
                    **base_catalog,
                    'loader': raise_transformation,
                },
            ]
            results = utils.process_raw_data(copy.deepcopy(catalog))
            self.assertEqual(1, results[0]['counts']['total_extracted_objects'])
            self.assertEqual(1, results[0]['counts']['loader_error'])
            self.assertEqual(Impact.ERROR, results[0]['impact'])
            self.assertEqual(1, len(results[0]['messages']))

        with self.subTest('Handling of unhandled error'):
            catalog = [
                {
                    **base_catalog,
                    'validators': {
                        'host_name': raise_other_exception,
                    },
                },
            ]
            results = utils.process_raw_data(copy.deepcopy(catalog))
            self.assertEqual(1, results[0]['counts']['total_extracted_objects'])
            self.assertEqual(Impact.ERROR, results[0]['impact'])
            self.assertEqual('unhandled_error', results[0]['status'])
            self.assertIn(raw_data._id, results[0]['messages'][0], msg='Message contains useful context')


class ScrubTransformationsTest(ZaeTestCase):
    def test_scrub_transformations_inplace(self):
        transformations = [
            {
                'name': 'Julian Bashir',
                'model_class': oracle_db.VInstance,
                'filters': {},
                'validators': {},
                'transformers': {},
                'loader': noop,
            },
        ]
        utils.scrub_transformations(transformations)
        expected = [
            {
                'name': 'Julian Bashir',
                'model_class': oracle_db.VInstance,
                'filters': {},
            },
        ]
        self.assertEqual(expected, transformations)

    def test_scrub_transformations_nothing_to_scrub(self):
        transformations = [
            {
                'name': 'Julian Bashir',
            },
        ]
        utils.scrub_transformations(transformations)
        expected = [
            {
                'name': 'Julian Bashir',
            },
        ]
        self.assertEqual(expected, transformations)


class GetFromSameEvidenceSetTest(ArangoZaeTestCase):
    def test_get_from_same_evidence_set(self):
        evidence_set = files_factories.EvidenceSetFactory()
        other_evidence_set = files_factories.EvidenceSetFactory()

        instance = oracle_db_factories.VInstanceFactory(host_name='bashir', _evidence_set_id=evidence_set._id)
        same_set_instance = oracle_db_factories.VInstanceFactory(host_name='crusher', _evidence_set_id=evidence_set._id)
        # Other reference_key
        oracle_db_factories.VInstanceFactory(
            host_name='crusher',
            _evidence_set_id=evidence_set._id,
            _reference_key={'machine': 'enterprise'},
        )
        # Other evidence set
        oracle_db_factories.VInstanceFactory(
            host_name='crusher',
            _evidence_set_id=other_evidence_set._id,
        )

        with self.subTest('Select all instances from same evidence set'):
            self.assertCountEqual(
                [instance, same_set_instance],
                utils.get_from_same_evidence_set(instance, oracle_db.VInstance),
            )

        with self.subTest('Filter to select only one of the instances'):
            self.assertEqual(
                [same_set_instance],
                utils.get_from_same_evidence_set(instance, oracle_db.VInstance, host_name='crusher'),
            )

        same_set_options = oracle_db_factories.VOptionFactory(_evidence_set_id=evidence_set._id)
        # Other evidence set
        oracle_db_factories.VOptionFactory(_evidence_set_id=other_evidence_set._id)

        with self.subTest('Select object in a different table from same evidence set'):
            self.assertEqual([same_set_options], utils.get_from_same_evidence_set(instance, oracle_db.VOption))


class SentinelTest(ZaeTestCase):
    def test_init(self):
        with self.subTest('Must provide a str name'):
            with self.assertRaises(ValueError):
                utils.Sentinel(1)

    def test_eq(self):
        with self.subTest('Sentinels with same name are equal'):
            self.assertEqual(utils.Sentinel('enterprise'), utils.Sentinel('enterprise'))

        with self.subTest('Sentinels with same name are not identical'):
            self.assertIsNot(utils.Sentinel('enterprise'), utils.Sentinel('enterprise'))

        with self.subTest('Sentinels with different name are not equal'):
            self.assertNotEqual(utils.Sentinel('enterprise'), utils.Sentinel('defiant'))

    def test_hash(self):
        with self.subTest('Sentinel can be used as key in dictionary'):
            lookup = {utils.Sentinel('enterprise'): '1701'}
            self.assertEqual('1701', lookup[utils.Sentinel('enterprise')])

    def test_copy(self):
        enterprise = utils.Sentinel('enterprise')

        with self.subTest('A copied Sentinel is still equal to the original'):
            self.assertEqual(enterprise, copy.copy(enterprise))

        with self.subTest('A deepcopied Sentinel is still equal to the original'):
            self.assertEqual(enterprise, copy.deepcopy(enterprise))

    def test_referencing(self):
        picard = utils.Sentinel('picard')

        with self.subTest('With list of Bibs'):
            self.assertIs(
                picard,
                picard | [Bib.APACHE_HTTP_SERVER, Bib.BROADCOM_ADOPTS_OPENJDK_8u212],
            )

        with self.subTest('With non-list Bib'):
            with self.assertRaisesRegex(TypeError, 'References must be a list of Bibs'):
                picard | Bib.APACHE_HTTP_SERVER

        with self.subTest('With non-list non-Bib'):
            with self.assertRaisesRegex(TypeError, 'References must be a list of Bibs'):
                picard | 'https://www.imdb.com/title/tt0253754/'

        with self.subTest('With list containing non-Bib'):
            with self.assertRaisesRegex(TypeError, 'All items in references must be Bibs'):
                picard | [Bib.BROADCOM_ADOPTS_OPENJDK_8u212, 'https://www.imdb.com/title/tt0253754/']


class CountDelimitersTest(ZaeTestCase):
    def test_count_delimiters(self):
        with self.subTest('Empty string of delimiters returns zero'):
            self.assertEqual(0, utils.count_delimiters('1.2.3.4.5.6.7', ''))

        with self.subTest('Count single delimiter'):
            self.assertEqual(6, utils.count_delimiters('1.2.3.4.5.6.7', '.'))

        with self.subTest('Count multiple delimiters'):
            self.assertEqual(3, utils.count_delimiters('1.2/3 4', './ '))

        with self.subTest('Does not count same delimiter twice'):
            self.assertEqual(1, utils.count_delimiters('1.2', '..'))

        with self.subTest('Works with other iterables of delimiters'):
            self.assertEqual(3, utils.count_delimiters('1.2/3 4', ['.', '/', ' ']))
            self.assertEqual(3, utils.count_delimiters('1.2/3 4', {'.', '/', ' '}))

        with self.subTest('Other empty iterables return zero'):
            self.assertEqual(0, utils.count_delimiters('1.2/3 4', []))
            self.assertEqual(0, utils.count_delimiters('1.2/3 4', set()))

        with self.subTest('Other iterables containing longer delimiters count occurrences of that delimiter'):
            self.assertEqual(1, utils.count_delimiters('windows server 2021 r2', ['2021']))
            self.assertEqual(2, utils.count_delimiters('windows server 2021 r2', ['2021', 'r2']))
            self.assertEqual(2, utils.count_delimiters('windows server 2021 r2', {'2021', 'r2'}))


class AppendDomainNameTest(ZaeTestCase):
    def test_missing_domain_attribute_leaves_machine_name_unchanged(self):
        self.assertEqual('host', utils.append_domain_name('host', object(), 'domain'))

    def test_domain_is_appended_to_bare_machine_name(self):
        raw_data_model = SimpleNamespace(domain='example.com')

        self.assertEqual('host.example.com', utils.append_domain_name('host', raw_data_model, 'domain'))


class FindValidIpReconstructionsTests(ZaeTestCase):
    def test_unique_reconstruction(self):
        with self.subTest('Standard private IP'):
            valid_ip_list = [
                '1.0.101.210',
                '10.10.1.210',
                '10.10.12.10',
                '10.10.121.0',
                '10.101.2.10',
                '10.101.21.0',
                '101.0.1.210',
                '101.0.12.10',
                '101.0.121.0',
            ]
            self.assertEqual(valid_ip_list, utils.find_valid_ip_reconstructions('10101210'))

        with self.subTest('All octets at maximum value'):
            self.assertEqual(['255.255.255.255'], utils.find_valid_ip_reconstructions('255255255255'))

        with self.subTest('Minimum single-digit octets'):
            self.assertEqual(['1.1.1.1'], utils.find_valid_ip_reconstructions('1111'))

        with self.subTest('All-zero address'):
            self.assertEqual(['0.0.0.0'], utils.find_valid_ip_reconstructions('0000'))

    def test_ambiguous_reconstruction(self):
        with self.subTest('Multiple valid parses exist'):
            results = utils.find_valid_ip_reconstructions('11111')
            self.assertGreater(len(results), 1)

    def test_no_valid_reconstruction(self):
        with self.subTest('Empty string'):
            self.assertEqual([], utils.find_valid_ip_reconstructions(''))

        with self.subTest('Too few digits to form 4 octets'):
            self.assertEqual([], utils.find_valid_ip_reconstructions('111'))

        with self.subTest('All octets exceed 255'):
            self.assertEqual([], utils.find_valid_ip_reconstructions('256256256256'))

        with self.subTest('Non-digit characters'):
            self.assertEqual([], utils.find_valid_ip_reconstructions('abc'))

        with self.subTest('IP with dots already present (non-digit separator)'):
            self.assertEqual([], utils.find_valid_ip_reconstructions('10.10.12.10'))

    def test_leading_zeros_rejected(self):
        with self.subTest('Segment with leading zero is not a valid octet'):
            # '01.01.01.01' would require leading zeros — not valid
            results = utils.find_valid_ip_reconstructions('01010101')
            for ip in results:
                for octet in ip.split('.'):
                    self.assertFalse(len(octet) > 1 and octet[0] == '0')
