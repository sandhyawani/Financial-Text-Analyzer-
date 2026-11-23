import importlib.util
import tempfile
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
try:
    import text_analyzer as analyzer
except ImportError:
    ANALYZER_PATH = PROJECT_ROOT / "text_analyzer.py"
    SPEC = importlib.util.spec_from_file_location("text_analyzer", ANALYZER_PATH)
    analyzer = importlib.util.module_from_spec(SPEC)
    SPEC.loader.exec_module(analyzer)


class TextAnalyzerTests(unittest.TestCase):
    def test_chapter_detection_tracks_headings(self):
        chapters = analyzer.detect_chapters(
            ["Introduction", "A paragraph", "Chapter One", "Another paragraph",
             "Chapter 2: Lesson Two", "Final Thoughts"]
        )

        self.assertEqual(chapters, [0, 0, 1, 1, 2, 10])

    def test_detects_toc_chapter_headings_with_page_numbers(self):
        chapters = analyzer.detect_chapters(
            ["Chapter Three", "Chapter 4....79", "Final Thoughts......173"]
        )

        self.assertEqual(chapters, [3, 4, 10])

    def test_joins_wrapped_lines_and_keeps_short_sentences(self):
        sentences, chapters = analyzer.split_sentences(
            ["Introduction", "Money creates", "choices for your family."]
        )

        self.assertEqual(sentences, ["Money creates choices for your family."])
        self.assertEqual(chapters, [0])

    def test_sentence_splitting_preserves_abbreviations_and_decimals(self):
        sentences, _ = analyzer.split_sentences(
            ["Dr. Lee invested $2.5 million. She earned steady income."]
        )

        self.assertEqual(
            sentences,
            ["Dr. Lee invested $2.5 million.", "She earned steady income."],
        )

    def test_unicode_text_is_preserved_and_normalized(self):
        sentence = analyzer.clean_line("A child’s assets grow — slowly.")

        self.assertEqual(sentence, "A child's assets grow - slowly.")
        self.assertEqual(analyzer.normalize("  ASSETS\tGROW "), "assets grow")

    def test_repairs_common_mojibake_in_utf8_source(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "source.txt"
            path.write_text("Donâ€™t spend more than you earn.", encoding="utf-8")

            lines = analyzer.read_text(path)

        self.assertEqual(lines, ["Don’t spend more than you earn."])

    def test_short_nonfinancial_text_is_not_classified(self):
        sentences, chapters = analyzer.split_sentences(["The sky is blue."])

        self.assertEqual(sentences, ["The sky is blue."])
        self.assertEqual(chapters, [0])
        self.assertEqual(analyzer.process_sentence((0, sentences[0], 0)), [])

    def test_cashflow_is_not_treated_as_noise(self):
        self.assertFalse(analyzer.is_noise("Cashflow pays the monthly bills."))
        self.assertTrue(analyzer.is_noise("Copyright information."))

    def test_generic_build_does_not_match_wealth_creation(self):
        rows = analyzer.process_sentence(
            (0, "We should build stronger relationships and support one another.", 1)
        )

        self.assertNotIn("Wealth Creation", [row[0] for row in rows])

    def test_financial_advice_matches_relevant_categories(self):
        rows = analyzer.process_sentence(
            (0, "You should invest money in assets that generate income for you.", 1)
        )
        categories = {row[0] for row in rows}

        self.assertTrue({
            "Money Concept",
            "Assets vs Liabilities",
            "Investment Advice",
            "Financial Lesson Explanation",
        }.issubset(categories))

    def test_nonfinancial_advice_is_not_a_financial_lesson(self):
        rows = analyzer.process_sentence(
            (0, "You should always be kind to the people around you.", 1)
        )

        self.assertNotIn(
            "Financial Lesson Explanation", [row[0] for row in rows]
        )

    def test_comparison_requires_both_groups_and_financial_context(self):
        rows = analyzer.process_sentence(
            (0, "The rich invest while the poor save their money for emergencies.", 1)
        )

        self.assertIn(
            "Rich vs Poor Comparison",
            [row[3] for row in rows if row[0] == "Financial Lesson Explanation"],
        )

    def test_analyze_rejects_mismatched_input_lengths(self):
        with self.assertRaisesRegex(ValueError, "same length"):
            analyzer.analyze(["A sentence"], [])

    def test_analyze_preserves_dashboard_columns_and_deduplicates(self):
        sentence = "You should invest money in assets that generate income for you."
        result = analyzer.analyze([sentence, sentence], [1, 1])

        self.assertEqual(
            result.columns.tolist(),
            ["Category", "Chapter", "Sentence No", "Matched Pattern", "Sentence", "Score"],
        )
        self.assertEqual(len(result), len(result.drop_duplicates(
            subset=["Category", "Chapter", "Sentence"]
        )))
        self.assertTrue((result["Chapter"] == 1).all())

    def test_sentiment_classification(self):
        label_pos, score_pos = analyzer.compute_sentiment(
            "Investing wisely in good assets creates wealth and financial freedom."
        )
        self.assertEqual(label_pos, "Positive")
        self.assertGreater(score_pos, 0)

        label_neg, score_neg = analyzer.compute_sentiment(
            "They suffer heavy financial loss, poverty, and debt failure."
        )
        self.assertEqual(label_neg, "Negative")
        self.assertLess(score_neg, 0)

        label_caution, _ = analyzer.compute_sentiment(
            "Beware of risky speculation, costly traps, and avoid unnecessary debt."
        )
        self.assertIn(label_caution, ["Caution", "Negative"])


if __name__ == "__main__":
    unittest.main()
