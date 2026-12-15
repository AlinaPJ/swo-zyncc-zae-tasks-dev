# %%
from enum import unique

from inventory.utils import StrOrderedEnum


@unique
class PhysicalMachineRepo(StrOrderedEnum):
    """Repository for physical machines.

    Member names use the following format:
        - MANUFACTURER_FAMILY_MODEL

    The following fields are supported:
        - family (str)
        - machine_type (str)
        - manufacturer (str)
        - memory_slots (int)
        - model (str)
        - number_of_sockets (int)
        - sources (list[str])

    """

    DELL_POWEREDGE_M630 = {
        'family': 'poweredge',
        'machine_type': 'server',
        'manufacturer': 'dell',
        'memory_slots': 24,
        'model': 'm630',
        'number_of_sockets': 2,
        'sources': [
            'https://i.dell.com/sites/csdocuments/Shared-Content_data-Sheets_Documents/en/aa/Dell-PowerEdge-M630-Spec-Sheet.pdf',
        ],
    }
    DELL_POWEREDGE_R340 = {
        'family': 'poweredge',
        'machine_type': 'server',
        'manufacturer': 'dell',
        'memory_slots': 4,
        'model': 'r340',
        'number_of_sockets': 1,
        'sources': [
            'https://i.dell.com/sites/csdocuments/Product_Docs/en/poweredge-r340-spec-sheet.pdf',
        ],
    }
    DELL_VOSTRO_270 = {
        'family': 'vostro',
        'machine_type': 'workstation',
        'manufacturer': 'dell',
        'memory_slots': 2,
        'model': '270',
        'number_of_sockets': 1,
        'sources': [
            "https://dl.dell.com/manuals/all-products/esuprt_desktop/esuprt_vostro_desktop/vostro-270_owner's%20manual_nl-nl.pdf",
        ],
    }
    HEWLETT_PACKARD_PROLIANT_BL460C_GEN10 = {
        'family': 'proliant',
        'machine_type': 'server',
        'manufacturer': 'hewlett packard',
        'memory_slots': 16,
        'model': 'bl460c gen10',
        'number_of_sockets': 2,
        'sources': [
            'https://buy.hpe.com/ie/en/servers/proliant-server-blades/proliant-bl400c-server-blades/proliant-bl460c-server-blade/hpe-proliant-bl460c-gen10-server-blade/p/1010025832',
        ],
    }
    HEWLETT_PACKARD_PROLIANT_BL460C_GEN9 = {
        'family': 'proliant',
        'machine_type': 'server',
        'manufacturer': 'hewlett packard',
        'memory_slots': 16,
        'model': 'bl460c gen9',
        'number_of_sockets': 2,
        'sources': [
            'https://support.hpe.com/hpesc/public/docDisplay?docId=c04347343&docLocale=en_US',
        ],
    }
    HEWLETT_PACKARD_PROLIANT_DL380_GEN10 = {
        'family': 'proliant',
        'machine_type': 'server',
        'manufacturer': 'hewlett packard',
        'memory_slots': 24,
        'model': 'dl380 gen10',
        'number_of_sockets': 2,
        'sources': [
            'https://buy.hpe.com/ie/en/servers/proliant-dl-servers/proliant-dl300-servers/proliant-dl380-server/hpe-proliant-dl380-gen10-server/p/1010026818',
        ],
    }
    HEWLETT_PACKARD_PROLIANT_DL380_GEN10_PLUS = {
        'family': 'proliant',
        'machine_type': 'server',
        'manufacturer': 'hewlett packard',
        'memory_slots': 32,
        'model': 'dl380 gen10 plus',
        'number_of_sockets': 2,
        'sources': [
            'https://buy.hpe.com/ie/en/servers/proliant-dl-servers/proliant-dl300-servers/proliant-dl380-server/hpe-proliant-dl380-gen10-plus-server/p/1013291298',
        ],
    }
    HEWLETT_PACKARD_SYNERGY_480_GEN10 = {
        'family': 'synergy',
        'machine_type': 'server',
        'manufacturer': 'hewlett packard',
        'memory_slots': 24,
        'model': '480 gen10',
        'number_of_sockets': 2,
        'sources': [
            'https://www.hpe.com/psnow/doc/a00008520enw?jumpid=in_lit-psnow-red',
        ],
    }
    LENOVO_THINKSTATION_P340 = {
        'family': 'thinkstation',
        'machine_type': 'workstation',
        'manufacturer': 'lenovo',
        'memory_slots': 4,
        'model': 'p340',
        'number_of_sockets': 1,
        'sources': [
            'https://pcsupport.lenovo.com/us/en/products/workstations/thinkstation-p-series-workstations/thinkstation-p340/?searchType=3&keyWordSearch=P340%20Workstation%20%28ThinkStation%29',
        ],
    }
    NUTANIX_X11_MULTI_NODE_8035_G7 = {
        'family': 'x11 multi-node',
        'machine_type': 'server',
        'manufacturer': 'nutanix',
        'memory_slots': 24,
        'model': '8035-g7',
        'number_of_sockets': 2,
        'sources': [
            'https://portal.nutanix.com/page/documents/details?targetId=System-Specs-G7-Multinode:sys-NX-8035-G7-r.html',
        ],
    }
    ORACLE_ORACLE_X86_SERVERS_X8_2 = {
        'family': 'oracle x86 servers',
        'machine_type': 'server',
        'manufacturer': 'oracle',
        'memory_slots': 12,
        'model': 'x8-2',
        'number_of_sockets': 2,
        'sources': [
            'https://docs.oracle.com/en/servers/x86/x8-2l/installation-guide/greoo.html',
        ],
    }

SPARC_HARDWARE = {
    # key is ('physical_machine.family', 'physical_machine.model', 'cpu.family', 'cpu.model', 'cpu.speed')
    ('sparc t-series', 'enterprise t5440', 'ultrasparc', 't2+', 1580): {
        'processors': 4,
        'cores_per_processor': 8,
        'threads_per_core': 8,
    },
    ('sparc t-series', 't4-2', 'sparc', 't4', 2850): {
        'processors': 2,
        'cores_per_processor': 8,
        'threads_per_core': 8,
    },
    ('sparc t-series', 't5-2', 'sparc', 't5', 3600): {
        'processors': 2,
        'cores_per_processor': 16,
        'threads_per_core': 8,
    },
    ('sparc t-series', 't5-2', 'sparc', 't5', None): {
        'processors': 2,
        'cores_per_processor': 16,
        'threads_per_core': 8,
    },
    ('sparc t-series', 't5-2', None, None, None): {
        'processors': 2,
        'cores_per_processor': 16,
        'threads_per_core': 8,
    },
    ('sparc t-series', 't7-1', 'sparc', 'm7', 4133): {
        'processors': 1,
        'cores_per_processor': 32,
        'threads_per_core': 8,
    },
    ('sparc t-series', 't7-1', 'sparc', 'm7', None): {
        'processors': 1,
        'cores_per_processor': 32,
        'threads_per_core': 8,
    },
    ('sparc t-series', 't8-2', 'sparc', 'm8', 5067): {
        'processors': 2,
        'cores_per_processor': 32,
        'threads_per_core': 8,
    },
}

AIX_HARDWARE = {
    # key is ('physical_machine.family', 'physical_machine.model', 'cpu.family', 'cpu.number_of_cores', 'cpu.speed')
    ('power10', '9043-mrx', 'power10', 12, 3200): {
        'processors': 4,
        'cores_per_processor': 12,
        'threads_per_core': 8,
    },
    ('power10', '9080-hex', 'power10', 12, 3600): {
        'processors': 16,
        'cores_per_processor': 12,
        'threads_per_core': 8,
    },
    ('power10', '9105-22a', 'power10', 8, 2450): {
        'processors': 1,
        'cores_per_processor': 8,
        'threads_per_core': 4,
    },
    ('power11', '9043-mru', 'power11', 12, 3250): {
        'processors': 2,
        'cores_per_processor': 12,
        'threads_per_core': 8,
    },
    ('power8', '8284-22a', 'power8', 10, 3420): {
        'processors':2,
        'cores_per_processor': 10,
        'threads_per_core': 8,
    },
    ('power8', '8284-22a', 'power8', 6, 3891): {
        'processors':2,
        'cores_per_processor': 6,
        'threads_per_core': 8,
    },
    ('power8', '8284-22a', 'power8', 8, 4150): {
        'processors':2,
        'cores_per_processor': 8,
        'threads_per_core': 8,
    },
    ('power9', '9009-42a', 'power9', 16, 3300): {
        'processors': 2,
        'cores_per_processor': 8,
        'threads_per_core': 8,
    },
    ('power9', '9009-42g', 'power9', 16, 3300): {
        'processors': 2,
        'cores_per_processor': 8,
        'threads_per_core': 8,
    },
    ('power9', '9080-m9s', 'power9', 8, 3400): {
        'processors': 4,
        'cores_per_processor': 8,
        'threads_per_core': 8,
    },
}

# %%
