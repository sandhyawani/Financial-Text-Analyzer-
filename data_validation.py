import math

import pandas as pd


REQUIRED_COLUMNS = {
    "Category",
    "Chapter",
    "Sentence No",
    "Matched Pattern",
    "Sentence",
    "Score",
}
TEXT_COLUMNS = ("Category", "Matched Pattern", "Sentence")
NUMERIC_COLUMNS = ("Chapter", "Sentence No", "Score")
INTEGER_COLUMNS = ("Chapter", "Sentence No")


def load_analysis_csv(path):
    try:
        frame = pd.read_csv(path)
    except (OSError, UnicodeError, pd.errors.ParserError) as error:
        raise ValueError(f"Could not read the analysis CSV: {error}") from error
    return validate_analysis_data(frame)


def validate_analysis_data(frame):
    missing_columns = REQUIRED_COLUMNS.difference(frame.columns)
    if missing_columns:
        raise ValueError(
            "The analysis CSV is missing required columns: "
            + ", ".join(sorted(missing_columns))
        )
    if frame.empty:
        raise ValueError("The analysis CSV contains no results.")

    data = frame.copy()
    for column in NUMERIC_COLUMNS:
        converted = pd.to_numeric(data[column], errors="coerce")
        invalid = converted.isna() | ~converted.map(math.isfinite)
        if invalid.any():
            raise ValueError(
                f"The analysis CSV has {int(invalid.sum())} invalid value(s) "
                f"in `{column}`."
            )
        data[column] = converted

    for column in INTEGER_COLUMNS:
        if (data[column] % 1 != 0).any():
            raise ValueError(f"`{column}` values must be whole numbers.")
        data[column] = data[column].astype(int)

    for column in TEXT_COLUMNS:
        values = data[column].astype("string").str.strip()
        invalid = values.isna() | values.eq("")
        if invalid.any():
            raise ValueError(
                f"The analysis CSV contains {int(invalid.sum())} blank "
                f"value(s) in `{column}`."
            )
        data[column] = values

    return data
