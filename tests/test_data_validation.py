import unittest
import tempfile
from pathlib import Path

import pandas as pd

from data_validation import load_analysis_csv, validate_analysis_data


def valid_frame():
    return pd.DataFrame({
        "Category": ["Money Concept"],
        "Chapter": ["2"],
        "Sentence No": [4],
        "Matched Pattern": ["keyword"],
        "Sentence": ["A budget helps track money."],
        "Score": ["2"],
    })


class AnalysisDataValidationTests(unittest.TestCase):
    def test_converts_valid_csv_values_and_preserves_input(self):
        source = valid_frame()
        result = validate_analysis_data(source)

        self.assertEqual(result["Chapter"].tolist(), [2])
        self.assertEqual(result["Score"].tolist(), [2])
        self.assertEqual(source["Chapter"].tolist(), ["2"])
        self.assertEqual(result["Category"].tolist(), ["Money Concept"])

    def test_rejects_missing_columns(self):
        with self.assertRaisesRegex(ValueError, "missing required columns"):
            validate_analysis_data(pd.DataFrame({"Category": ["Money Concept"]}))

    def test_rejects_empty_data(self):
        with self.assertRaisesRegex(ValueError, "contains no results"):
            validate_analysis_data(pd.DataFrame(columns=valid_frame().columns))

    def test_rejects_non_numeric_and_infinite_values(self):
        frame = valid_frame()
        frame.loc[0, "Score"] = "unknown"
        with self.assertRaisesRegex(ValueError, "invalid value.*Score"):
            validate_analysis_data(frame)

        frame = valid_frame().astype({"Chapter": "object"})
        frame.loc[0, "Chapter"] = float("inf")
        with self.assertRaisesRegex(ValueError, "invalid value.*Chapter"):
            validate_analysis_data(frame)

    def test_rejects_fractional_chapters(self):
        frame = valid_frame().astype({"Chapter": "object"})
        frame.loc[0, "Chapter"] = 2.5
        with self.assertRaisesRegex(ValueError, "whole numbers"):
            validate_analysis_data(frame)

    def test_rejects_fractional_sentence_numbers(self):
        frame = valid_frame().astype({"Sentence No": "object"})
        frame.loc[0, "Sentence No"] = 4.5
        with self.assertRaisesRegex(ValueError, "Sentence No.*whole numbers"):
            validate_analysis_data(frame)

    def test_rejects_blank_required_text(self):
        frame = valid_frame()
        frame.loc[0, "Sentence"] = "   "
        with self.assertRaisesRegex(ValueError, "blank value.*Sentence"):
            validate_analysis_data(frame)

    def test_csv_loader_reports_missing_or_malformed_files(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "analysis.csv"
            with self.assertRaisesRegex(ValueError, "Could not read"):
                load_analysis_csv(path)

            path.write_text('Category,Sentence\n"unterminated', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Could not read"):
                load_analysis_csv(path)

    def test_csv_loader_validates_file_contents(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "analysis.csv"
            valid_frame().to_csv(path, index=False)
            result = load_analysis_csv(path)

        self.assertEqual(result["Chapter"].tolist(), [2])


if __name__ == "__main__":
    unittest.main()
