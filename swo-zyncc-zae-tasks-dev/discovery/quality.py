# %%
from enum import StrEnum


class Quality(StrEnum):
    """Used to make evidence set types to be of certain quality.

    'A' data is collected from sources which are clearly known.
    Any processing done during its collection is also perfectly known.

    'B' data is also generated automatically, but the automation is a black box.
    It is not fully transparent what happened to the information from the original
    sources and usually the processing applied to it is quite complex.

    'C' data is data from customer declarations.
    This means it is unclear what the original sources were.
    Also, it is likely that human errors were introduced.

    """

    A = 'A'
    B = 'B'
    C = 'C'
