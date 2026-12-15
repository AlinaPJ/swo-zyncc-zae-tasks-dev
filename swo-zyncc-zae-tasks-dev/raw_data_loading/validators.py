# %%
def valid(subsection_statuses):
    """Return True, always valid."""
    return True


def only_one(subsection_statuses):
    """Check if the section and exactly one of the subsections are valid."""
    return subsection_statuses.count(True) == 1
