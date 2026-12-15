# %%
import math

MONTH_DAYS = 365 / 12

RELIABILITIES = {
    0: 15,
    3 * MONTH_DAYS: 40,
    6 * MONTH_DAYS: 30,
    9 * MONTH_DAYS: 25,
    12 * MONTH_DAYS: 20,
    18 * MONTH_DAYS: 15,
    24 * MONTH_DAYS: 10,
    36 * MONTH_DAYS: 5,
    math.inf: 5,
}

LS_RELIABILITIES = {
    0: 15,
    1 * MONTH_DAYS: 60,
    2 * MONTH_DAYS: 50,
    3 * MONTH_DAYS: 45,
    4 * MONTH_DAYS: 40,
    12 * MONTH_DAYS: 30,
    18 * MONTH_DAYS: 25,
    24 * MONTH_DAYS: 20,
    36 * MONTH_DAYS: 15,
    math.inf: 10,
}
