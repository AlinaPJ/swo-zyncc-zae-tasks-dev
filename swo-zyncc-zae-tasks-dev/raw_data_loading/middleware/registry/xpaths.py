# %%
PASSTHROUGH = '/*'

# bea-product-information

BEA_ROOT = '/bea-product-information'

HOST = f'{BEA_ROOT}/host[@name]'

JAVA_INSTALLATION = f'{HOST}/java-installation'

# product with name and release_level
PRODUCT = f'{HOST}/product[@name][release[@level]]'

# components
COMPONENT = f'{PRODUCT}/release/component[@name]'

NESTED_COMPONENT = f'{COMPONENT}/component[@name]'

# registry

REGISTRY_ROOT = '/cie_rgy:registry'

DISTRIBUTION = f'{REGISTRY_ROOT}/cie_rgy:distributions/cie_rgy:distribution[@name][@version]'

FEATURE_COMPONENT = (
    f'{DISTRIBUTION}/cie_rgy:features/cie_rgy:feature[@name]/cie_rgy:components/cie_rgy:component[@name][@version]'
)

PRODUCT_FAMILY = f'{DISTRIBUTION}/cie_rgy:product-families/cie_rgy:product-family[@name]'
