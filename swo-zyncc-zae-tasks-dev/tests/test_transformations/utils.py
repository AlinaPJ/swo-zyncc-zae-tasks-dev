# %%
import inspect
import types

from functools import partial

from zae_data_models.base_models import RawDataRecord


class CatalogTestMixin:
    """This mixin adds a catalog testing method which checks the validity of a transformations catalog."""

    maxDiff = None

    def assert_valid_transformations(self, transformations, description=False):
        valid_key_types = {
            'name': str,
            'model_class': RawDataRecord,
            'filters': dict,
            'code': str,
            'validators': dict,
            'transformers': dict,
            'loader': types.FunctionType | partial,
        }
        if description:
            valid_key_types['comments'] = dict

        for transformation in transformations:
            self.assertIn('name', transformation, msg='All transformations should have a name')

            with self.subTest(name=transformation['name']):
                # Check if only valid keys are used and that their values are the correct type
                for key, value in transformation.items():
                    self.assertIn(key, valid_key_types.keys(), msg='Invalid key for transformation section')
                    if key == 'model_class':
                        self.assertTrue(
                            issubclass(value, valid_key_types[key]),
                            msg='Model class is not a subclass of the expected type',
                        )
                    else:
                        self.assertIsInstance(value, valid_key_types[key])

                # Sanity checks
                if 'model_class' not in transformation and 'code' not in transformation:
                    self.fail('All transformations should have at least a model_class or code')
                if 'model_class' in transformation and 'code' in transformation:
                    self.fail('All transformations can only have a model_class or a code')
                if 'filters' in transformation and 'model_class' not in transformation:
                    self.fail('Only possible to specify filters if a model_class is given')
                self.assertIn('loader', transformation, msg='All transformations should have a loader')

                if 'model_class' in transformation:
                    namespace = self.__class__.__name__.removesuffix('CatalogTest')
                    snake_namespace = (
                        ''.join(f'_{char}' if char.isupper() else char for char in namespace).lower().strip('_')
                    )
                    if not transformation['model_class'].__table__.startswith(snake_namespace):
                        self.fail(f'Transforming an unexpected model class not part of {namespace}')

                if 'validators' in transformation:
                    # Every validator is a single function/partial
                    for validator in transformation['validators'].values():
                        self.assertIsInstance(validator, types.FunctionType | partial)

                        try:
                            # Test the correctness of validator args/kwargs
                            dummy_value, dummy_raw_data_model = None, None
                            inspect.signature(validator).bind(dummy_value, dummy_raw_data_model)
                        except TypeError as type_error:
                            self.fail(str(type_error))

                if 'transformers' in transformation:
                    # Every transformer is a single function/partial
                    for transformer in transformation['transformers'].values():
                        self.assertIsInstance(transformer, types.FunctionType | partial)

                        try:
                            # Test the correctness of transformer args/kwargs
                            dummy_value, dummy_raw_data_model = None, None
                            inspect.signature(transformer).bind(dummy_value, dummy_raw_data_model)
                        except TypeError as type_error:
                            self.fail(str(type_error))

                try:
                    # Test the correctness of loader args/kwargs
                    dummy_merged_data, dummy_data_by_field, dummy_raw_data_model = {}, {}, None
                    inspect.signature(transformation['loader']).bind(
                        dummy_merged_data,
                        dummy_data_by_field,
                        dummy_raw_data_model,
                    )
                except TypeError as type_error:
                    self.fail(str(type_error))
