# %%
import math

MONTH_DAYS = 365 / 12

RELIABILITIES = {
    0: 20,
    3 * MONTH_DAYS: 50,
    6 * MONTH_DAYS: 40,
    9 * MONTH_DAYS: 35,
    12 * MONTH_DAYS: 30,
    18 * MONTH_DAYS: 25,
    24 * MONTH_DAYS: 20,
    36 * MONTH_DAYS: 15,
    math.inf: 10,
}
