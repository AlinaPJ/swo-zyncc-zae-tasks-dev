# %%
"""Helpers to combine `business_unit` tags into a single value for reports."""

from first import first


def get_business_unit_values(tags):
    """Get the business unit values of the tags, preferring provided tags over non-provided ones.

    Args:
        tags: Tag records, other keys than `business_unit` are ignored. Any iterable, also a generator.

    Returns:
        set[str]: The business units of the provided tags, or of the non-provided tags if none are provided.

    """
    tags = list(tags)
    return (
        first(
            {tag.value for tag in tags if tag.key == 'business_unit' and tag.provided == provided}
            for provided in [True, False]
        )
        or set()
    )


def join_business_units(business_units):
    """Join business units into sorted, comma-separated text, e.g. 'A, B, C'. Empty when there are none."""
    return ', '.join(sorted(business_units))
