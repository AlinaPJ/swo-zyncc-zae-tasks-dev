# %%
from contextlib import suppress

from zae_data_models import infrastructure, tangible

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.graphdb import db

from licensing.defaults_publishers import get_publisher_specific_defaults
from shared import consolidated_paths as paths


def get_publisher_agnostic_defaults(model):
    path_to_cpu_model = paths.ConsolidatedCpu.to_cpu_model
    path_to_physical_machine_model = paths.ConsolidatedPhysicalMachine.to_physical_machine_model

    match model:
        case infrastructure.ConsolidatedAbstractMachine():
            return {
                'number_of_logical_processors': 8,
            }
        case infrastructure.ConsolidatedCloudConfiguration():
            return {
                'hyperthreading': True,
                'ocpu': 8,
                'provider': 'unknown',
            }
        case tangible.ConsolidatedCpu():
            if model._id:
                with suppress(ObjectDoesNotExist):
                    return db.get_one_related(model, path_to_cpu_model).dict()
            return {
                'family': 'unknown',
                'manufacturer': 'unknown',
                'model': 'unknown',
                'number_of_cores': 8,
                'threads_per_core': 2,
            }
        case tangible.ConsolidatedPhysicalMachine(number_of_cpus=None):
            if model._id:
                with suppress(ObjectDoesNotExist):
                    return db.get_one_related(model, path_to_physical_machine_model).dict()
            return {
                'number_of_cpus': 2,
                'number_of_sockets': 2,
            }
        case tangible.ConsolidatedPhysicalMachine():
            if model._id:
                with suppress(ObjectDoesNotExist):
                    return db.get_one_related(model, path_to_physical_machine_model).dict()
            return {
                'number_of_sockets': model.number_of_cpus,
            }
        case _:
            return {}


def get_defaults(model, publisher=None):
    publisher_agnostic_defaults = get_publisher_agnostic_defaults(model)

    if publisher:
        publisher_specific_defaults = get_publisher_specific_defaults(model, publisher)
        if publisher_specific_defaults:
            return {
                **publisher_agnostic_defaults,
                **publisher_specific_defaults,
            }

    return publisher_agnostic_defaults
