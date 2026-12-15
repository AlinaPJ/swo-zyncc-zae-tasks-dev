from unittest import mock

from zae_data_models import infrastructure, relations

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.test.factories import infrastructure_factories
from taskrunner.test.utils import ArangoZaeTestCase

from consolidation import consolidation_log
from consolidation.consolidation import combine_groups_with_overlap


class ConsolidationLogTest(ArangoZaeTestCase):
    def test_record_to_inspect_is_blank(self):
        self.assertEqual(
            '',
            consolidation_log.RECORD_TO_INSPECT,
        )

    def test_flatten_sections(self):
        self.assertCountEqual(
            [
                {'name': 'jules'},
                {'name': 'crusher'},
                {'name': 'jean luc picard'},
            ],
            consolidation_log.flatten_sections(
                [
                    {
                        'name': 'bashir',
                        'subsections': [
                            {'name': 'jules'},
                        ],
                    },
                    {'name': 'crusher'},
                    {
                        'name': 'picard',
                        'subsections': [
                            {
                                'name': 'jean luc',
                                'subsections': [
                                    {'name': 'jean luc picard'},
                                ],
                            },
                        ],
                    },
                ],
            ),
        )

    def test_consolidation_log(self):
        with self.subTest('record to inspect does not exist'):
            with self.assertRaises(ObjectDoesNotExist):
                consolidation_log.get_consolidation_groups_for_record(
                    [],
                    'infrastructure_abstract_machine/0111asdf',
                )

        machine_1, machine_2, machine_3 = infrastructure_factories.AbstractMachineFactory.create_batch(3)
        consolidated_machine_1 = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            _id=f'consolidated_{machine_1._id}',
        )
        self.db.save_relation(consolidated_machine_1, relations.Consolidates(), machine_1)
        self.db.save_relation(consolidated_machine_1, relations.Consolidates(), machine_2)
        self.db.save_relation(consolidated_machine_1, relations.Consolidates(), machine_3)
        sections = [
            {
                'name': 'bashir',
                'consolidated_groups': [
                    [machine_2._id, machine_3._id],
                    ['infrastructure_abstract_machine/0111asdf', 'infrastructure_abstract_machine/0222qwer'],
                ],
            },
            {
                'name': 'crusher',
                'consolidated_groups': [
                    [machine_1._id, machine_2._id],
                ],
            },
            {
                'name': 'phlox',
                'consolidated_groups': [
                    ['something_else/0111asdf', 'something_else/0222qwer'],
                ],
            },
        ]
        result = consolidation_log.get_consolidation_groups_for_record(
            sections,
            machine_1._id,
        )
        with self.subTest('only relevant sections are returned and sections only contain relevant groups'):
            self.assertCountEqual(
                [
                    {
                        'name': 'bashir',
                        'groups': [
                            [machine_2._id, machine_3._id],
                        ],
                    },
                    {
                        'name': 'crusher',
                        'groups': [
                            [machine_1._id, machine_2._id],
                        ],
                    },
                ],
                result,
            )

        with self.subTest('consolidated_ prefix always removed from record_id'):
            with mock.patch.object(consolidation_log.db, 'get') as mock_db_get:
                mock_db_get.return_value = machine_1
                consolidation_log.get_consolidation_groups_for_record([], consolidated_machine_1._id)
                mock_db_get.assert_called_once_with(
                    infrastructure.AbstractMachine,
                    _id=machine_1._id,
                )

    def test_combine_groups_with_overlap(self) -> None:
        with self.subTest('No groups with overlap'):
            groups = [
                {'bashir', 'crusher'},
                {'julian', 'beverly'},
            ]
            expected_groups = [
                {'bashir', 'crusher'},
                {'julian', 'beverly'},
            ]
            self.assertCountEqual(
                expected_groups,
                combine_groups_with_overlap(groups),
            )

        with self.subTest('All groups have some overlap with another group'):
            groups = [
                {'bashir', 'crusher'},
                {'bashir', 'emh'},
                {'emh', 'phlox'},
                {'bones', 'phlox'},
            ]
            expected_groups = [
                {'bashir', 'crusher', 'emh', 'phlox', 'bones'},
            ]
            self.assertCountEqual(
                expected_groups,
                combine_groups_with_overlap(groups),
            )

        with self.subTest('Some groups have overlap, some dont'):
            groups = [
                {'bashir', 'crusher'},
                {'beverly', 'bashir'},
                {'emh', 'phlox'},
                {'bones', 'phlox'},
                {'katherine', 'pulaski'},
            ]
            expected_groups = [
                {'bashir', 'beverly', 'crusher'},
                {'bones', 'emh', 'phlox'},
                {'katherine', 'pulaski'},
            ]
            self.assertCountEqual(
                expected_groups,
                combine_groups_with_overlap(groups),
            )

        with self.subTest('Can also group other types of objects'):
            model_groups = [
                {infrastructure.Database(_id='bashir'), infrastructure.Database(_id='crusher')},
                {infrastructure.Database(_id='beverly'), infrastructure.Database(_id='bashir')},
                {infrastructure.Database(_id='emh'), infrastructure.Database(_id='phlox')},
                {infrastructure.Database(_id='bones'), infrastructure.Database(_id='phlox')},
                {infrastructure.Database(_id='katherine'), infrastructure.Database(_id='pulaski')},
            ]
            expected_model_groups = [
                {
                    infrastructure.Database(_id='bashir'),
                    infrastructure.Database(_id='beverly'),
                    infrastructure.Database(_id='crusher'),
                },
                {
                    infrastructure.Database(_id='bones'),
                    infrastructure.Database(_id='emh'),
                    infrastructure.Database(_id='phlox'),
                },
                {infrastructure.Database(_id='katherine'), infrastructure.Database(_id='pulaski')},
            ]
            self.assertCountEqual(
                expected_model_groups,
                combine_groups_with_overlap(model_groups),
            )
