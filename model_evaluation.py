import importlib.util
import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
ANALYZER_PATH = PROJECT_ROOT / "text_analyzer.py"
FIXTURE_PATH = PROJECT_ROOT / "tests" / "fixtures" / "labeled_sentences.json"
CATEGORY_NAMES = {
    "Money Concept",
    "Assets vs Liabilities",
    "Investment Advice",
    "Wealth Creation",
    "Financial Lesson Explanation",
}


def load_analyzer():
    try:
        import text_analyzer
        return text_analyzer
    except ImportError:
        spec = importlib.util.spec_from_file_location("text_analyzer", ANALYZER_PATH)
        if spec is None or spec.loader is None:
            raise ImportError(f"Could not load analyzer from {ANALYZER_PATH}")
        analyzer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(analyzer)
        return analyzer


def load_labeled_examples(path=FIXTURE_PATH):
    with open(path, encoding="utf-8") as file:
        examples = json.load(file)
    if not isinstance(examples, list) or not examples:
        raise ValueError("The evaluation file must contain a non-empty list.")

    for index, example in enumerate(examples):
        if not isinstance(example, dict):
            raise ValueError(f"Example {index + 1} must be an object.")
        if not isinstance(example.get("sentence"), str) or not example["sentence"].strip():
            raise ValueError(f"Example {index + 1} must have a non-empty sentence.")
        labels = example.get("labels")
        if not isinstance(labels, list) or not all(
            isinstance(label, str) and label in CATEGORY_NAMES for label in labels
        ):
            raise ValueError(f"Example {index + 1} has invalid category labels.")
        if len(labels) != len(set(labels)):
            raise ValueError(f"Example {index + 1} contains duplicate labels.")
    return examples


def evaluate_examples(examples, analyzer=None):
    if not examples:
        raise ValueError("At least one labeled example is required.")
    if analyzer is None:
        analyzer = load_analyzer()

    counts = {
        category: {"tp": 0, "fp": 0, "fn": 0, "support": 0}
        for category in sorted(CATEGORY_NAMES)
    }
    exact_matches = 0
    total_tp = total_fp = total_fn = 0

    for index, example in enumerate(examples):
        sentence = example["sentence"]
        expected = set(example["labels"])
        predicted = {
            row[0] for row in analyzer.process_sentence((index, sentence, 0))
        }
        exact_matches += expected == predicted

        for category, values in counts.items():
            is_expected = category in expected
            is_predicted = category in predicted
            values["tp"] += is_expected and is_predicted
            values["fp"] += is_predicted and not is_expected
            values["fn"] += is_expected and not is_predicted
            values["support"] += is_expected

    for values in counts.values():
        total_tp += values["tp"]
        total_fp += values["fp"]
        total_fn += values["fn"]
        denominator = values["tp"] + values["fp"]
        values["precision"] = values["tp"] / denominator if denominator else 0.0
        denominator = values["tp"] + values["fn"]
        values["recall"] = values["tp"] / denominator if denominator else 0.0
        denominator = values["precision"] + values["recall"]
        values["f1"] = (
            2 * values["precision"] * values["recall"] / denominator
            if denominator else 0.0
        )

    micro_precision = (
        total_tp / (total_tp + total_fp) if total_tp + total_fp else 0.0
    )
    micro_recall = (
        total_tp / (total_tp + total_fn) if total_tp + total_fn else 0.0
    )
    denominator = micro_precision + micro_recall
    return {
        "examples": len(examples),
        "exact_match_accuracy": exact_matches / len(examples),
        "categories": counts,
        "micro": {
            "precision": micro_precision,
            "recall": micro_recall,
            "f1": 2 * micro_precision * micro_recall / denominator if denominator else 0.0,
            "tp": total_tp,
            "fp": total_fp,
            "fn": total_fn,
        },
    }


def main():
    examples = load_labeled_examples()
    report = evaluate_examples(examples)
    print(f"Synthetic labeled examples: {report['examples']}")
    print("Metrics are for this small curated set, not a representative book-text benchmark.")
    print("\nCategory                         Precision  Recall     F1  Support")
    for category, values in report["categories"].items():
        print(
            f"{category:32} {values['precision']:9.2f} "
            f"{values['recall']:7.2f} {values['f1']:6.2f} "
            f"{values['support']:8d}"
        )
    micro = report["micro"]
    print(
        f"\nMicro average: precision={micro['precision']:.2f}, "
        f"recall={micro['recall']:.2f}, F1={micro['f1']:.2f}"
    )
    print(f"Exact label-set accuracy: {report['exact_match_accuracy']:.2f}")


if __name__ == "__main__":
    main()
