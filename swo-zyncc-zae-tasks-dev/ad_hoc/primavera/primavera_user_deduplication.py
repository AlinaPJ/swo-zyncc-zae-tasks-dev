from itertools import count

import pandas
import regex as re

from taskrunner.consts import settings

group_id_iterator = count(start=1)


def add_group_id_to_grp_email(group):
    """Assign ids based on emails."""
    if group.iloc[0]['NORMALIZED_EMAIL_ADDR']:
        group['GROUP_ID'] = next(group_id_iterator)
    return group


def add_group_id_to_grp_actual_name(group):
    if group.iloc[0]['NORMALIZED_ACTUAL_NAME'] and not group.iloc[0]['NORMALIZED_EMAIL_ADDR']:
        group['GROUP_ID'] = next(group_id_iterator)
    return group


def add_group_id_to_grp_actual_name_and_email(group):
    if group.iloc[0]['NORMALIZED_ACTUAL_NAME']:
        existing_ids = group[(group.NORMALIZED_EMAIL_ADDR != '')][['GROUP_ID']].drop_duplicates().to_numpy().tolist()
        if existing_ids:
            existing_id = existing_ids[0][0]
            group.loc[(group.NORMALIZED_EMAIL_ADDR == ''), 'GROUP_ID'] = existing_id
    return group


def add_group_id_to_grp_user_name(group):
    if (
        group.iloc[0]['USER_NAME']
        and not group.iloc[0]['NORMALIZED_ACTUAL_NAME']
        and not group.iloc[0]['NORMALIZED_EMAIL_ADDR']
    ):
        group['GROUP_ID'] = next(group_id_iterator)
    return group


def add_group_id_to_grp_user_name_and_actual_name_and_email(group):
    if group.iloc[0]['USER_NAME']:
        existing_ids = (
            group[(group.NORMALIZED_EMAIL_ADDR != '') | (group.NORMALIZED_ACTUAL_NAME != '')][['GROUP_ID']]
            .drop_duplicates()
            .to_numpy()
            .tolist()
        )
        if existing_ids:
            existing_id = existing_ids[0][0]
            group.loc[(group.NORMALIZED_EMAIL_ADDR == '') & (group.NORMALIZED_ACTUAL_NAME == ''), 'GROUP_ID'] = (
                existing_id
            )
    return group


def normalize_name(name):
    return ' '.join(sorted(part.lower() for part in re.compile(r'[^a-zA-Z0-9]+').split(name) if len(part) > 2))


def normalize_email(email):
    """Normalize email addresses.

    Only keep the addresses if there is exactly one @ and there are characters before and after it.

    """
    if all(email.partition('@')) and email.count('@') == 1:
        return email.lower()
    else:
        return ''


def main():
    expected_columns = ('USER_ID', 'USER_NAME', 'ACTUAL_NAME', 'EMAIL_ADDR', 'STATUS', 'SOURCE', 'INSTANCE')

    for filename in settings.input_path.rglob('*_user_deduplication.xlsx'):
        raw_df = pandas.read_excel(filename, dtype=str, engine='calamine')
        found_columns = tuple(raw_df.columns)
        if found_columns != expected_columns:
            raise ValueError(f'Filename {filename} does not have the agreed header. Instead, it has: {found_columns}')

        raw_df.fillna('', inplace=True)

        raw_df['NORMALIZED_EMAIL_ADDR'] = raw_df['EMAIL_ADDR'].apply(normalize_email)
        raw_df['NORMALIZED_ACTUAL_NAME'] = raw_df['ACTUAL_NAME'].apply(normalize_name)
        raw_df['GROUP_ID'] = ''

        raw_df = (
            raw_df.groupby(raw_df['NORMALIZED_EMAIL_ADDR'], group_keys=False)[raw_df.columns]
            .apply(add_group_id_to_grp_email)
            .groupby(['NORMALIZED_ACTUAL_NAME', 'NORMALIZED_EMAIL_ADDR'], group_keys=False)[raw_df.columns]
            .apply(add_group_id_to_grp_actual_name)
            .groupby('NORMALIZED_ACTUAL_NAME', group_keys=False)[raw_df.columns]
            .apply(add_group_id_to_grp_actual_name_and_email)
            .groupby(['USER_NAME', 'NORMALIZED_ACTUAL_NAME', 'NORMALIZED_EMAIL_ADDR'], group_keys=False)[raw_df.columns]
            .apply(add_group_id_to_grp_user_name)
            .groupby('USER_NAME', group_keys=False)[raw_df.columns]
            .apply(add_group_id_to_grp_user_name_and_actual_name_and_email)
        )

        processed_data = raw_df[
            [
                'USER_ID',
                'USER_NAME',
                'ACTUAL_NAME',
                'EMAIL_ADDR',
                'STATUS',
                'SOURCE',
                'INSTANCE',
                'GROUP_ID',
                'NORMALIZED_ACTUAL_NAME',
                'NORMALIZED_EMAIL_ADDR',
            ]
        ]

        output_filename = filename.relative_to(settings.input_path).with_stem(f'{filename.stem}_processed')
        processed_data.to_excel(settings.output_path / output_filename, sheet_name='Processed', index=False)


if __name__ == '__main__':
    main()
