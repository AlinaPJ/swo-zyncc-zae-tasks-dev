# %%
"""Azure Exports AHB computations for reporting.

Implements the business logic for Azure Hybrid Benefit (AHB) calculations,
translated from the original Kusto query logic.
"""

import json
import math
import re


def compute_ahb_cores(offer_type, vcpu):
    """Compute AHBCores based on OfferType and vCPU count for Windows.

    Windows Server licensing requires counting minimum 8 cores, unless it's MSDN (Dev/Test), which is free.

    Logic:
    - If OfferType contains 'MSDN' -> 0 cores
    - If OfferType contains 'DevTest' -> 0 cores
    - If vCPU count <= 8 -> 8 cores
    - Else -> vCPU value
    """
    if offer_type and 'MSDN' in offer_type:
        return 0
    if offer_type and 'DevTest' in offer_type:
        return 0

    vcpu_int = _safe_int(vcpu)
    if vcpu_int is None:
        return 0
    if vcpu_int <= 8:
        return 8
    return vcpu_int


def compute_std_ahb_cores(sku, offer_type, vcpu):
    """Compute STDAHBCores. Standard SQL licensing requires counting minimum 4 cores, unless it's MSDN (Dev/Test), which is free.

    Logic:
    - If sku (sql edition) contains 'Standard':
        - If OfferType contains 'MSDN' -> 0 cores
        - If vCPU <= 4 -> 4 cores
        - Else -> vCPU value
    - Else -> 0
    """
    sku_str = _normalize_sku(sku)
    if 'standard' not in sku_str.lower():
        return 0
    if offer_type and 'MSDN' in offer_type:
        return 0
    vcpu_int = _safe_int(vcpu)
    if vcpu_int is None:
        return 0
    if vcpu_int <= 4:
        return 4
    return vcpu_int


def compute_ent_ahb_cores(sku, offer_type, vcpu):
    """Compute ENTAHBCores. Enterprise SQL licensing requires counting minimum 4 cores, unless it's MSDN (Dev/Test), which is free.

    Logic:
    - If sku (sql edition) contains 'Enterprise':
        - If OfferType contains 'MSDN' -> 0 cores
        - If vCPU <= 4 -> 4 cores
        - Else -> vCPU value
    - Else -> 0
    """
    sku_str = _normalize_sku(sku)
    if 'enterprise' not in sku_str.lower():
        return 0
    if offer_type and 'MSDN' in offer_type:
        return 0
    vcpu_int = _safe_int(vcpu)
    if vcpu_int is None:
        return 0
    if vcpu_int <= 4:
        return 4
    return vcpu_int


def compute_sql_paas_std_ahb_cores(sku_tier, offer_type, vcore, additional_info=None):
    """Compute STDAHBcores for SQL PaaS.

    Computes the Standard AHB core count for SQL PaaS resources (e.g. Azure SQL Managed Instance,
    Azure SQL Database, Azure Elastic Pool).

    Input fields:
    - SKU tier: Service tier (Basic, Standard, Premium, GeneralPurpose, BusinessCritical, Hyperscale)
    - SKU Name: SKU name indicating service tier and compute generation (e.g., BC_Gen5, GP_Gen5, Standard, Basic)
    - Offer type:
        - EnterpriseAgreement_2014-09-01 --> Production Offer for Enterprise Agreement customers
        - MSDNDevTest_2014-09-01 --> non production offer for Visual Studio users (no license cost only compute rate)

    Logic step by step:

    - MSDN subscription → 0: If the offer type contains 'MSDN' (DevTest subscription), no AHB cores are counted.
    - Wrong tier → '': Standard AHB cores only apply to GeneralPurpose and Hyperscale tiers (Standard edition
      licensing). Other tiers return '' (not applicable, not zero).
    - No vCore → '': If the vCore count can't be parsed, returns '' — handles DTU-based resources.
    - Zero or negative vCores → 0: Sanity guard.
    - Otherwise → vCore count: AHB cores equals the vCore count directly (no minimum floor like VMs).
    """
    if offer_type and 'MSDN' in offer_type:
        return 0
    if not sku_tier or not any(
        sku_tier for sku_type in ['generalpurpose', 'hyperscale'] if sku_type in sku_tier.lower().replace(' ', '')
    ):
        return ''
    vcore_int = _safe_int(vcore)
    if not vcore_int:
        return ''
    if vcore_int <= 0:
        return 0
    return vcore_int


def compute_sql_paas_ent_ahb_cores(sku_tier, offer_type, vcore, additional_info=None):
    """Compute ENTAHBcores for SQL PaaS.

    Computes the Enterprise AHB core count for SQL PaaS resources (e.g. Azure SQL Managed Instance,
    Azure SQL Database, Azure Elastic Pool).

    Input fields:
    - SKU tier: Service tier (Basic, Standard, Premium, GeneralPurpose, BusinessCritical, Hyperscale)
    - SKU Name: SKU name indicating service tier and compute generation (e.g., BC_Gen5, GP_Gen5, Standard, Basic)
    - Offer type:
        - EnterpriseAgreement_2014-09-01 --> Production Offer for Enterprise Agreement customers
        - MSDNDevTest_2014-09-01 --> non production offer for Visual Studio users (no license cost only compute rate)

    Logic step by step:

    - MSDN subscription → 0: If the offer type contains 'MSDN' (DevTest subscription), no AHB cores are counted.
    - Wrong tier → '': Enterprise AHB cores only applies to the BusinessCritical tier (Enterprise edition
      licensing). Other tiers return '' (not applicable, not zero).
    - No vCore → '': If the vCore count can't be parsed, returns '' — handles DTU-based resources.
    - Zero or negative vCores → 0: Sanity guard.
    - Otherwise → vCore count: AHB cores equals the vCore count directly (no minimum floor like VMs).
    """
    if offer_type and 'MSDN' in offer_type:
        return 0
    if not sku_tier or 'businesscritical' not in sku_tier.lower().replace(' ', ''):
        return ''
    vcore_int = _safe_int(vcore)
    if not vcore_int:
        return ''
    if vcore_int <= 0:
        return 0
    return vcore_int


def compute_hybrid_benefit_windows_srv(license_type, offer_type):
    """Compute HybridBenefit for Windows Server VMs.

    Offer Types:
    - EnterpriseAgreement_2014-09-01 --> Production Offer for Enterprise Agreement customers Customer pays for license and compute
    - CSP_MG_2017-12-01 --> Production environment for CSP Customers License and Compute are charged
    - MSDNDevTest_2014-09-01 --> non production offer for Visual Studio users (no license cost only compute rate)

    Logic (for Windows VMs):

    +--------------------+----------------+------------------+------------------------------------------+
    | license_type       | offer_type     | Result           | Meaning                                  |
    +====================+================+==================+==========================================+
    | 'Windows_Server'   | contains 'MSDN'| 'YES - DevTest'  | AHB active, but on a DevTest subscription|
    +--------------------+----------------+------------------+------------------------------------------+
    | 'Windows_Server'   | anything else  | 'YES'            | AHB active on a production subscription  |
    +--------------------+----------------+------------------+------------------------------------------+
    | 'Windows-Client'   | any            | 'Windows Client' | Windows Client - no license                   |
    +--------------------+----------------+------------------+------------------------------------------+
    | anything else      | any            | 'NO'             | No AHB / not applicable                  |
    +--------------------+----------------+------------------+------------------------------------------+

    Note: Windows Server VMs don't have 'PAYG' DevTest differentiation;
    """
    if _is_windows_server_license(license_type):
        if offer_type and 'MSDN' in offer_type:
            return 'YES - DevTest'
        return 'YES'
    if _is_windows_client_license(license_type):
        return 'Windows Client'
    return 'NO'


def compute_hybrid_benefit_sql(license_type, offer_type):
    """Compute HybridBenefit for SQL files (SQL PaaS and SQL VMs).

    Determines whether a SQL VM or SQL PaaS resource is using the Azure Hybrid Benefit (AHB) —
    i.e. whether the customer is bringing their own SQL Server license instead of paying for it through Azure.

    Offer Types:
    - EnterpriseAgreement_2014-09-01 --> Production Offer for Enterprise Agreement customers Customer pays for license and compute
    - CSP_MG_2017-12-01 --> Production environment for CSP Customers License and Compute are charged
    - MSDNDevTest_2014-09-01 --> non production offer for Visual Studio users (no license cost only compute rate)

    Logic (for SQL files):

    +----------------+----------------+---------------+------------------------------------------+
    | license_type   | offer_type     | Result        | Meaning                                  |
    +================+================+===============+==========================================+
    | None / empty   | any            | 'NO'          | No license info → no AHB                 |
    +----------------+----------------+---------------+------------------------------------------+
    | 'AHUB'         | contains 'MSDN'| 'YES - DevTest'| AHB active, but on a DevTest subscription|
    +----------------+----------------+---------------+------------------------------------------+
    | 'PAYG'         | contains 'MSDN'| 'NO - DevTest' | Paying Azure rates, DevTest subscription |
    +----------------+----------------+---------------+------------------------------------------+
    | 'AHUB'         | anything else  | 'YES'         | AHB active on a production subscription  |
    +----------------+----------------+---------------+------------------------------------------+
    | anything else  | any            | 'NO'          | Paying Azure rates, no AHB               |
    +----------------+----------------+---------------+------------------------------------------+

    The key distinction from compute_hybrid_benefit_windows_srv is that SQL uses 'AHUB'/'PAYG' as license type values, while Windows Server uses 'Windows_Server'. The 'MSDN' check on offer_type is a secondary flag that identifies DevTest subscriptions, which get separate treatment in licensing reports.

    For SQL VMs, 'AHUB' means they use Azure Hybrid Benefit -> 'YES'.
    'PAYG' means Pay-As-You-Go -> 'NO'.
    """
    if not license_type:
        return 'NO'

    if license_type == 'AHUB' and offer_type and 'MSDN' in offer_type:
        return 'YES - DevTest'
    if license_type == 'PAYG' and offer_type and 'MSDN' in offer_type:
        return 'NO - DevTest'
    if license_type == 'AHUB':
        return 'YES'
    else:
        return 'NO'


def is_non_production_offer_type(offer_type):
    """Return True if the offer type contains 'msdn', 'dev', or 'test' (case-insensitive)."""
    return bool(offer_type) and any(keyword in offer_type.lower() for keyword in ('msdn', 'dev', 'test'))


NON_PRODUCTION_SUBSCRIPTION_KEYWORDS = ('test', 'acceptance', 'development')
# Abbreviations count only as whole tokens (start, middle or end of the name), so
# 'corp-accounting-prod' and 'corp-device-prod' stay Production.
NON_PRODUCTION_SUBSCRIPTION_TOKEN = re.compile(r'(?:^|[-_ .])(?:dev|tst|acc)(?=$|[-_ .])')


def compute_environment_designation(offer_type, subscription_name=None):
    """Compute Environment Designation based on Azure subscription offer type and subscription name.

    Logic (case-insensitive):
    - If OfferType contains 'msdn', 'dev', or 'test' -> 'Non-Production'
    - If SubscriptionName contains 'test', 'acceptance', or 'development' -> 'Non-Production'
    - If SubscriptionName contains 'dev', 'tst' or 'acc' as a whole token (delimited by '-', '_', '.', a space,
      or the start or end of the name) -> 'Non-Production'
    - Otherwise (including None) -> 'Production'
    """
    if is_non_production_offer_type(offer_type):
        return 'Non-Production'
    if subscription_name:
        name = subscription_name.strip().lower()
        if any(keyword in name for keyword in NON_PRODUCTION_SUBSCRIPTION_KEYWORDS):
            return 'Non-Production'
        if NON_PRODUCTION_SUBSCRIPTION_TOKEN.search(name):
            return 'Non-Production'
    return 'Production'


def compute_additional_info(sku_name):
    """Compute AdditionalInfo. Used for SQL PaaS reporting.

    Logic:
    - If SKUName contains 'GP_S_' -> 'Serverless Instance'
    - If SKUName contains 'basic' or 'Standard' or 'Premium' -> 'DTU size' (Database Transaction Unit)
    - Else -> ''
    """
    if not sku_name:
        return ''
    sku_lower = sku_name.lower()
    if 'gp_s_' in sku_lower:
        return 'Serverless Instance'
    if any(tier in sku_lower for tier in ('basic', 'standard', 'premium')):
        return 'DTU size'
    return ''


def compute_vcore(kind, sku, additional_info):
    """Compute vCore. Used for SQL PaaS reporting.

    Logic:
    - If (kind contains 'vCore' or sku contains 'Gen') AND AdditionalInfo != 'Serverless Instance':
        -> sku.capacity
    - Else -> ''
    """
    if additional_info == 'Serverless Instance':
        return ''

    sku_str = _normalize_sku(sku)
    kind_str = kind or ''

    if 'vcore' in kind_str.lower() or 'gen' in sku_str.lower():
        # Extract capacity from sku JSON
        capacity = _extract_sku_capacity(sku)
        if capacity is not None:
            return _safe_int(capacity)
    return ''


def compute_convert_to_std_cores(std_ahb_cores, ent_ahb_cores):
    """Compute ConverttoSTDcores. Used for SQL PaaS reporting.

    Logic:
    - If STDAHBcores >= 0 -> STDAHBcores
    - If ENTAHBcores > 0 -> ENTAHBcores * 4
    - Else -> 0
    """
    std = _safe_int(std_ahb_cores) or 0
    ent = _safe_int(ent_ahb_cores) or 0

    if std >= 0:
        return std
    if ent > 0:
        return ent * 4
    return 0


def compute_convert_to_ent_cores(std_ahb_cores, ent_ahb_cores):
    """Compute ConverttoENTcores. Used for SQL PaaS reporting.

    Logic:
    - If STDAHBcores >= 0 -> STDAHBcores / 4
    - If ENTAHBcores > 0 -> ENTAHBcores
    - Else -> 0
    """
    std = _safe_int(std_ahb_cores) or 0
    ent = _safe_int(ent_ahb_cores) or 0

    if std >= 0:
        return math.ceil(std / 4)
    if ent > 0:
        return ent
    return 0


_WINDOWS_SERVER_LICENSE_REGEX = re.compile(r'windows[\s_-]*server', re.IGNORECASE)
_WINDOWS_CLIENT_LICENSE_REGEX = re.compile(r'windows[\s_-]*client', re.IGNORECASE)


def _is_windows_server_license(license_type):
    """Return True for Windows Server license types from Azure exports."""
    return bool(license_type) and bool(_WINDOWS_SERVER_LICENSE_REGEX.search(license_type))


def _is_windows_client_license(license_type):
    """Return True for Windows Client license types from Azure exports."""
    return bool(license_type) and bool(_WINDOWS_CLIENT_LICENSE_REGEX.search(license_type))


def windows_product_type_from_azure_license(license_type):
    """Return the assumed Windows product type for an Azure license type, or None if it does not indicate one."""
    if _is_windows_client_license(license_type):
        return 'WIN_CLIENT'
    if _is_windows_server_license(license_type):
        return 'WIN_SVR_STD'
    return None


def _safe_int(value):
    """Safely convert a value to int, returning None on failure."""
    if value is None or value == '':
        return None
    try:
        return int(value)
    except (ValueError, TypeError):
        # Try float conversion for values like '2.0'
        try:
            return int(float(value))
        except (ValueError, TypeError):
            return None


def _normalize_sku(sku):
    """Normalize sku to a string for text-matching.

    SKU can be a JSON string (dict) or a plain string.
    For text matching, we return either the 'name' from the JSON or the raw string.
    """
    if not sku:
        return ''
    # Try parsing as JSON
    try:
        parsed = json.loads(sku.replace('""', '"'))
        if isinstance(parsed, dict):
            return parsed.get('name', str(parsed))
        return str(parsed)
    except (json.JSONDecodeError, AttributeError):
        return str(sku)


def _extract_sku_capacity(sku):
    """Extract the capacity field from a sku JSON string or dict."""
    if not sku:
        return None
    if isinstance(sku, dict):
        return sku.get('capacity')
    try:
        parsed = json.loads(sku.replace('""', '"'))
        if isinstance(parsed, dict):
            return parsed.get('capacity')
    except (json.JSONDecodeError, AttributeError):
        pass
    return None
