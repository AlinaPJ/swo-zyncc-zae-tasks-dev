# %%
from zae_data_models.infrastructure import SoftwareComponentType

from inventory import software

SNOW_INSTALLED_SOFTWARE = {
    ('oracle', 'java se 8 (jre) update 211', '8', 'update 211'): {**software.ORACLE_JRE, 'version': '8u211'},
    ('vmware, inc', 'vmware esxi 6.5 (vmware)', '6.5', 'esxi'): {'publisher': 'vmware', 'name': 'vmware', 'version': '6.5', 'edition': 'esxi', 'type': SoftwareComponentType.OPERATING_SYSTEM},
    ('vmware, inc', 'vmware tools 11.0', '11.0', ''): {'publisher': 'vmware', 'name': 'vmware tools', 'version': '11.0', 'type': SoftwareComponentType.OTHER},
    ('vmware, inc', 'vmware vsphere 6 enterprise plus (vmware)', '6', 'enterprise plus'): {'publisher': 'vmware', 'name': 'vmware vsphere', 'version': '6', 'edition': 'enterprise plus', 'type': SoftwareComponentType.OTHER},
    ('vmware, inc', 'vmware vsphere 7.0 enterprise plus (vmware)', '7.0', 'enterprise plus'): {'publisher': 'vmware', 'name': 'vmware vsphere', 'version': '7.0', 'edition': 'enterprise plus', 'type': SoftwareComponentType.OTHER},
}
