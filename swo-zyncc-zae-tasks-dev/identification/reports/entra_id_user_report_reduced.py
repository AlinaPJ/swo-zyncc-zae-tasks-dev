# %%
import zipfile

from taskrunner.consts import settings

INPUT = ['file~5_entra_id_user_report.xlsx']
OUTPUT = ['file~5_entra_id_user_report_reduced.zip']


def run(*args):
    code_dir = settings.tasks_path / 'identification/reports/entra_id_user_report_utils'
    files_to_zip = [
        (settings.output_path, '5_entra_id_user_report.xlsx'),
        (code_dir, '__init__.py'),
        (code_dir, 'make_columns_static.py'),
        (code_dir, 'mappings.py'),
        (code_dir, 'requirements.txt'),
        (code_dir, 'INSTRUCTIONS.md'),
    ]
    with zipfile.ZipFile(settings.output_path / '5_entra_id_user_report_reduced.zip', 'w') as zf:
        for directory, filename in files_to_zip:
            zf.write(directory / filename, arcname=filename)
    return {'file~5_entra_id_user_report_reduced.zip': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
