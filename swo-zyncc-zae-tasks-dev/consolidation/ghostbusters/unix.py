# %%
from zae_data_models import infrastructure, tangible, unix

CONSOLIDATIONS = [
    {
        'name': 'AbstractMachine from various unix sources to Uname',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'origin_source': [
            unix.Cpuinfo,
            unix.Getconf,
            unix.DmiType1DecodedValues,
            unix.DmiType4DecodedValues,
            unix.Hpvmstatus,
            unix.Lscpu,
            unix.OracleRelease,
            unix.Prtdiag,
            unix.Ps,
            unix.Psrinfo,
            unix.Setboot,
            unix.Uname,
            unix.VirshList,
            unix.VirshVirtual,
            unix.Virtinfo,
            unix.VparstatusW,
        ],
        'origin_filters': {
            '_reliability': 0,
        },
        'destination_source': unix.Uname,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
    {
        'name': 'PhysicalMachine from LparstatIw to Prtconf',
        'model_class': tangible.ConsolidatedPhysicalMachine,
        'origin_source': unix.LparstatIw,
        'origin_filters': {
            '_reliability': 0,
        },
        'destination_source': unix.Prtconf,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
    {
        'name': 'AbstractMachine from Prtconf to LparstatIw',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'origin_source': unix.Prtconf,
        'origin_filters': {
            '_reliability': 0,
        },
        'destination_source': unix.LparstatIw,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
    {
        'name': 'PhysicalMachine from unix.PrtdiagVirtualCpus to Prtdiag',
        'model_class': tangible.ConsolidatedPhysicalMachine,
        'origin_source': unix.PrtdiagVirtualCpus,
        'origin_filters': {
            '_reliability': 0,
        },
        'destination_source': unix.Prtdiag,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
    {
        'name': 'PhysicalMachine from IoscanFkcProcessor to Machinfo',
        'model_class': tangible.ConsolidatedPhysicalMachine,
        'origin_source': unix.IoscanFkcProcessor,
        'origin_filters': {
            '_reliability': 0,
        },
        'destination_source': unix.Machinfo,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
]
