# %%
from transformations.utils import escape_keys

VERSIONS = {
    '': {},
    '10': {'version': '10'},
    '10.0.0.0': {'version': '10.0.0'},
    '10.0.1.0': {'version': '10.0.1'},
    '10.3': {'version': '10.3.0'},
    '10.3.0.0': {'version': '10.3.0'},
    '10.3.1.0': {'version': '10.3.1'},
    '10.3.2.0': {'version': '10.3.2'},
    '10.3.3.0': {'version': '10.3.3'},
    '10.3.4.0': {'version': '10.3.4'},
    '10.3.5': {'version': '10.3.5'},
    '10.3.5.0': {'version': '10.3.5'},
    '10.3.6': {'version': '10.3.6'},
    '10.3.6.0': {'version': '10.3.6'},
    '10.3.6.0.10': {'version': '10.3.6.0.10'},
    '1036': {'version': '10.3.6'},
    '10gr1': {'version': '10.1.1'},
    '10gr2': {'version': '10.1.2'},
    '10gr3': {'version': '10.3.0'},
    '11': {'version': '11'},
    '11.1.1': {'version': '11.1.1'},
    '11g': {'version': '10.3'},
    '11gr1': {'version': '10.3'},
    '12.1.1': {'version': '12.1.1'},
    '12.1.1.0': {'version': '12.1.1'},
    '12.1.1.3.0': {'version': '12.1.1.3'},
    '12.1.2': {'version': '12.1.2'},
    '12.1.2.0': {'version': '12.1.2'},
    '12.1.2.0.0': {'version': '12.1.2'},
    '12.1.3': {'version': '12.1.3'},
    '12.1.3.0': {'version': '12.1.3'},
    '12.1.3.0.0': {'version': '12.1.3'},
    '12.2.1': {'version': '12.2.1'},
    '12.2.1.0': {'version': '12.2.1'},
    '12.2.1.0.0': {'version': '12.2.1'},
    '12.2.1.1.0': {'version': '12.2.1.1'},
    '12.2.1.2.0': {'version': '12.2.1.2'},
    '12.2.1.3': {'version': '12.2.1.3'},
    '12.2.1.3.0': {'version': '12.2.1.3'},
    '12.2.1.4': {'version': '12.2.1.4'},
    '12.2.1.4.0': {'version': '12.2.1.4'},
    '12130': {'version': '12.1.3'},
    '12214': {'version': '12.2.1.4'},
    '122140': {'version': '12.2.1.4'},
    '12214251021': {'version': '12.2.1.4'},
    '12214260120': {'version': '12.2.1.4'},
    '12c': {'version': '12'},
    '12cr1': {'version': '12.1'},
    '12cr2': {'version': '12.2'},
    '14.1.1': {'version': '14.1.1'},
    '14.1.1.0': {'version': '14.1.1'},
    '14.1.1.0.0': {'version': '14.1.1'},
    '14.1.2.0.0': {'version': '14.1.2'},
    '1411': {'version': '14.1.1'},
    '14c': {'version': '14.1'},
    '15.1.1.0.0': {'version': '15.1.1'},
    '6.1': {'version': '6.1'},
    '6.1.2': {'version': '6.1.2'},
    '6.1.3': {'version': '6.1.3'},
    '6.1.6': {'version': '6.1.6'},
    '7.0': {'version': '7.0'},
    '7.0.4.0': {'version': '7.0.4'},
    '8.1': {'version': '8.1'},
    '8.1.0.0': {'version': '8.1.0'},
    '8.1.1.0': {'version': '8.1.1'},
    '8.1.2.0': {'version': '8.1.2'},
    '8.1.3.0': {'version': '8.1.3'},
    '8.1.4.0': {'version': '8.1.4'},
    '8.1.5.0': {'version': '8.1.5'},
    '8.1.6.0': {'version': '8.1.6'},
    '9.0': {'version': '9.0'},
    '9.0.0.0': {'version': '9.0'},
    '9.1': {'version': '9.1'},
    '9.1.0.0': {'version': '9.1.0'},
    '9.2': {'version': '9.2'},
    '9.2.0.0': {'version': '9.2.0'},
    '9.2.1.0': {'version': '9.2.1'},
    '9.2.2.0': {'version': '9.2.2'},
    '9.2.3.0': {'version': '9.2.3'},
    '9.2.4': {'version': '9.2.4'},
    '9.2.4.0': {'version': '9.2.4'},
}

ESCAPED_VERSIONS = {
    **escape_keys(VERSIONS),
    r'.*\d.*': {},
}


def parse_version(version):
    return [int(part) for part in version.split('.')]


VERSIONS_BEFORE_12_1_2 = tuple({
    version['version']
    for version in VERSIONS.values()
    if 'version' in version and parse_version(version['version']) < [12, 1, 2]
})

VERSIONS_AFTER_AND_INCLUDING_12_1_2 = tuple({
    version['version']
    for version in VERSIONS.values()
    if 'version' in version and parse_version(version['version']) >= [12, 1, 2]
})
