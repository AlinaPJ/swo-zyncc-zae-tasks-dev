# %%
from taskrunner.test.utils import ZaeTestCase

from identification.reports.microsoft_sdd_report_utils import computations


class TestComputeAhbCores(ZaeTestCase):
    def test_msdn_returns_zero(self):
        self.assertEqual(computations.compute_ahb_cores('MSDNDevTest_2014-09-01', '4'), 0)

    def test_devtest_returns_zero(self):
        self.assertEqual(computations.compute_ahb_cores('DevTest_something', '8'), 0)

    def test_vcpu_lte_8_returns_8(self):
        self.assertEqual(computations.compute_ahb_cores('EnterpriseAgreement_2014-09-01', '4'), 8)
        self.assertEqual(computations.compute_ahb_cores('EnterpriseAgreement_2014-09-01', '8'), 8)

    def test_vcpu_gt_8_returns_vcpu(self):
        self.assertEqual(computations.compute_ahb_cores('EnterpriseAgreement_2014-09-01', '32'), 32)
        self.assertEqual(computations.compute_ahb_cores('EnterpriseAgreement_2014-09-01', '16'), 16)

    def test_none_vcpu_returns_zero(self):
        self.assertEqual(computations.compute_ahb_cores('EnterpriseAgreement_2014-09-01', None), 0)

    def test_none_offer_type_with_vcpu(self):
        self.assertEqual(computations.compute_ahb_cores(None, '4'), 8)
        self.assertEqual(computations.compute_ahb_cores(None, '16'), 16)


class TestComputeStdAhbCores(ZaeTestCase):
    def test_standard_sku_msdn_returns_zero(self):
        self.assertEqual(computations.compute_std_ahb_cores('Standard', 'MSDNDevTest_2014-09-01', '4'), 0)

    def test_standard_sku_vcpu_lte_4_returns_4(self):
        self.assertEqual(computations.compute_std_ahb_cores('Standard', 'EnterpriseAgreement_2014-09-01', '2'), 4)
        self.assertEqual(computations.compute_std_ahb_cores('Standard', 'EnterpriseAgreement_2014-09-01', '4'), 4)

    def test_standard_sku_vcpu_gt_4_returns_vcpu(self):
        self.assertEqual(computations.compute_std_ahb_cores('Standard', 'EnterpriseAgreement_2014-09-01', '8'), 8)

    def test_non_standard_sku_returns_zero(self):
        self.assertEqual(computations.compute_std_ahb_cores('Enterprise', 'EnterpriseAgreement_2014-09-01', '8'), 0)

    def test_standard_in_json_sku(self):
        sku = '{"name":"Standard","tier":"Standard","capacity":20}'
        self.assertEqual(computations.compute_std_ahb_cores(sku, 'EnterpriseAgreement_2014-09-01', '4'), 4)


class TestComputeSqlPaasStdAhbCores(ZaeTestCase):
    def test_general_purpose_returns_vcore(self):
        self.assertEqual(
            computations.compute_sql_paas_std_ahb_cores(
                'GeneralPurpose',
                'EnterpriseAgreement_2014-09-01',
                '6',
            ),
            6,
        )

    def test_general_purpose_msdn_returns_zero(self):
        self.assertEqual(
            computations.compute_sql_paas_std_ahb_cores(
                'GeneralPurpose',
                'MSDNDevTest_2014-09-01',
                '6',
            ),
            0,
        )

    def test_dtu_standard_tier_returns_empty_string(self):
        self.assertEqual(
            computations.compute_sql_paas_std_ahb_cores(
                'Standard',
                'EnterpriseAgreement_2014-09-01',
                '20',
            ),
            '',
        )

    def test_business_critical_tier_returns_empty_string(self):
        self.assertEqual(
            computations.compute_sql_paas_std_ahb_cores(
                'BusinessCritical',
                'EnterpriseAgreement_2014-09-01',
                '4',
            ),
            '',
        )


class TestComputeSqlPaasEntAhbCores(ZaeTestCase):
    def test_business_critical_returns_vcore(self):
        self.assertEqual(
            computations.compute_sql_paas_ent_ahb_cores(
                'BusinessCritical',
                'EnterpriseAgreement_2014-09-01',
                '8',
            ),
            8,
        )

    def test_business_critical_msdn_returns_zero(self):
        self.assertEqual(
            computations.compute_sql_paas_ent_ahb_cores(
                'BusinessCritical',
                'MSDNDevTest_2014-09-01',
                '4',
            ),
            0,
        )

    def test_general_purpose_tier_returns_empty_string(self):
        self.assertEqual(
            computations.compute_sql_paas_ent_ahb_cores(
                'GeneralPurpose',
                'EnterpriseAgreement_2014-09-01',
                '6',
            ),
            '',
        )


class TestComputeEntAhbCores(ZaeTestCase):
    def test_enterprise_sku_msdn_returns_zero(self):
        self.assertEqual(computations.compute_ent_ahb_cores('Enterprise', 'MSDNDevTest_2014-09-01', '4'), 0)

    def test_enterprise_sku_vcpu_lte_4_returns_4(self):
        self.assertEqual(computations.compute_ent_ahb_cores('Enterprise', 'EnterpriseAgreement_2014-09-01', '2'), 4)
        self.assertEqual(computations.compute_ent_ahb_cores('Enterprise', 'EnterpriseAgreement_2014-09-01', '4'), 4)

    def test_enterprise_sku_vcpu_gt_4_returns_vcpu(self):
        self.assertEqual(computations.compute_ent_ahb_cores('Enterprise', 'EnterpriseAgreement_2014-09-01', '32'), 32)

    def test_non_enterprise_sku_returns_zero(self):
        self.assertEqual(computations.compute_ent_ahb_cores('Standard', 'EnterpriseAgreement_2014-09-01', '8'), 0)


class TestComputeHybridBenefitWindowsSrv(ZaeTestCase):
    def test_windows_server_msdn(self):
        self.assertEqual(
            computations.compute_hybrid_benefit_windows_srv('Windows_Server', 'MSDNDevTest_2014-09-01'),
            'YES - DevTest',
        )

    def test_windows_server_enterprise_agreement(self):
        self.assertEqual(
            computations.compute_hybrid_benefit_windows_srv('Windows_Server', 'EnterpriseAgreement_2014-09-01'),
            'YES',
        )

    def test_windows_client(self):
        self.assertEqual(
            computations.compute_hybrid_benefit_windows_srv('Windows-Client', 'EnterpriseAgreement_2014-09-01'),
            'Windows Client',
        )

    def test_no_license_type(self):
        self.assertEqual(
            computations.compute_hybrid_benefit_windows_srv(None, 'EnterpriseAgreement_2014-09-01'),
            'NO',
        )

    def test_payg_license_type(self):
        self.assertEqual(
            computations.compute_hybrid_benefit_windows_srv('PAYG', 'EnterpriseAgreement_2014-09-01'),
            'NO',
        )

    def test_license_type_is_matched_with_regex(self):
        self.assertEqual(
            computations.compute_hybrid_benefit_windows_srv('windows server', 'EnterpriseAgreement_2014-09-01'),
            'YES',
        )
        self.assertEqual(
            computations.compute_hybrid_benefit_windows_srv('Windows_Client', 'EnterpriseAgreement_2014-09-01'),
            'Windows Client',
        )


class TestWindowsProductTypeFromAzureLicense(ZaeTestCase):
    def test_client_variants(self):
        for license_type in ('Windows-Client', 'Windows_Client', 'windows client', 'WINDOWS_CLIENT'):
            with self.subTest(license_type=license_type):
                self.assertEqual('WIN_CLIENT', computations.windows_product_type_from_azure_license(license_type))

    def test_server_variants(self):
        for license_type in ('Windows_Server', 'Windows Server', 'windows-server', 'Windows_Server_2019'):
            with self.subTest(license_type=license_type):
                self.assertEqual('WIN_SVR_STD', computations.windows_product_type_from_azure_license(license_type))

    def test_unrelated_license_types_return_none(self):
        for license_type in (None, '', 'PAYG', 'AHUB'):
            with self.subTest(license_type=license_type):
                self.assertIsNone(computations.windows_product_type_from_azure_license(license_type))


class TestComputeHybridBenefitSql(ZaeTestCase):
    def test_ahub_msdn(self):
        self.assertEqual(
            computations.compute_hybrid_benefit_sql('AHUB', 'MSDNDevTest_2014-09-01'),
            'YES - DevTest',
        )

    def test_ahub_enterprise_agreement(self):
        self.assertEqual(
            computations.compute_hybrid_benefit_sql('AHUB', 'EnterpriseAgreement_2014-09-01'),
            'YES',
        )

    def test_payg(self):
        self.assertEqual(
            computations.compute_hybrid_benefit_sql('PAYG', 'EnterpriseAgreement_2014-09-01'),
            'NO',
        )

    def test_none_license_type(self):
        self.assertEqual(
            computations.compute_hybrid_benefit_sql(None, 'EnterpriseAgreement_2014-09-01'),
            'NO',
        )


class TestComputeAdditionalInfo(ZaeTestCase):
    def test_gp_s_serverless(self):
        self.assertEqual(computations.compute_additional_info('GP_S_Gen5'), 'Serverless Instance')

    def test_basic_dtu(self):
        self.assertEqual(computations.compute_additional_info('Basic'), 'DTU size')

    def test_standard_dtu(self):
        self.assertEqual(computations.compute_additional_info('Standard'), 'DTU size')

    def test_premium_dtu(self):
        self.assertEqual(computations.compute_additional_info('Premium'), 'DTU size')

    def test_gp_gen5_empty(self):
        self.assertEqual(computations.compute_additional_info('GP_Gen5'), '')

    def test_none_empty(self):
        self.assertEqual(computations.compute_additional_info(None), '')


class TestComputeVcore(ZaeTestCase):
    def test_vcore_kind_with_capacity(self):
        sku = '{"name":"GP_Gen5","tier":"GeneralPurpose","capacity":6,"family":"Gen5"}'
        self.assertEqual(computations.compute_vcore('v12.0,user,vcore', sku, ''), 6)

    def test_gen_sku_with_capacity(self):
        sku = '{"name":"GP_Gen5","tier":"GeneralPurpose","capacity":2,"family":"Gen5"}'
        self.assertEqual(computations.compute_vcore('v12.0,user', sku, ''), 2)

    def test_serverless_instance_returns_empty(self):
        sku = '{"name":"GP_S_Gen5","capacity":2}'
        self.assertEqual(computations.compute_vcore('v12.0,user,vcore', sku, 'Serverless Instance'), '')

    def test_no_vcore_no_gen(self):
        sku = '{"name":"Standard","tier":"Standard","capacity":20}'
        self.assertEqual(computations.compute_vcore('v12.0,user', sku, 'DTU size'), '')


class TestComputeConvertToStdCores(ZaeTestCase):
    def test_std_positive(self):
        self.assertEqual(computations.compute_convert_to_std_cores(6, 0), 6)

    def test_std_zero(self):
        self.assertEqual(computations.compute_convert_to_std_cores(0, 0), 0)

    def test_ent_positive_when_std_negative(self):
        # STDAHBcores >= 0 always takes precedence in this logic
        # since _safe_int returns 0 as default
        self.assertEqual(computations.compute_convert_to_std_cores(0, 4), 0)


class TestComputeConvertToEntCores(ZaeTestCase):
    def test_std_positive(self):
        self.assertEqual(computations.compute_convert_to_ent_cores(8, 0), 2)

    def test_std_zero(self):
        self.assertEqual(computations.compute_convert_to_ent_cores(0, 0), 0)

    def test_ent_positive_when_std_negative(self):
        self.assertEqual(computations.compute_convert_to_ent_cores(0, 4), 0)
