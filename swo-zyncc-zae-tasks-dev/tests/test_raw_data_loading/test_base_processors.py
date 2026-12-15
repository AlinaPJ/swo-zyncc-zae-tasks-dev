# %%
from textwrap import dedent

import pandas

from zae_data_models import files, generic, relations, vmw_pcli

from taskrunner.test.utils import SimpleArangoZaeTestCase

from raw_data_loading import base_processors
from raw_data_loading.exceptions import MappingKeyNotFoundError, ProcessingError
from shared import raw_paths as paths


class BaseProcessorsTest(SimpleArangoZaeTestCase):
    def test_noop(self):
        self.assertIsNone(base_processors.noop())
        self.assertIsNone(base_processors.noop(*list(range(10))))
        self.assertIsNone(base_processors.noop(*list(range(10)), foo='bar'))

    def test_save_raw_model_with_mapping(self):
        mapping = {
            'OWNER': 'owner',
            'SEGMENT_TYPE': 'object_type',
            'SEGMENT_NAME': 'object_name',
        }
        evidence_set = files.EvidenceSet(path='')
        file_obj = files.EvidenceFile(name='test_evidence.csv')
        self.db.save_relation(evidence_set, relations.Contains(), file_obj)

        data_lines = [
            {
                'OWNER': 'joop',
                'SEGMENT_TYPE': 'foo',
                'SEGMENT_NAME': 'segname',
                'SOME_OTHER': 'entry',
            },
        ]
        base_processors.save_lines_to_model_with_mapping(data_lines, file_obj, generic.ProcessedMetadata, mapping)

        path_to_evidence_file = paths.compose_field(paths.RawDataModel.to_evidence_file, '_id')
        all_processed_metadata = self.db.filter(generic.ProcessedMetadata, **{path_to_evidence_file: file_obj._id})
        self.assertEqual(1, len(all_processed_metadata))
        self.assertEqual('foo', all_processed_metadata[0].object_type)

        with self.assertRaises(MappingKeyNotFoundError):
            base_processors.save_lines_to_model_with_mapping(
                data_lines,
                file_obj,
                generic.ProcessedMetadata,
                {'LOCATION': 'nowhere'},
            )

    def test_save_data_to_model_with_mapping(self):
        mapping = {
            'OWNER': 'owner',
            'SEGMENT_TYPE': 'object_type',
            'SEGMENT_NAME': 'object_name',
        }
        evidence_set = files.EvidenceSet(path='')
        file_obj = files.EvidenceFile(name='test_evidence.csv')
        self.db.save_relation(evidence_set, relations.Contains(), file_obj)

        data = pandas.DataFrame(
            [
                {'OWNER': 'joop', 'SEGMENT_TYPE': 'foo', 'SEGMENT_NAME': 'segname', 'SOME_OTHER': 'entry'},
            ],
        )
        base_processors.save_data_to_model_with_mapping(data, file_obj, generic.ProcessedMetadata, mapping)

        path_to_evidence_file = paths.compose_field(paths.RawDataModel.to_evidence_file, '_id')
        all_processed_metadata = self.db.filter(generic.ProcessedMetadata, **{path_to_evidence_file: file_obj._id})
        self.assertEqual(1, len(all_processed_metadata))
        self.assertEqual('foo', all_processed_metadata[0].object_type)

    def test_save_line_to_model_with_mapping(self):
        mapping = {
            'VMName': 'name',
            'VMGuestHostName': 'extension_data_guest_hostname',
            'VMGuestOS': 'guest_os_full_name',
            'VMIPAddress': 'extension_data_guest_ipaddress',
        }
        evidence_set = files.EvidenceSet(path='')
        evidence_file = files.EvidenceFile(name='test_evidence.csv')
        self.db.save_relation(evidence_set, relations.Contains(), evidence_file)

        line = {
            'VMName': 'Julian',
            'VMGuestHostName': 'Bashir',
            'VMGuestOS': '',
            'VMIPAddress': '1.7.0.1',
        }

        expected = {
            'name': 'Julian',
            'extension_data_guest_hostname': 'Bashir',
            'extension_data_guest_ipaddress': '1.7.0.1',
        }

        with self.subTest('Save line to model with mapping, include empty values'):
            raw_model = base_processors.save_line_to_model_with_mapping(
                line,
                evidence_file,
                vmw_pcli.Virtualmachine,
                mapping,
                exclude_empty_values=False,
            )
            self.assertEqual(expected, raw_model.dict(include=expected.keys()))
            self.assertEqual('', raw_model.guest_os_full_name)

        with self.subTest('Save line to model with mapping, exclude empty values'):
            raw_model = base_processors.save_line_to_model_with_mapping(
                line,
                evidence_file,
                vmw_pcli.Virtualmachine,
                mapping,
                exclude_empty_values=True,
            )
            self.assertEqual(expected, raw_model.dict(include=expected.keys()))
            self.assertIsNone(raw_model.guest_os_full_name)

    def test_read_key_space_value(self):
        mapping = {
            'station': 'ds',
            'quad': 'quadrant',
        }

        with self.subTest('Nothing'):
            self.assertEqual({}, base_processors.read_key_space_value('', mapping))

        with self.subTest('Space separated data'):
            self.assertEqual(
                {
                    'ds': '9',
                    'quadrant': 'alpha',
                },
                base_processors.read_key_space_value(
                    dedent(
                        """
                        station 9
                        quad alpha
                        """,
                    ),
                    mapping,
                ),
            )

        with self.subTest('Tab separated data'):
            self.assertEqual(
                {
                    'ds': '9',
                    'quadrant': 'alpha',
                },
                base_processors.read_key_space_value(
                    dedent(
                        """
                        station\t9
                        quad\talpha
                        """,
                    ),
                    mapping,
                ),
            )

        with self.subTest('Unmapped keys are ignored'):
            self.assertEqual(
                {},
                base_processors.read_key_space_value(
                    dedent(
                        """
                        ds 9
                        quadrant alpha
                        """,
                    ),
                    mapping,
                ),
            )

    def test_process_csv_with_header(self):
        match = {
            'header': 'Bla,Foo',
            'body': dedent(
                """
                2,He
                1,Man
                """,
            ).strip(),
        }

        expected = [
            {'Bla': '2', 'Foo': 'He'},
            {'Bla': '1', 'Foo': 'Man'},
        ]
        data = list(base_processors.process_csv_with_header(match))
        self.assertEqual(expected, data)

    def test_chunk_string(self):
        with self.subTest('Nothing'):
            self.assertEqual([], list(base_processors.chunk_string('', [])))

        with self.subTest('Simple case'):
            self.assertEqual(['FOO', 'BAR'], list(base_processors.chunk_string('FOO  BAR ', [5, 4])))

        with self.subTest('With a delimiter which is also removed from the result'):
            self.assertEqual(['FOO', 'BAR'], list(base_processors.chunk_string('FOO |BAR ', [5, 4], delimiter='|')))

        with self.subTest('With trailing spaces'):
            self.assertEqual(['FOO', 'BAR', 'BAZ'], list(base_processors.chunk_string('FOO  BAR  BAZ    ', [5, 4])))

    def test_read_table(self):
        expected = pandas.DataFrame(
            columns=['bashir', 'crusher', 'emh', 'mccoy'],
            data=[['julian', 'beverly', None, 'leonard']],
            dtype=str,
        )

        with self.subTest('basic table'):
            data = base_processors.read_table(
                header='bashir crusher emh mccoy  ',
                column_format='====== ======= === =======',
                body='julian beverly     leonard',
            )
            pandas.testing.assert_frame_equal(expected, data)

        with self.subTest('basic table with blank line'):
            data = base_processors.read_table(
                header='bashir crusher emh mccoy  ',
                column_format='====== ======= === =======',
                body='\njulian beverly     leonard',
            )
            pandas.testing.assert_frame_equal(expected, data)

        with self.subTest('alternate format characters'):
            data = base_processors.read_table(
                header='bashir crusher emh mccoy  ',
                column_format='++++++ aaaaaaa mk1 ^%$!@_/',
                body='julian beverly     leonard',
            )
            pandas.testing.assert_frame_equal(expected, data)

        with self.subTest('thick delimiter'):
            data = base_processors.read_table(
                header='bashir   crusher    emh   mccoy   ',
                column_format='======///========///===///========',
                body='julian   beverly          leonard ',
                delimiter='///',
            )
            pandas.testing.assert_frame_equal(expected, data)

        with self.subTest('provide alternate column names'):
            data = base_processors.read_table(
                header='Bashir Crusher EMH McCoy  ',
                column_format='====== ======= === =======',
                body='julian beverly     leonard',
                column_names=['bashir', 'crusher', 'emh', 'mccoy'],
            )
            pandas.testing.assert_frame_equal(expected, data)

        with self.subTest('skip header not indicated by format'):
            data = base_processors.read_table(
                header='Bashir Crusher EMH McCoy  ',
                column_format='====== ======= === =======',
                body='julian beverly     leonard',
                column_names=['bashir', 'crusher', 'emh', 'mccoy', 'phlox'],
            )
            pandas.testing.assert_frame_equal(expected, data)

        expected = pandas.DataFrame(
            columns=['stardate', 'designation', 'contact'],
            data=[['41025.5', '1701', '2063-04-05']],
            dtype=str,
        )

        with self.subTest('values are parsed as strings'):
            data = base_processors.read_table(
                header='stardate designation contact   ',
                column_format='======== =========== ==========',
                body='41025.5  1701        2063-04-05',
            )
            pandas.testing.assert_frame_equal(expected, data)

    def test_process_table_known_width(self):
        match = {
            'header': 'BANNER     CON_ID   ',
            'body': dedent(
                """
                       FOO        0
                       BAR        1
                """,
            ).strip(),
        }

        with self.subTest('Extract column names from data'):
            expected = pandas.DataFrame([['FOO', '0'], ['BAR', '1']], columns=['BANNER', 'CON_ID'])
            data = base_processors.process_table_known_width(match, [10, 8])
            pandas.testing.assert_frame_equal(expected, data)

        with self.subTest('Provide custom column names'):
            expected = pandas.DataFrame([['FOO', '0'], ['BAR', '1']], columns=['bashir', 'crusher'])
            data = base_processors.process_table_known_width(match, [10, 8], ['bashir', 'crusher'])
            pandas.testing.assert_frame_equal(expected, data)

    def test_process_table(self):
        match = {
            'header': 'BANNER     CON_ID   ',
            'format': '---------- ---------',
            'body': dedent(
                """
                       FOO        0
                       BAR        1
                """,
            ).strip(),
        }

        expected = pandas.DataFrame([['FOO', '0'], ['BAR', '1']], columns=['BANNER', 'CON_ID'])
        data = base_processors.process_table(match)
        pandas.testing.assert_frame_equal(expected, data)

    def test_process_table_with_pipe_delimiter(self):
        match = {
            'header': 'BANNER    |   CON_ID',
            'format': '----------|---------',
            'body': dedent(
                """
                       FOO       |        0
                       BAR       |        1
                """,
            ).strip(),
        }

        expected = pandas.DataFrame([['FOO', '0'], ['BAR', '1']], columns=['BANNER', 'CON_ID'])
        data = base_processors.process_table(match, delimiter='|')
        pandas.testing.assert_frame_equal(expected, data)

    def test_process_wrapped_table(self):
        match = {
            'header': dedent(
                """
                OWNER                ORIGINAL_NAME
                -------------------- --------------------------------------------------------------------------------------------------------------------------------
                OBJECT_NAME
                --------------------------------------------------------------------------------------------------------------------------------
                """,
            ).strip(),
            'body': dedent(
                """
                OWNER                FOO
                FOO123

                BAR456               BAR
                FOO123456

                """,
            ).strip(),
        }

        data_rows = [['OWNER', 'FOO', 'FOO123'], ['BAR456', 'BAR', 'FOO123456']]
        with self.subTest('Column names extracted from matched header'):
            expected = pandas.DataFrame(data_rows, columns=['OWNER', 'ORIGINAL_NAME', 'OBJECT_NAME'])
            data = base_processors.process_wrapped_table(match)
            pandas.testing.assert_frame_equal(expected, data)

        with self.subTest('Provide custom column names'):
            expected = pandas.DataFrame(data_rows, columns=['AAP', 'NOOT', 'MIES'])
            data = base_processors.process_wrapped_table(match, column_names=['AAP', 'NOOT', 'MIES'])
            pandas.testing.assert_frame_equal(expected, data)

    def test_process_wrapped_table_with_header_in_body(self):
        match = {
            'header': dedent(
                """
                OWNER                ORIGINAL_NAME
                -------------------- --------------------------------------------------------------------------------------------------------------------------------
                OBJECT_NAME
                --------------------------------------------------------------------------------------------------------------------------------
                """,
            ).strip(),
            'body': dedent(
                """
                OWNER                FOO

                OWNER                ORIGINAL_NAME
                -------------------- --------------------------------------------------------------------------------------------------------------------------------
                OBJECT_NAME
                --------------------------------------------------------------------------------------------------------------------------------
                FOO123

                BAR456               BAR
                FOO123456
                """,
            ).strip(),
        }

        data_rows = [['OWNER', 'FOO', 'FOO123'], ['BAR456', 'BAR', 'FOO123456']]
        with self.subTest('Column names extracted from matched header'):
            expected = pandas.DataFrame(data_rows, columns=['OWNER', 'ORIGINAL_NAME', 'OBJECT_NAME'])
            data = base_processors.process_wrapped_table(match)
            pandas.testing.assert_frame_equal(expected, data)

        with self.subTest('Provide custom column names'):
            expected = pandas.DataFrame(data_rows, columns=['AAP', 'NOOT', 'MIES'])
            data = base_processors.process_wrapped_table(match, column_names=['AAP', 'NOOT', 'MIES'])
            pandas.testing.assert_frame_equal(expected, data)

    def test_process_nested_csv_with_header(self):
        match = {
            'body': '0,1#2#3#4#5#6,7,8,9\n',
            'header': 'AUDIT_ID,ACTION_TIME#ACTION#NAMESPACE#VERSION#ID#COMMENTS,HOST_NAME,INSTANCE_NAME,SYSDATE',
        }

        keys = [
            'AUDIT_ID',
            'ACTION_TIME',
            'ACTION',
            'NAMESPACE',
            'VERSION',
            'ID',
            'COMMENTS',
            'HOST_NAME',
            'INSTANCE_NAME',
            'SYSDATE',
        ]
        expected = {key: str(i) for i, key in enumerate(keys)}
        data = base_processors.process_nested_csv_with_header(match)
        self.assertEqual(1, len(data))
        self.assertDictEqual(expected, data[0])

    def test_process_nested_csv_with_duplicate_column_names(self):
        match = {
            'header': '1,2,FOO#BAR#BAZ,BAR,3',
            'data': [str(i) for i in range(7)],
        }

        with self.assertRaises(ProcessingError) as pe:
            base_processors.process_nested_csv_with_header(match)

        self.assertEqual(pe.exception.args[0], 'Duplicate column names')

    def test_process_csv(self):
        match = {
            'body': 'a,b,c\n1,2,3',
        }
        data = base_processors.process_csv(match)
        self.assertListEqual([['a', 'b', 'c'], ['1', '2', '3']], list(data))

    def test_process_empty_csv(self):
        self.assertListEqual([], list(base_processors.process_csv({'body': ''})))

    def test_process_username_exists_or_not(self):
        with self.subTest('Does not exist'):
            match = {
                'username': 'bsorted',
            }
            self.assertEqual(('bsorted', False), base_processors.process_username_exists_or_not(match))

        with self.subTest('Does exist'):
            match = {
                'username': 'bsorted',
                'exists_or_not': 'exists',
            }
            self.assertEqual(('bsorted', True), base_processors.process_username_exists_or_not(match))

    def test_process_boolean_parameter(self):
        self.assertEqual(
            ('FOO', True),
            base_processors.process_boolean_parameter({'parameter': 'FOO', 'value': 'TRUE'}),
        )

        self.assertEqual(
            ('FOO', False),
            base_processors.process_boolean_parameter({'parameter': 'FOO', 'value': 'FALSE'}),
        )

        self.assertEqual(
            ('FOO', False),
            base_processors.process_boolean_parameter({'parameter': 'FOO', 'value': 'True'}),
        )

        self.assertEqual(
            (None, False),
            base_processors.process_boolean_parameter({}),
        )

    def test_process_table_with_tabs_in_value(self):
        """Each tab should be considered a single width character.

        Leading/Trailed tabs should also be stripped from the values

        """
        match = {
            'header': 'BANNER        CON_ID',
            'format': '---------- ---------',
            'body': dedent(
                """
                       t	a	b	             0
                       s p a c e          1
                """,
            ).strip(),
        }

        expected = pandas.DataFrame([['t	a	b', '0'], ['s p a c e', '1']], columns=['BANNER', 'CON_ID'])
        data = base_processors.process_table(match)
        pandas.testing.assert_frame_equal(expected, data)

    def test_process_table_with_no_value_in_last_column(self):
        match = {
            'header': 'BANNER        CON_ID',
            'format': '---------- ---------',
            'body': dedent(
                """
                       FOO
                       BAR                1
                """,
            ).strip(),
        }

        expected = pandas.DataFrame([['FOO', None], ['BAR', '1']], columns=['BANNER', 'CON_ID'])
        data = base_processors.process_table(match)
        pandas.testing.assert_frame_equal(expected, data)

    def test_read_yaml_like(self):
        with self.subTest('Empty yaml section returns an empty object'):
            self.assertEqual({}, base_processors.read_yaml_like('', {}))

    def test_take(self):
        with self.subTest('Take what is there'):
            iterable = iter([1, 2, 3, 4, 5])
            self.assertEqual([1, 2, 3], base_processors.take(3, iterable))
            self.assertEqual([4], base_processors.take(1, iterable))
            self.assertEqual([5], base_processors.take(1, iterable))

        with self.subTest('Take too many'):
            iterable = iter([1, 2, 3, 4, 5])
            with self.assertRaises(ProcessingError):
                base_processors.take(6, iterable)

        with self.subTest('Take from empty'):
            with self.assertRaises(ProcessingError):
                base_processors.take(2, iter([]))
