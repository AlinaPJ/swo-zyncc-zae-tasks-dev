import sys

from contextlib import suppress

from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.graphdb import db

from licensing import exceptions
from shared import consolidated_paths as paths


def get_report_module(report):
    """Get the module that defines the running report, so its own helpers and constants are used."""
    return sys.modules[type(report).__module__]


class BaseTechnology:
    """Base Technology class providing common methods suitable across all technologies."""

    @staticmethod
    def join_model_field_values(models, field):
        """Render a string representing all unique values for the field for the records provided.

        Args:
            models (list): Models for which values will be rendered.
            field (str): Field to get the data from.

        Returns:
            str: Joined unique sorted values of values for the field for the provided models separated by a comma.

        """
        if models:
            return ', '.join(
                sorted({str(getattr(model, field)) for model in models if getattr(model, field, None) is not None}),
            )

    def get_machine_completeness(self, machine):
        """Get completeness rows related to a machine."""
        return machine._related.get(paths.ConsolidatedAbstractMachine.to_machine_completeness, [])

    def get_machine_environment_designation(self, machine):
        """Get rendered machine environment designation from completeness data."""
        return self.join_model_field_values(self.get_machine_completeness(machine), 'env')

    @staticmethod
    def get_full_operating_system_name(operating_system):
        """Get full operating system name using publisher, name, edition, and version fields."""
        if operating_system:
            return ' '.join(
                attribute
                for attribute in [
                    operating_system.publisher,
                    operating_system.name,
                    operating_system.edition,
                    operating_system.version,
                ]
                if attribute
            )

    @staticmethod
    def get_metric_function_data(getter_function, *args):
        """Get report data using metric function and normalize expected metric exceptions."""
        if any(arg is None for arg in args):
            return {'value': None, 'conflicted': False, 'default': False}

        metric_data_value = None
        errors = []
        is_conflicted = False
        try:
            metric_data_value, errors = getter_function(*args)
        except exceptions.MissingDataError as error:
            is_conflicted = error.conflict
        except exceptions.InapplicableError:
            pass

        return {
            'value': metric_data_value,
            'conflicted': is_conflicted,
            'default': any(error for error in errors if error.default_value),
        }

    @staticmethod
    def get_operating_system(machine):
        """Get software component object, which is operating system.

        Args:
            machine (object): abstract machine object.

        Suppress:
            ObjectDoesNotExist: if no operating system is found.

        Returns:
            class ConsolidatedSoftwareComponent: software component object.

        """
        with suppress(ObjectDoesNotExist):
            return db.get_one_related(
                machine,
                paths.ConsolidatedAbstractMachine.to_software_component,
                type=SoftwareComponentType.OPERATING_SYSTEM,
            )
