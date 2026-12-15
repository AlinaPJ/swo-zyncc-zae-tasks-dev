# %%
from enum import Enum, unique


@unique
class Middleware(Enum):
    """Fusion Middleware versions.

    This affects the formats of:
    - registry

    """

    V8 = '8.x'
    # And everything in between...
    V12_1_1 = '12.1.1'
    V12_1_3 = '12.1.3'
    V12_2 = '12.2.x'
    V14 = '14.x'


Middleware_BEA = [Middleware.V8, Middleware.V12_1_1]
Middleware_REGISTRY = [Middleware.V12_1_3, Middleware.V12_2, Middleware.V14]


@unique
class WebLogic(Enum):
    """WebLogic versions.

    This affects the formats of:
    - config
    - domain_registry

    """

    V7 = '7.x'
    V8 = '8.x'
    V9 = '9.x'
    V10 = '10.x'
    V11 = '11.x'
    V12 = '12.x'
    V14 = '14.x'


WebLogic_V7_9 = [WebLogic.V7, WebLogic.V8, WebLogic.V9]
WebLogic_V10_14 = [WebLogic.V10, WebLogic.V11, WebLogic.V12, WebLogic.V14]
