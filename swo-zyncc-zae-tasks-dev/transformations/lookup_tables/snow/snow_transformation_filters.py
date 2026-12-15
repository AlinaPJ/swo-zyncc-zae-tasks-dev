# %%
ALL_COMPUTERS_PHYSICAL_HYPERVISORS = {
    'Microsoft Hyper-V',
    None,
}

ALL_COMPUTERS_VIRTUAL_HYPERVISORS = {
    'Amazon EC2',
    'Citrix XenServer',
    'Microsoft Azure',
    'Microsoft Hyper-V',
    'Oracle Virtual Platform',
    'Parallels Virtual Platform',
    'Red Hat Enterprise Virtualization',
    'Red Hat KVM Virtual Platform',
    'Solaris Zones',
    'VMware Virtual Platform',
    'oVirt',
    None,
}

# Manufacturers of virtual AllComputers without hypervisor that share the generic virtual route.
# All of them are known virtual vendors in machine_models.VIRTUAL_VENDORS; the 'Manufacturer check' section
# excludes the same list, so a supported vendor can never be accepted by one and rejected by the other.
ALL_COMPUTERS_GENERIC_VIRTUAL_MANUFACTURERS = (
    'Bochs',
    'KVM',
    'Nutanix',
    'Open Virtualization Alliance',
    'OpenStack Foundation',
    'Oracle Corporation/Innotek GmbH',
    'Parallels International GmbH.',
    'Parallels Software International Inc.',
    'QEMU',
    'Red Hat',
    'Xen',
    'innotek GmbH',
    'oVirt',
)

ALL_VIRTUAL_SERVERS_HYPERVISORS = {
    'Amazon EC2',
    'Citrix XenServer',
    'Microsoft Azure',
    'Microsoft Hyper-V',
    'Parallels Virtual Platform',
    'Red Hat Enterprise Virtualization',
    'Solaris Zones',
    'VMware Virtual Platform',
    'oVirt',
    None,
}

ALL_VIRTUAL_SERVERS_MANUFACTURERS = {
    'Amazon EC2',
    'Amazon.com, Inc.',
    'Apple Inc.',
    'HP',
    'Microsoft Corporation',
    'Microsoft',
    'Nutanix',
    'Open Virtualization Alliance',
    'Oracle Corporation/Innotek GmbH',
    'Parallels Software International Inc.',
    'Red Hat',
    'VMWare, Inc.',
    'VMware inc',
    'VMware, Inc.',
    'Xen',
    'innotek GmbH',
}

PHYSICAL_AND_VIRTUAL_SERVERS_PER_DATACENTER_HYPERVISORS = {
    'Microsoft Hyper-V',
    'VMware vSphere',
    'Other',
    None,
}

COMBINED_COMPUTER_TYPES_HYPERVISOR = {
    ('Desktop', None),
    ('Notebook', None),
    ('Physical Host', None),
    ('Physical Server', None),
    ('Virtual Desktop (VDI)', 'Microsoft Azure'),
    ('Virtual Server', 'Microsoft Azure'),
    ('Virtual Server', 'Microsoft Hyper-V'),
    ('Virtual Workstation', 'Microsoft Azure'),
}

ALL_DATACENTERS_HYPER_V_PLATFORMS = {
    'Hyper-V',
    'Microsoft Hyper-V',
}

ALL_DATACENTERS_PLATFORMS = ALL_DATACENTERS_HYPER_V_PLATFORMS | {'Microsoft Azure'}

DEPLOYMENT_CHECK_SOURCES = {
    'Active Directory',
    'Azure',
    'Virtual Management Option',
    None,
}
