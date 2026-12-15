# %%
# +
import regex as re

from zae_data_models import tangible

from taskrunner.graphdb import db

from licensing.oracle_core_factors import ORACLE_CORE_FACTORS

# -

INPUT = ['licensing_cleared']
OUTPUT = ['oracle_core_factor_not_found']


def get_cpus_not_matched_in_core_factor_table():
    cpus_not_matched = set()

    for cpu in db.all_iter(tangible.ConsolidatedCpu):
        cpu_found = False

        cpu_manufacturer = getattr(cpu, 'manufacturer', None)
        cpu_family = getattr(cpu, 'family', None)
        cpu_model = getattr(cpu, 'model', None)

        for manufacturer, family_regex, model_regex in ORACLE_CORE_FACTORS:
            if (
                manufacturer == cpu_manufacturer
                and re.search(family_regex, cpu_family or '')
                and re.search(model_regex, cpu_model or '')
            ):
                cpu_found = True
                break

        if not cpu_found:
            if not cpu_manufacturer:
                cpu_manufacturer = ''
            if not cpu_family:
                cpu_family = ''
            if not cpu_model:
                cpu_model = ''
            cpus_not_matched.add((cpu_manufacturer, cpu_family, cpu_model))

    return sorted(cpus_not_matched)


def run(*args):
    cpus_not_matched_in_core_factor_table = get_cpus_not_matched_in_core_factor_table()

    return {
        'oracle_core_factor_not_found': [
            str(cpu_not_matched_in_core_factor_table)
            for cpu_not_matched_in_core_factor_table in cpus_not_matched_in_core_factor_table
        ],
    }


if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
