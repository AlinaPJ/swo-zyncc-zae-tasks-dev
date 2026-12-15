from functools import partial

from transformations.utils import count_delimiters

OPERATING_SYSTEMS = dict(sorted(
    {
        **{
            publisher: {
                'increase': partial(count_delimiters, '.'),
                'decrease': partial(count_delimiters, '/'),
            }
            for publisher in ['centos', 'oracle', 'suse']
        },
        **{
            publisher: {
                'increase': partial(count_delimiters, '.'),
            }
            for publisher in [
                'acorn computers',
                'alpine',
                'amazon',
                'apple',
                'canonical',
                'cisco',
                'fermilab and cern',
                'fortinet',
                'ibm',
                'mcafee',
                'novell, inc.',
                'ontap',
                'opensuse',
                'red hat',
                'the debian project',
                'the freebsd project',
                'vmware',
            ]
        },
        'microsoft': {
            'increase': partial(count_delimiters, ' '),
        },
    }.items(),
))
