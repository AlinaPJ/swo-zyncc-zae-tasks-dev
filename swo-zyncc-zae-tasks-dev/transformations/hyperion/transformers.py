# %%
def process_user_directory(value, raw_data_model):
    user_id, _, user_directory = value.partition('@')

    if user_directory == 'Native Directory':
        user_type = 'default'
    else:
        user_type = 'user'

    return {
        'user_id': user_id,
        'user_directory': user_directory,
        'user_type': user_type,
    }
