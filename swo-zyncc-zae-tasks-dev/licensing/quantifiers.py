# %%
import math

from functools import partial
from itertools import groupby

from inventory.utils import StrOrderedEnum
from licensing.metrics import NUP_PROC_VARIATIONS, Metric, MetricCategory, NupProcMetricSuffix


class Quantifier(StrOrderedEnum):
    def __init__(self, full_name, category):
        self.full_name = full_name
        self.category = category

    # PROC Quantifiers
    PROC = ('Processor', MetricCategory.PROC)
    PROC_SE = ('Processor SE', MetricCategory.PROC)
    PROC_SE_12 = ('Processor SE1-2', MetricCategory.PROC)

    # NUP Quantifiers
    NUP_ASSUMED_USAGE = ('NUP Assumed Usage', Metric.NUP_ASSUMED_USAGE.category)
    NUP_CLIENT_5 = ('5 NUP per Client', Metric.NUP_CLIENT_5.category)
    NUP_CLIENT_20 = ('20 NUP per Client', Metric.NUP_CLIENT_20.category)
    NUP_CLIENT_25 = ('25 NUP per Client', Metric.NUP_CLIENT_25.category)
    NUP_CLIENT_50 = ('50 NUP per Client', Metric.NUP_CLIENT_50.category)
    NUP_SERVER_10 = ('10 NUP per Server', Metric.NUP_SERVER_10.category)
    NUP_PROC_10 = ('10 NUP per Processor', NupProcMetricSuffix.NUP_PROC_10.category)
    NUP_PROC_10_SE = ('10 NUP per Processor SE', NupProcMetricSuffix.NUP_PROC_10.category)
    NUP_PROC_10_SE_12 = ('10 NUP per Processor SE1-2', NupProcMetricSuffix.NUP_PROC_10.category)
    NUP_PROC_25 = ('25 NUP per Processor', NupProcMetricSuffix.NUP_PROC_25.category)
    NUP_PROC_25_SE = ('25 NUP per Processor SE', NupProcMetricSuffix.NUP_PROC_25.category)
    NUP_PROC_25_SE_12 = ('25 NUP per Processor SE1-2', NupProcMetricSuffix.NUP_PROC_25.category)

    # Individuals
    INDIVIDUALS = ('Individuals', MetricCategory.INDIVIDUAL)


def get_quantifier(value, raise_error=False):
    try:
        return Quantifier[value.upper()]
    except KeyError:
        if raise_error:
            raise ValueError(f'Cannot find quantifier with the name {value.upper()}')
        return None


VCENTER_PROCESSOR_METRICS = [
    Metric.VMWARE_ALL_VCENTERS.name,
    Metric.VMWARE_VCENTER.name,
]

CLUSTER_PROCESSOR_METRICS = [
    Metric.VMWARE_CLUSTER.name,
]

BASE_PROCESSOR_METRICS = [
    Metric.VMWARE_STANDALONE_HOST.name,
    Metric.OVM_X86_POOL.name,
    Metric.OVM_X86_STANDALONE_HOST.name,
    Metric.OVM_X86_SUB_CAPACITY.name,
    # TODO: this metric is not yet calculated
    # Metric.OVM_SPARC_POOL.name,
    Metric.SOLARIS_ZONE_IN_OVM_SPARC_SUB_CAPACITY.name,
    Metric.OVM_SPARC_STANDALONE_HOST.name,
    Metric.OVM_SPARC_SUB_CAPACITY.name,
    Metric.SOLARIS_ZONE_IN_OVM_SPARC_PSET.name,
    Metric.PHYSICAL_MACHINE_HOST.name,
    Metric.SOLARIS_ZONE_IN_OVM_SPARC_STANDALONE_HOST.name,
    Metric.ORACLE_LINUX_KVM_STANDALONE_HOST.name,
    Metric.ORACLE_LINUX_KVM_SUB_CAPACITY.name,
    Metric.NPAR_STANDALONE_HOST.name,
    Metric.NPAR_SUB_CAPACITY.name,
    Metric.VPAR_STANDALONE_HOST.name,
    Metric.VPAR_SUB_CAPACITY.name,
    Metric.IVM_STANDALONE_HOST.name,
    Metric.IVM_SUB_CAPACITY.name,
    Metric.HYPER_V_STANDALONE_HOST.name,
    Metric.SOLARIS_ZONE_STANDALONE_HOST.name,
    Metric.SOLARIS_ZONE_PSET.name,
    Metric.SOLARIS_CAPPED_ZONE.name,
    Metric.SOLARIS_CAPPED_ZONE_IN_OVM_SPARC.name,
    Metric.IBM_LPAR_HOST.name,
    Metric.IBM_LPAR_CPU_POOL.name,
    Metric.IBM_LPAR.name,
    Metric.ORACLE_CLOUD_OCPU.name,
    Metric.AMAZON_CLOUD_VCPU.name,
    Metric.GOOGLE_CLOUD_VCPU.name,
    Metric.MICROSOFT_CLOUD_VCPU.name,
    Metric.NONAUTHORISED_CLOUD_VCPU.name,
    Metric.HARD_PARTITIONED_VM.name,
    Metric.SOFT_PARTITIONED_VM.name,
    Metric.FLOATING_MACHINE_HOST.name,
]

NAMED_USER_PLUS_METRICS = [
    Metric.NUP_ASSUMED_USAGE.name,
    Metric.NUP_CLIENT_5.name,
    Metric.NUP_CLIENT_20.name,
    Metric.NUP_CLIENT_25.name,
    Metric.NUP_CLIENT_50.name,
    Metric.NUP_SERVER_10.name,
]

INDIVIDUAL_METRICS = [
    Metric.INDIVIDUAL.name,
]

UNSUBBABLE_METRICS = [
    f'{metric.name}{suffix}{variant}'
    for suffix in [
        '',
        '_SE',
        '_SE_12',
    ]
    for variant in [
        '',
        *[f'_{nup_metric.name}' for nup_metric in NUP_PROC_VARIATIONS],
    ]
    for metric in [
        Metric.VMWARE_ALL_VCENTERS,
        Metric.VMWARE_VCENTER,
        Metric.VMWARE_CLUSTER,
        Metric.OVM_X86_POOL,
        Metric.OVM_SPARC_POOL,
    ]
]


def get_grouped_metrics(vmware_cluster=False):
    if vmware_cluster:
        processor_metrics = [
            *CLUSTER_PROCESSOR_METRICS,
            *BASE_PROCESSOR_METRICS,
        ]
    else:
        processor_metrics = [
            *VCENTER_PROCESSOR_METRICS,
            *CLUSTER_PROCESSOR_METRICS,
            *BASE_PROCESSOR_METRICS,
        ]

    standard_edition_processor_metrics = [f'{metric}_SE' for metric in processor_metrics]
    standard_edition_12_processor_metrics = [f'{metric}_SE_12' for metric in processor_metrics]

    nup_proc_quantifiers = {}

    for nup_proc_variation in NUP_PROC_VARIATIONS:
        nup_proc_quantifiers[nup_proc_variation.name] = [
            f'{metric}_{nup_proc_variation.name}' for metric in processor_metrics
        ]
        nup_proc_quantifiers[f'{nup_proc_variation.name}_SE'] = [
            f'{metric}_{nup_proc_variation.name}' for metric in standard_edition_processor_metrics
        ]
        nup_proc_quantifiers[f'{nup_proc_variation.name}_SE_12'] = [
            f'{metric}_{nup_proc_variation.name}' for metric in standard_edition_12_processor_metrics
        ]

    named_user_plus = {metric: [metric] for metric in NAMED_USER_PLUS_METRICS}

    return {
        Quantifier.PROC.name: processor_metrics,
        Quantifier.PROC_SE.name: standard_edition_processor_metrics,
        Quantifier.PROC_SE_12.name: standard_edition_12_processor_metrics,
        **nup_proc_quantifiers,
        **named_user_plus,
        Quantifier.INDIVIDUALS.name: INDIVIDUAL_METRICS,
    }


def check_availability_of_metrics(licensable_units, metrics):
    licensable_units_with_none_of_the_metrics = [
        licensable_unit
        for licensable_unit in licensable_units
        if not any(hasattr(licensable_unit, metric) for metric in metrics)
    ]

    return licensable_units_with_none_of_the_metrics


def classify_metric(metric):
    if metric.startswith('VMWARE_'):
        quantification_logic_group = 'vmware'
    elif metric.startswith('OVM_'):
        quantification_logic_group = 'ovm'
    else:
        quantification_logic_group = 'standard'
    return quantification_logic_group


def calculate_quantity(licensable_units, metrics, quantity_available=False):
    """Calculate the quantity for a specific metric.

    In some cases another metric can be seen as 'children' of a metric,
    these descendant metrics need to be calculated, if their value is less than
    that of the parent metric the value of the descendant is taken, since
    the parent is not fully used. But the sum of the children can not be
    greater than that of a parent.

    """
    quantity = 0
    components = []
    for key, group in groupby_metric(licensable_units, metrics[0]):
        if key:
            parent = getattr(group[0], metrics[0])

            # For ovm_x86_pool the quantity is a sorted list of quantities (highest first)
            # final quantity depends on number of licensable units in the group
            if metrics[0].startswith(Metric.OVM_X86_POOL.name):
                parent = sum(parent[: len(group)])
        else:
            # This key is not available for this group, so it should be 'ignored',
            # by setting it to infinity it will always be greater than children or
            # its ancestors.
            parent = math.inf

        if metrics[0] in UNSUBBABLE_METRICS and key:
            # If the metric is one of these, use that metric instead of calculating
            # sub-capacities.
            pass

        elif metrics[1:]:
            if classify_metric(metrics[0]) != classify_metric(metrics[1]) and quantity_available:
                # Don't move to the next Quantification Logic Group if there is a quantity
                # from the current group.
                pass
            else:
                # This is recursive so the result here may be from multiple different levels of descendants
                children, subcomponents = calculate_quantity(
                    group,
                    metrics[1:],
                    quantity_available or parent < math.inf,
                )
                if children < parent:
                    # Only use quantity of children if it is strictly less than parent
                    quantity += children
                    components.extend(subcomponents)
                    continue

        quantity += parent
        components.append(
            {
                'quantity': parent,
                'key': key,
                'metric': metrics[0],
            },
        )
    if not math.isinf(quantity):
        quantity = math.ceil(quantity)

    return quantity, components


def groupby_metric(licensable_units, metric):
    keyfunc = partial(metric_grouper, metric)
    for key, group in groupby(sorted(licensable_units, key=keyfunc), key=keyfunc):
        yield key, list(group)


def metric_grouper(metric, licensable_unit):
    return getattr(licensable_unit, f'{metric}_grouper', '')
