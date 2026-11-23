import unittest

from model_evaluation import evaluate_examples, load_labeled_examples


class ModelEvaluationTests(unittest.TestCase):
    def test_labeled_fixture_produces_a_report_for_every_category(self):
        examples = load_labeled_examples()
        report = evaluate_examples(examples)

        self.assertEqual(report["examples"], 20)
        self.assertEqual(
            set(report["categories"]),
            {
                "Money Concept",
                "Assets vs Liabilities",
                "Investment Advice",
                "Wealth Creation",
                "Financial Lesson Explanation",
            },
        )
        self.assertGreaterEqual(report["micro"]["precision"], 0)
        self.assertLessEqual(report["micro"]["precision"], 1)
        self.assertGreaterEqual(report["micro"]["recall"], 0)
        self.assertLessEqual(report["micro"]["recall"], 1)

    def test_metrics_reflect_false_positives_and_missed_labels(self):
        report = evaluate_examples(
            [
                {"sentence": "A neutral sentence.", "labels": ["Money Concept"]},
                {"sentence": "Another neutral sentence.", "labels": []},
            ],
            analyzer=type(
                "FakeAnalyzer",
                (),
                {"process_sentence": staticmethod(lambda args: [])},
            ),
        )

        self.assertEqual(report["categories"]["Money Concept"]["fn"], 1)
        self.assertEqual(report["micro"]["fn"], 1)
        self.assertEqual(report["exact_match_accuracy"], 0.5)


if __name__ == "__main__":
    unittest.main()
