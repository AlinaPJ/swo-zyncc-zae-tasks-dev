# %%
from enum import StrEnum

from zae_data_models import (
    FROM,
    TO,
    azure_exports,
    files,
    fnms,
    generic,
    infrastructure,
    oracle_db,
    relations,
    tag,
    tangible,
    unix,
    vmw_pcli,
    windows,
)

from taskrunner.graphdb import model_graph
from taskrunner.test.utils import ZaeTestCase

from shared import consolidated_paths as paths
from shared import raw_paths


def _str_enums(module):
    return {
        value
        for value in vars(module).values()
        if isinstance(value, type) and issubclass(value, StrEnum) and value is not StrEnum
    }


# Origin model for every raw_paths StrEnum. A dict maps member name → origin when
# members of one enum do not share a starting model.
RAW_PATH_ORIGINS = {
    raw_paths.EvidenceSet: files.EvidenceSet,
    raw_paths.EvidenceFile: files.EvidenceFile,
    raw_paths.RawDataModel: generic.ProcessedMetadata,
    raw_paths.GenericProcessedMetadata: generic.ProcessedMetadata,
    raw_paths.GenericRawMachine: generic.RawCpu,
    raw_paths.WindowsRawMachine: windows.Win32Processor,
    raw_paths.AzureExportsResourceProperties: azure_exports.ResourceProperties,
    raw_paths.FnmsApplication: fnms.Application,
    raw_paths.FnmsEvidencePropertiesRaw: fnms.EvidenceProperties,
    raw_paths.FnmsInstallation: fnms.Installation,
    raw_paths.FnmsVirtualDevicesAndClusters: fnms.VirtualDevicesAndClusters,
    raw_paths.VmwPcliVmhostContainedBy: vmw_pcli.Virtualmachine,
    raw_paths.VmwPcliRawVcenter: vmw_pcli.Vmhost,
    raw_paths.VmwPcliVirtualmachine: vmw_pcli.Virtualmachine,
    raw_paths.VmwPcliHwInventoryInformation: files.EvidenceFile,
    raw_paths.OracleDbDbaFeatureUsageStatistics: files.EvidenceFile,
    raw_paths.OracleDbMgmtLicenseDefinitions: oracle_db.MgmtLicenseDefinitions,
    raw_paths.OracleDbSiblingLookup: {
        'to_sibling_dba_users_username': oracle_db.DbaUsers,
        'to_sibling_dba_dv_realm': oracle_db.DbaUsers,
        'to_mgmt_targets_to_mgmt_license_confirmation_confirmed_time_notin': oracle_db.MgmtLicenseDefinitions,
    },
    raw_paths.UnixSiblingLookup: unix.Lscpu,
    raw_paths.UnixLdmListOResgmt: unix.LdmListOResgmt,
    raw_paths.UnixZonecfg: unix.Zonecfg,
    raw_paths.UnixMachinfo: unix.Machinfo,
    raw_paths.UnixIcapstatus: unix.Icapstatus,
    raw_paths.UnixVirsh: unix.VirshVirtual,
    raw_paths.UnixLscpu: unix.Lscpu,
    raw_paths.EvidenceFileFoundModels: files.EvidenceFile,
    raw_paths.AbstractMachine: infrastructure.AbstractMachine,
    raw_paths.PhysicalMachine: tangible.PhysicalMachine,
    raw_paths.VirtualConfiguration: infrastructure.VirtualConfiguration,
    raw_paths.SoftwareComponent: infrastructure.SoftwareComponent,
    raw_paths.Database: infrastructure.Database,
    raw_paths.Tag: tag.Tag,
}


def _member_origins(path_enum, origin_spec):
    if isinstance(origin_spec, dict):
        missing = {member.name for member in path_enum} - origin_spec.keys()
        extra = origin_spec.keys() - {member.name for member in path_enum}
        if missing or extra:
            raise AssertionError(
                f'{path_enum.__name__} origin map does not match members. missing={sorted(missing)} extra={sorted(extra)}',
            )
        return origin_spec.items()
    return ((member.name, origin_spec) for member in path_enum)


class PathsTest(ZaeTestCase):
    def test_verified_consolidated_paths(self):
        for model_class, path_enum in (
            (infrastructure.ConsolidatedAbstractMachine, paths.ConsolidatedAbstractMachine),
            (infrastructure.AbstractMachine, paths.AbstractMachine),
            (tangible.ConsolidatedPhysicalMachine, paths.ConsolidatedPhysicalMachine),
            (tangible.PhysicalMachine, paths.PhysicalMachine),
        ):
            for path in path_enum:
                with self.subTest(model_class=model_class.__name__, name=path.name):
                    # Registry members may terminate at a field or lookup operator
                    # (e.g. name, like, in), not only *_id.
                    model_graph.verify_paths(model_class, path, allow_field=True)

    def test_raw_path_origins_cover_every_enum(self):
        self.assertEqual(
            _str_enums(raw_paths),
            set(RAW_PATH_ORIGINS),
            'Add every raw_paths StrEnum to RAW_PATH_ORIGINS with its valid origin model(s).',
        )

    def test_verified_raw_paths(self):
        for path_enum, origin_spec in RAW_PATH_ORIGINS.items():
            for name, model_class in _member_origins(path_enum, origin_spec):
                path = getattr(path_enum, name)
                with self.subTest(enum=path_enum.__name__, model_class=model_class.__name__, name=name):
                    model_graph.verify_paths(model_class, path, allow_field=True)

    def test_dynamic_path_helpers(self):
        model = infrastructure.ConsolidatedAbstractMachine
        raw_model = infrastructure.AbstractMachine
        self.assertIn('id', paths.compose_field(paths.TO_RAW_DATA, 'id'))
        self.assertIn('like', paths.compose_field(paths.TO_RAW_DATA, 'name', 'like'))
        self.assertTrue(paths.related(relations.Has, TO, model))
        self.assertTrue(paths.consolidates_chain(model, raw_model))
        self.assertTrue(paths.ghost_joined_to_abstract_machine(model, FROM, raw_model))
        self.assertTrue(paths.ghost_proves_from_source(raw_model, model))
        self.assertTrue(paths.raw_proves_from(raw_model))
        self.assertTrue(paths.is_allocated_to(model))
        self.assertTrue(paths.virtualconfig_via_vmhost_from(vmw_pcli.Vmhost))

        self.assertIn('id', raw_paths.compose_field(raw_paths.TO_TRANSFORMED, 'id'))
        self.assertTrue(raw_paths.found_in_from(generic.ProcessedMetadata))
        self.assertTrue(raw_paths.proves_from(generic.ProcessedMetadata))
        self.assertTrue(raw_paths.evidence_set_to_model(oracle_db.GvInstance))
