# %%
from licensing.metrics import get_metric_category_for_entitlement
from transformations import base_validators
from transformations.exceptions import ValidationError


def is_valid_metric(value, raw_data_model):
    base_validators.is_not_none(value, raw_data_model)

    if not get_metric_category_for_entitlement(value):
        raise ValidationError(f"Entitlement metric '{value}' does not match any supported metric categories")


def is_not_none_for_active_licenses(value, raw_data_model):
    if raw_data_model.license_status and raw_data_model.license_status.lower() == 'active':
        base_validators.is_not_none(value, raw_data_model)


def is_valid_entitled_entity(value, raw_data_model):
    """Entitled Entity can be None only if Contracting Entity is provided."""
    if value is None and not raw_data_model.contracting_entity:
        raise ValidationError(
            'Entitled Entity and Contracting Entity fields are none. Please contact the Entitlements Specialist.',
        )


def is_valid_license_status(value, raw_data_model):
    """Additional license status can be accepted in special cases. If so, add the expected value to this tuple."""
    base_validators.is_one_of(value, raw_data_model, values=('active', 'inactive', 'out of scope'))


def is_valid_support_status(value, raw_data_model):
    """Support status should be either active or expired. No other values are expected."""
    base_validators.is_one_of(value, raw_data_model, values=('active', 'expired', 'future'))


def is_valid_purchase_type(value, raw_data_model):
    """Purchase type should be one of the known values."""
    base_validators.is_one_of(value, raw_data_model, values=('hardware', 'other', 'software', 'subscription'))


def is_valid_license_type(value, raw_data_model):
    """License type should be one of the known values. Add new values to this tuple if needed."""
    base_validators.is_one_of(
        value,
        raw_data_model,
        values=(
            'assigned',
            'certified',
            'converted & replaced',
            'converted',
            'expired',
            'expired subscription',
            'migrated',
            'new',
            'replaced',
            'restated',
            'shelved',
            'terminated',
            'upgrade',
        ),
    )


def is_valid_quantity(value, raw_data_model, allow_none=False):
    """Total quantity can be an integer or a non-empty string (e.g. 'Unlimited', 'ULA', 'Up to 100')."""
    if allow_none and value is None:
        return
    base_validators.is_not_none(value, raw_data_model)


def is_valid_currency(value: str, raw_data_model, allow_none=True):
    """Check if the value is either a 3 character string (currency code) or a float (currency value)."""
    if not allow_none:
        base_validators.is_not_none(value, raw_data_model)

    if value and value.isalpha():
        if len(value) != 3:
            raise ValidationError(f"Currency value '{value}' does not contain valid currency ISO code")
    else:
        base_validators.is_float(value, raw_data_model, allow_none)
