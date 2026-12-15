from zae_data_models.licensing import QuantificationLevel

from taskrunner.task_utils.reporting import ExcelReport

from licensing.reports.software_compliance_overview import SoftwareComplianceOverviewReport

# %%
INPUT = ['generate_reports']
OUTPUT = ['file~6_software_compliance_overview_vmware_cluster.xlsx', 'sco_vmware_report', 'sco_bu_vmware_report']


# %%
def generate_software_report():
    level = QuantificationLevel.CLUSTER
    # Generate the software compliance overview report for VMware cluster.
    with ExcelReport('6_software_compliance_overview_vmware_cluster.xlsx', use_defaults=True) as report:
        sco_vmware_report = SoftwareComplianceOverviewReport(sheet_type='Software Compliance Overview').get_report(
            level,
        )
        report.add_styled_nested_data_sheet(
            **sco_vmware_report,
            name='Software Compliance Overview',
        )

        sco_bu_vmware_report = SoftwareComplianceOverviewReport(sheet_type='SCO - Business Units').get_report(level)
        report.add_styled_nested_data_sheet(
            **sco_bu_vmware_report,
            name='SCO - Business Units',
        )

    return sco_vmware_report, sco_bu_vmware_report


# %%
def run(*args):
    sco_vmware_report, sco_bu_vmware_report = generate_software_report()
    return {
        'file~6_software_compliance_overview_vmware_cluster.xlsx': True,
        'sco_vmware_report': sco_vmware_report,
        'sco_bu_vmware_report': sco_bu_vmware_report,
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
