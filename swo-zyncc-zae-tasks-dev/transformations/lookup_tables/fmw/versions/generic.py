# %%
# This lookup table is used by the regex lookup table (partial_installation_paths.py).
# It contains versions that belong to third party (non-oracle and non-java) software.
from transformations.utils import escape_keys

VERSIONS = {
    '2018.1.3': {'version': '2018.1.3'},
    '2018.1.5': {'version': '2018.1.5'},
    '2020.3': {'version': '2020.3'},
    '2021.1.1': {'version': '2021.1.1'},
    '2021.1.3': {'version': '2021.1.3'},
    '2021.2': {'version': '2021.2'},
    '2021.2.1': {'version': '2021.2.1'},
    '2021.2.2': {'version': '2021.2.2'},
    '2021.2.3': {'version': '2021.2.3'},
    '2021.3': {'version': '2021.3'},
    '2022.1.1': {'version': '2022.1.1'},
    '2022.1.2': {'version': '2022.1.2'},
}

ESCAPED_VERSIONS = escape_keys(VERSIONS)
