# %%
import pandas

from python_calamine import CalamineError

from raw_data_loading.exceptions import InvalidSyntaxError


class ExcelFileReader(pandas.ExcelFile):
    """Wrapper to raise specific exception in case of invalid xlsx file.

    Raises:
        InvalidSyntaxError: When file can not be parsed as XLSX.

    """

    def __init__(self, *args, **kwargs):
        kwargs.setdefault('engine', 'calamine')
        try:
            super().__init__(*args, **kwargs)
        except CalamineError as error:
            raise InvalidSyntaxError('Unable to parse xlsx file') from error
