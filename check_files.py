"""Shows the columns and the first rows of every ASOS file in the data folder.

The files are Python pickles. A pickle can run code when it is opened, so this
reader accepts only the parts that a table needs and refuses everything else.
"""
import pickle
import warnings
from pathlib import Path

import pandas as pd

ALLOWED_MODULES = ("pandas.", "numpy.")
ALLOWED_NAMES = {
    ("numpy", "ndarray"), ("numpy", "dtype"),
    ("pandas", "DataFrame"), ("pandas", "Series"), ("pandas", "Index"), ("pandas", "MultiIndex"),
    ("pandas", "RangeIndex"), ("pandas", "Categorical"), ("pandas", "CategoricalDtype"), ("pandas", "StringDtype"),
    ("builtins", "slice"), ("builtins", "set"), ("builtins", "frozenset"), ("builtins", "object"),
    ("copyreg", "_reconstructor"), ("collections", "OrderedDict"), ("_codecs", "encode"),
}
# The files were saved with pandas 1. These index types were merged into pd.Index in pandas 2.
OLD_INDEX_TYPES = {"Int64Index", "UInt64Index", "Float64Index"}
BLOCKED_NAMES = {"eval", "query", "read_pickle", "load", "loads", "exec_command", "runstring"}


class TableReader(pickle.Unpickler):
    def find_class(self, module, name):
        if module == "pandas.core.indexes.numeric" and name in OLD_INDEX_TYPES:
            return pd.Index
        safe_name = "." not in name and name not in BLOCKED_NAMES
        if safe_name and ((module, name) in ALLOWED_NAMES or module.startswith(ALLOWED_MODULES)):
            return super().find_class(module, name)
        raise pickle.UnpicklingError(f"Not allowed in a data file: {module}.{name}")


def read_table(path):
    with open(path, "rb") as file, warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)  # old numpy names inside the files
        return TableReader(file).load()


if __name__ == "__main__":
    pd.set_option("display.width", 160)
    files = sorted((Path(__file__).parent / "data").glob("*.p"))
    if not files:
        print("No .p files in the data folder yet.")
    for path in files:
        print(f"\n===== {path.name}")
        try:
            table = read_table(path)
        except Exception as error:
            print("Could not read it:", error)
            continue
        print("Type:", type(table).__name__)
        if isinstance(table, pd.DataFrame):
            print(f"Rows: {len(table):,}   Columns: {table.shape[1]}   Index: {table.index.name}")
            print(", ".join(f"{column} ({kind})" for column, kind in table.dtypes.items()))
            print("First two rows:")
            print(table.iloc[:2].T.to_string())
        else:
            print(str(table)[:500])
