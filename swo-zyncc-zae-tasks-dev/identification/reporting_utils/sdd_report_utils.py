"""Shared utilities for Software Deployment Details report variants."""

from datetime import UTC, datetime
from enum import StrEnum
from functools import partial
from itertools import groupby
from operator import attrgetter

from first import first
from zae_data_models import products, tag

from taskrunner.consts import settings
from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ReportField

from shared import consolidated_paths as paths
from shared.business_units import get_business_unit_values, join_business_units
from transformations import base_validators


class ReportWarning(StrEnum):
    """Warnings and capping messages for SDD report variants."""

    COD = (
        'The number of cores enabled is different than the number of core count. '
        'Please check the logs and identify the rack configuration and supporting documentation! '
        'License the highest number of vCPUs running at any given time (highwater mark), '
        'in case of OVM virtualization (x86 or OLKVM), exclude from licensing one core for each installed processor, '
        'if no hard partition setup is in place.'
    )
    GLOBAL_ZONE_CAPPING = (
        'CPU capping is applied on this Global Solaris Zone. This means that assumptions '
        'in consolidation/hardware_infrastructure.py are incorrect. There it was assumed that Global '
        'Solaris zones can not be capped.'
    )
    LDOM = 'SPARC machine, please double check the hardware details of this machine.'
    ODA_SETUP = 'This machine uses an ODA setup, please investigate the licensing implications.'
    OVS_AGENT_LOG = 'This machine has migrate_vm calls for OVM x86.'
    PRIMARY_LDOM_CAPPING = (
        'CPU capping is applied on this Primary LDOM. This means that assumptions '
        'in consolidation/hardware_infrastructure.py are incorrect. There it was assumed that Primary '
        'LDOMs can not be capped.'
    )
    TRUSTED_PARTITION = 'This machine potentially is a trusted partition machine. Please investigate the implications.'


class MicrosoftReportWarning(StrEnum):
    """Warnings used only by the Microsoft SDD report variants (Windows/SQL Server sheets)."""

    DC_ON_HOST = 'This host has VMs with Windows Server Datacenter.'
    DC_ON_VM = 'This VM has Windows Server Datacenter.'
    MISSING_HARDWARE_DETAILS = 'Hardware details are missing for this machine.'
    MISSING_OS = 'Operating system is missing.'
    MISSING_WINDOWS_EDITION = 'Windows OS edition is missing. Assumed WIN_SVR_STD'
    UNKNOWN_SQL_EDITION = 'SQL Server with unknown edition detected. SQL_STD was assumed.'
    PROD_LICENSE_ON_NON_PROD_ENV = 'This is a production license type used on a non-production environment. We recommend moving this workload to the MSDN/Dev/Test offer. If it stays on the production offer, Software Assurance is required.'


# Enum for line types used in SDD report variants
class LineType(StrEnum):
    ALL_VCENTERS = 'All vCenters'
    AZURE_VIRTUAL_SERVER = 'Azure Virtual Server'
    CLIENT = 'Client'
    CLOUD_SERVER = 'Cloud Server'
    CLUSTER = 'Cluster'
    COMPONENT = 'Component'
    CPU_POOL = 'CPU Pool'
    CPU_POOL_1 = 'CPU Pool 1'
    CPU_POOL_2 = 'CPU Pool 2'
    DATABASE_INSTANCE = 'Database Instance'
    DATACENTER = 'Datacenter'
    PHYSICAL_MACHINE = 'Physical Machine'
    PHYSICAL_SERVER = 'Physical Machine'
    SUBTOTAL = 'Subtotal'
    UNCLASSIFIED = 'Unclassified'
    VCENTER = 'vCenter'
    VIRTUAL_SERVER_L1 = 'Virtual Machine L1'
    VIRTUAL_SERVER_L2 = 'Virtual Machine L2'


# Shared SDD variant helpers
def key_attribute(model, field=None, default=''):
    """Keyfunction for sorting and grouping based on a field of the objects."""
    if field is None:
        return model

    value = getattr(model, field, default)
    if value is None:
        return default

    return value


def key_related_attribute(origin_object, path, field=None, default=''):
    """Get a related object or one of its fields for grouping and sorting."""
    related_object = first(origin_object._related[path])
    if field is None:
        return related_object

    value = getattr(related_object, field, default)
    if value is None:
        return default

    return value


def group_by_related(items, path, field=None, sort_field='_id'):
    """Group items by a related object (or one of its fields) reachable via `path`.

    Items are sorted by `sort_field` of the related object first (equal related objects must be
    adjacent for itertools.groupby), then grouped by `field` of that related object, or by the
    related object itself when `field` is None.
    """
    sort_key = partial(key_related_attribute, path=path, field=sort_field)
    group_key = partial(key_related_attribute, path=path, field=field)

    return groupby(sorted(items, key=sort_key), key=group_key)


def group_by_virtual_configuration(machines):
    """Group abstract machines by virtual configuration object."""
    return group_by_related(machines, paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component)


def group_zone_configurations_by_zone_pool_configuration(zone_configurations):
    """Group zone configurations by zone pool configuration object."""
    return group_by_related(zone_configurations, paths.ConsolidatedZoneConfiguration.to_zone_pool_configuration)


def get_generic_virtualization_machines_lines(report, machines, virtual_configuration):
    """Get lines for generic virtualization machines and hosts.

    Delegates to the technology helper so Microsoft hosts stay in the sheet when they are only
    the parent of sheet-related guests.
    """
    from identification.reporting_utils.technologies.generic import GenericMachineTechnology

    return GenericMachineTechnology.get_generic_virtualization_machines_lines(
        report,
        machines,
        virtual_configuration,
    )


def get_full_cloud_configuration_model_name(cloud_configuration):
    """Get full cloud configuration name using provider, family, and instance type."""
    if cloud_configuration:
        return ' '.join(
            attribute
            for attribute in [
                cloud_configuration.provider,
                cloud_configuration.family,
                cloud_configuration.instance_type,
            ]
            if attribute
        )


def get_full_physical_machine_model_name(physical_machine):
    """Get full physical machine name using manufacturer, family, and model."""
    if physical_machine:
        return ' '.join(
            attribute
            for attribute in [
                physical_machine.manufacturer,
                physical_machine.family,
                physical_machine.model,
            ]
            if attribute
        )


def render_tags_as_string(tags):
    """Render tags as a stable comma-separated key/value string."""
    if tags:
        return ', '.join(f'{tag.key}: {tag.value}' for tag in sorted(tags, key=attrgetter('key', 'value')))


def get_sql_edition_flags(sql_editions):
    """Classify SQL Server edition strings (None means an unspecified/Standard-like edition).

    Returns:
        tuple[bool, bool]: (any_ee_instance, any_std_instance).
    """
    any_ee_instance = any(edition is not None and 'enterprise' in edition.lower() for edition in sql_editions)
    any_std_instance = any(edition is None or 'standard' in edition.lower() for edition in sql_editions)
    return any_ee_instance, any_std_instance


def _is_null_like(value, null_like=(None, 'NULL', 'NONE', 'N/A', '')):
    """Return whether a raw evidence field value is a NULL-like sentinel."""
    return value is None or str(value).strip().upper() in null_like


def _first_populated_field(records, field):
    """Return the first record's raw field value that isn't NULL-like."""
    for record in records:
        value = getattr(record, field, None)
        if not _is_null_like(value):
            return value
    return None


SNOW_LAST_ACTIVE_FIELDS = (
    'ad_last_active',
    'cloud_last_active',
    'hypervisor_last_active',
    'remote_device_last_active',
    'last_active',
    'last_logon',
)


def _get_last_successful_discovery_from_lansweeper(machine):
    """Get and format Lansweeper's last successful discovery date, if available."""
    try:
        lansweeper_devices = db.get_related(
            machine,
            paths.ConsolidatedAbstractMachine.to_lansweeper_all_devices,
        )
    except ObjectDoesNotExist:
        return None

    discovery_value = _first_populated_field(lansweeper_devices, 'last_successful_discovery')
    if discovery_value is None:
        return None

    parsed_date = base_validators.parse_datetime(discovery_value)
    return parsed_date.strftime('%Y-%m-%d') if parsed_date else str(discovery_value)


def _get_last_successful_discovery_from_snow(machine):
    """Return the most recent SNOW discovery date, preferring AllComputers then DeploymentCheck."""
    try:
        all_computers = db.get_related(machine, paths.ConsolidatedAbstractMachine.to_snow_all_computers)
    except ObjectDoesNotExist:
        all_computers = []

    if all_computers:
        last_scanned = _first_populated_field(all_computers, 'last_scanned')
        if last_scanned is None:
            return None
        parsed_date = base_validators.parse_datetime(last_scanned)
        return parsed_date.strftime('%Y-%m-%d') if parsed_date else None

    try:
        deployment_checks = db.get_related(machine, paths.ConsolidatedAbstractMachine.to_snow_deployment_check)
    except ObjectDoesNotExist:
        return None

    last_updated_dates = []
    fallback_dates = []
    for deployment_check in deployment_checks:
        last_updated = getattr(deployment_check, 'last_updated', None)
        if not _is_null_like(last_updated):
            parsed_date = base_validators.parse_datetime(last_updated)
            if parsed_date:
                last_updated_dates.append(parsed_date)
            continue

        for field in SNOW_LAST_ACTIVE_FIELDS:
            value = getattr(deployment_check, field, None)
            if not _is_null_like(value):
                parsed_date = base_validators.parse_datetime(value)
                if parsed_date:
                    fallback_dates.append(parsed_date)

    parsed_dates = last_updated_dates or fallback_dates
    return max(parsed_dates).strftime('%Y-%m-%d') if parsed_dates else None


def get_last_successful_discovery(machine):
    """Get last discovery date, preferring Lansweeper then SNOW evidence."""
    return _get_last_successful_discovery_from_lansweeper(machine) or _get_last_successful_discovery_from_snow(machine)


def _get_count_in_review_from_snow(machine):
    """Bucket Count in Review by days since SNOW's last successful discovery."""
    last_successful_discovery = _get_last_successful_discovery_from_snow(machine)
    if last_successful_discovery is None:
        return None

    discovery_date = datetime.strptime(last_successful_discovery, '%Y-%m-%d').replace(tzinfo=UTC).date()
    days_since_discovery = (datetime.now(UTC).date() - discovery_date).days

    if days_since_discovery > 90:
        return 'No, > 90 days'
    if days_since_discovery <= 30:
        return 'Yes, 00-30 days'
    if days_since_discovery <= 60:
        return 'Yes, 31-60 days'
    return 'Yes, 61-90 days'


def get_count_in_review(machine, fallback=None):
    """Get Lansweeper's Count in Review or a SNOW discovery-recency bucket, else the fallback (e.g. a formula)."""
    try:
        lansweeper_devices = db.get_related(
            machine,
            paths.ConsolidatedAbstractMachine.to_lansweeper_all_devices,
        )
    except ObjectDoesNotExist:
        lansweeper_devices = []

    lansweeper_value = _first_populated_field(lansweeper_devices, 'count_in_review')
    if lansweeper_value is not None:
        return lansweeper_value

    snow_value = _get_count_in_review_from_snow(machine)
    return snow_value if snow_value is not None else fallback


def _get_ad_ou_from_lansweeper(machine):
    """Get ad_ou value from Lansweeper AllDevices data."""
    try:
        lansweeper_devices = db.get_related(
            machine,
            paths.ConsolidatedAbstractMachine.to_lansweeper_all_devices,
        )
    except ObjectDoesNotExist:
        return None

    return _first_populated_field(lansweeper_devices, 'ad_ou')


def _get_ad_ou_from_snow(machine):
    """Get distinguished name from SNOW AllComputers or DeploymentCheck evidence."""
    try:
        all_computers = db.get_related(machine, paths.ConsolidatedAbstractMachine.to_snow_all_computers)
    except ObjectDoesNotExist:
        all_computers = []

    from_all_computers = _first_populated_field(all_computers, 'distinguished_name')
    if from_all_computers is not None:
        return from_all_computers

    try:
        deployment_checks = db.get_related(machine, paths.ConsolidatedAbstractMachine.to_snow_deployment_check)
    except ObjectDoesNotExist:
        return None

    return _first_populated_field(deployment_checks, 'ad_distinguished_name') or _first_populated_field(
        deployment_checks,
        'distinguished_name',
    )


def get_ad_ou(machine):
    """Get ad_ou from Lansweeper, then SNOW AllComputers, then DeploymentCheck evidence."""
    return _get_ad_ou_from_lansweeper(machine) or _get_ad_ou_from_snow(machine)


class SddReportUtils:
    """Shared SDD report helpers used by software and Microsoft variants."""

    @staticmethod
    def is_windows_sheet(report):
        return report.sheet_name in ('Windows', 'Windows Server')

    @staticmethod
    def is_windows_client_sheet(report):
        return report.sheet_name == 'Windows Client'

    @staticmethod
    def shows_missing_windows_edition_warning(report):
        """Return whether a missing Windows edition warning applies to this sheet.

        Canonical Microsoft SDD emits the warning on Windows Server and Windows Client.
        Server-only licensing columns stay gated by ``is_windows_sheet``.
        """
        return SddReportUtils.is_windows_sheet(report) or SddReportUtils.is_windows_client_sheet(report)

    @staticmethod
    def is_sql_server_sheet(report):
        return report.sheet_name == 'SQL Server'

    @staticmethod
    def get_business_units(model):
        """Get the business units of a model or a list of models, preferring provided tags."""
        if isinstance(model, list):
            return set().union(*(SddReportUtils.get_business_units(single_model) for single_model in model))

        path_to_tag = paths.ConsolidatedAbstractMachine.to_tag
        if path_to_tag in model._related:
            tags = model._related[path_to_tag]
        else:
            tags = db.get_related(model, path_to_tag, key='business_unit')

        return get_business_unit_values(tags)

    @staticmethod
    def get_business_unit(model):
        """Get the business units of a model or a list of models as text like 'A, B', None if there are none."""
        return join_business_units(SddReportUtils.get_business_units(model)) or None

    @staticmethod
    def roll_up_business_units(rows, rendered=None):
        """Show on each line from get_linetype_line the business units of that line and of the lines nested below it.

        Args:
            rows: Nested report lines.
            rendered: Optional set to collect the business unit text of every rolled up line in.

        Returns:
            set: All business units in the rows.

        """
        nested = set()
        for row in rows:
            nested |= SddReportUtils.roll_up_business_units(row.get('children', []), rendered)

        business_units = set(nested)
        for row in rows:
            if 'business_units' in row:
                row_business_units = row['business_units'] | nested
                text = join_business_units(row_business_units) or None
                row['business_unit_field'].value = text
                business_units |= row_business_units
                if rendered is not None and text:
                    rendered.add(text)

        return business_units

    @staticmethod
    def add_hosted_business_units(host_lines, hosted_lines):
        """Add the business units of the hosted lines to the host lines, for hosts that are not the parent of their guests.

        Args:
            host_lines: Report lines of the hosts, as returned by the line builders of the technologies.
            hosted_lines: Report lines of the machines hosted on those hosts, including the lines nested in them.

        """

        def collect(rows):
            business_units = set()
            for row in rows:
                business_units |= row.get('business_units', set()) | collect(row.get('children', []))
            return business_units

        hosted_business_units = collect(hosted_lines)
        for host_line in host_lines:
            for row in host_line.get('children', []):
                if 'business_units' in row:
                    row['business_units'] = row['business_units'] | hosted_business_units

    @staticmethod
    def join_warnings(*warnings):
        """Join optional warning strings into a single pipe-delimited value."""
        return ' | '.join(filter(None, warnings)) or None

    def get_linetype_line(self, linetype, parent_data, *parent_only):
        """Get line with Line Type and Source on top of parent_only data."""
        if not parent_data:
            return []

        if isinstance(parent_data, str | products.SoftwareProduct | tag.ConsolidatedTag):
            sources = None
        else:
            evidence_files = db.get_related_iter(parent_data, paths.ConsolidatedModel.to_evidence_files_from_raw_data)
            sources = '; '.join(
                file.name if file.inferred else file.path.removeprefix(str(settings.input_path))
                for file in evidence_files
            )

        line = [
            ReportField('Line Type', value=linetype),
            ReportField('Source', value=sources),
        ]

        include_business_unit = getattr(self, 'include_business_unit', False)
        business_units_getter = getattr(self, 'business_units_getter', None)
        business_unit_excluded_linetypes = getattr(self, 'business_unit_excluded_linetypes', set())
        row = {'data': line}
        if include_business_unit and linetype not in business_unit_excluded_linetypes:
            business_units = set()
            if business_units_getter and not isinstance(
                parent_data,
                str | products.SoftwareProduct | tag.ConsolidatedTag,
            ):
                business_units = business_units_getter(parent_data)

            business_unit_field = ReportField(
                'Business Unit',
                value=join_business_units(business_units) or None,
                required=False,
            )
            line.append(business_unit_field)
            row['business_units'] = business_units
            row['business_unit_field'] = business_unit_field

        line.extend(parent_only)
        return [row]
