# %%
from functools import partial

from zae_data_models import snow

from raw_data_loading.snow import processors

SECTIONS = [
    {
        'name': 'Microsoft 365 subscription plan cost',
        'sheet_name': 'Report0',
        'header_rows': [0],
        'header': [
            'subscription_plan',
        ],
        'mapping': {
            'Subscription plan': 'subscription_plan',
            'Account': 'account',
            'Available subscription licenses': 'available_subscription_licenses',
            'Assigned subscription licenses': 'assigned_subscription_licenses',
            'Over-assigned subscription licenses': 'over_assigned_subscription_licenses',
            'Monthly cost per user (EUR)': 'monthly_cost_per_user',
            'Available subscription licenses cost per month (EUR)': 'available_subscription_licenses_cost_per_month',
            'Assigned subscription licenses cost per month (EUR)': 'assigned_subscription_licenses_cost_per_month',
            'Total cost per month (EUR)': 'total_cost_per_month',
            'Accumulated total cost (EUR)': 'accumulated_total_cost',
        },
        'processor': partial(
            processors.process_xlsx_data,
            model_class=snow.Microsoft365SubscriptionPlanCost,
        ),
    },
]
