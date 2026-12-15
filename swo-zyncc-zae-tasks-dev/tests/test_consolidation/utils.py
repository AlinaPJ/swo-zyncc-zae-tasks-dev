# %%
from zae_data_models.base_models import ConsolidatedMixin, RawDataRecord


class CatalogTestMixin:
    """This mixin adds a catalog testing method which checks the validity of a consolidation catalog."""

    maxDiff = None

    def assert_valid_consolidations(self, consolidations):
        valid_key_types = {
            'name': str,
            'model_class': ConsolidatedMixin,
            'only_pairs': bool,
            'nonconflicting_fields': list,
            'nonconflicting_related_fields': dict,
            'allow_conflicting_machine_types': bool,
            # Origin source -> Destination source / Ghostbusting
            'origin_source': list | RawDataRecord,
            'destination_source': RawDataRecord,
            # Path to destination
            'path_to_destination': str,
            # Origin and destination filters
            'origin_filters': dict,
            'destination_filters': dict,
            # Group by
            'group_by_fields': list,
            'group_by_related': dict,
            'group_by_evidence_set': bool,
            'group_by_collection_id': bool,
            'group_by_compatible_version': bool,
            # Group by similarity
            'min_similar_fields': int,
            'group_by_similar_fields': dict,
            'group_by_similar_related': dict,
            # Group by filters
            'filters': dict,
            # Container
            'subsections': list,
        }
        origin_destination_keys = {
            'origin_source',
            'destination_source',
        }
        path_to_destination_keys = {
            'path_to_destination',
        }
        group_by_keys = {
            'group_by_fields',
            'group_by_related',
            'group_by_evidence_set',
            'group_by_collection_id',
            'group_by_compatible_version',
        }
        group_by_similarity_keys = {
            'min_similar_fields',
            'group_by_similar_fields',
            'group_by_similar_related',
        }

        for consolidation in consolidations:
            self.assertIn('name', consolidation, msg='All consolidations should have a name')

            with self.subTest(name=consolidation['name']):
                # Check if only valid keys are used and that their values are the correct type
                for key, value in consolidation.items():
                    if key == 'origin_source':
                        self.assertTrue(
                            isinstance(value, valid_key_types[key]) or issubclass(value, valid_key_types[key]),
                        )
                    elif key in ['model_class', 'destination_source']:
                        self.assertTrue(
                            issubclass(value, valid_key_types[key]),
                            msg='Model class is not a subclass of the expected type',
                        )
                    else:
                        self.assertIsInstance(value, valid_key_types[key])

                # Sanity checks
                if 'model_class' in consolidation:
                    if [
                        not group_by_keys.isdisjoint(consolidation),
                        not origin_destination_keys.isdisjoint(consolidation),
                        not path_to_destination_keys.isdisjoint(consolidation),
                        not group_by_similarity_keys.isdisjoint(consolidation),
                    ].count(True) > 1:
                        self.fail('Keys for different consolidation methods are present')

                    if 'subsections' in consolidation:
                        self.fail('Subsections not allowed if section consolidates')

                    # Consolidation via origin_destination
                    if not origin_destination_keys.isdisjoint(consolidation):
                        if not ('destination_source' in consolidation and 'origin_source' in consolidation):
                            self.fail('Both origin and destination source are required')

                        if 'filters' in consolidation:
                            self.fail('Use origin_filters and destination_filters instead of filters')

                    # Consolidation via path_to_destination
                    elif not path_to_destination_keys.isdisjoint(consolidation):
                        if 'filters' in consolidation:
                            self.fail('Use origin_filters and destination_filters instead of filters')

                    # Consolidation via group_by
                    elif not group_by_keys.isdisjoint(consolidation):
                        group_by_fields = consolidation.get('group_by_fields', {})
                        if 'group_by_compatible_version' in consolidation and 'version' not in group_by_fields:
                            self.fail('If group_by_compatible_version is used, group_by_fields must contain version')

                        if not {'origin_filters', 'destination_filters'}.isdisjoint(consolidation):
                            self.fail('Use filters instead of origin_filters and destination_filters')

                    # Consolidation via group_by_similarity
                    elif not group_by_similarity_keys.isdisjoint(consolidation):
                        if consolidation.get('min_similar_fields', 2) < 1:
                            self.fail('Should require at least one or more fields to be similar')

                        if not {'origin_filters', 'destination_filters'}.isdisjoint(consolidation):
                            self.fail('Use filters instead of origin_filters and destination_filters')

                elif 'subsections' not in consolidation:
                    self.fail('Section should either consolidate a model or have subsections')

                # Check potential subsections
                subsections = consolidation.get('subsections', [])
                self.assert_valid_consolidations(subsections)
