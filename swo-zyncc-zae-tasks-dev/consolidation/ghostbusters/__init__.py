# %%
from consolidation.ghostbusters import (
    fnms,
    generic,
    lansweeper,
    oracle_db,
    sap,
    sccm,
    snow,
    unix,
    vmw_pcli,
    windows,
    xml_files,
)

CONSOLIDATIONS = [
    *fnms.CONSOLIDATIONS,
    *generic.CONSOLIDATIONS,
    *oracle_db.CONSOLIDATIONS,
    *sap.CONSOLIDATIONS,
    *sccm.CONSOLIDATIONS,
    *snow.CONSOLIDATIONS,
    *unix.CONSOLIDATIONS,
    *vmw_pcli.CONSOLIDATIONS,
    *windows.CONSOLIDATIONS,
    *xml_files.CONSOLIDATIONS,
    *lansweeper.CONSOLIDATIONS,
]
