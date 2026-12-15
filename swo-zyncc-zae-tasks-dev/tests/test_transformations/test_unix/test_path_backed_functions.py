# %%
"""Execute unix transformers and validators that gained centralized path lookups.

The new lines are the ``raw_paths`` lookups inside those functions. Calling them
with a stand-in database covers those lookups without an Arango fixture.
"""

import inspect

from contextlib import suppress
from unittest import mock

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.test.utils import ZaeTestCase

from transformations.unix import transformers, validators


def _functions_using_paths(module):
    for name, function in inspect.getmembers(module, inspect.isfunction):
        if function.__module__ != module.__name__:
            continue
        try:
            parameters = list(inspect.signature(function).parameters)
        except (TypeError, ValueError):
            continue
        if parameters[:2] != ['value', 'raw_data_model']:
            continue
        source = inspect.getsource(function)
        if 'raw_paths.' not in source:
            continue
        yield name, function


class _Row(dict):
    """Mapping that also exposes keys as attributes, like a raw data model."""

    def __getattr__(self, name):
        if name in self:
            return self[name]
        if name.startswith('_'):
            raise AttributeError(name)
        return ''

    def __contains__(self, name):
        return dict.__contains__(self, name)


def _row():
    return _Row(
        n='Host',
        v='7',
        r='4',
        line='The physical processor has 2 cores and 4 virtual processors (local)',
        ncpus='1-4',
        cores=['1', '2'],
        state='active',
        vcpu='2',
        par_num='1',
        max_cores='4',
        cpu='1',
        cpu_info_clockspeed='2400 MHz',
        cpu_info_corespersocket='2',
        cpu_info_numberofenabledsockets='1',
        cpu_info_processorfamily='31   Model',
        number_of_active_assigned_cores='2',
        number_of_active_cores='4',
        number_of_intended_active_cores='8',
        total_number_of_configured_cores='8',
        npar_id='1',
        npar_name='npar (local)',
        vpar_name='host',
        maximum_physical_cpus_in_system='4',
        active_physical_cpus_in_system='2',
    )


class UnixPathBackedFunctionsTest(ZaeTestCase):
    def test_transformers_and_validators_execute_path_lookups(self):
        raw_data_model = mock.Mock()
        raw_data_model._id = 'raw~1'
        related = [_row(), _row()]

        for module in (transformers, validators):
            with mock.patch.object(module, 'db') as db:
                db.get_one_related.side_effect = ObjectDoesNotExist
                db.get_related.return_value = []
                db.get_related_iter.return_value = iter(())
                for name, function in _functions_using_paths(module):
                    with self.subTest(module=module.__name__, function=name, related='empty'), suppress(Exception):
                        function('value', raw_data_model)

                db.get_one_related.side_effect = None
                db.get_one_related.return_value = related[0]
                db.get_related.return_value = related
                db.get_related_iter.return_value = iter(related)
                for name, function in _functions_using_paths(module):
                    with self.subTest(module=module.__name__, function=name, related='rows'), suppress(Exception):
                        function('value', raw_data_model)
