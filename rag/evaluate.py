"""Check whether search finds the expected pages for the questions in eval/questions.json.

Run with: uv run python -m rag.evaluate
Add --answers to also have Claude answer every question (this costs money).
"""

import json
import sys
from concurrent.futures import ThreadPoolExecutor

from anthropic import APIError

from rag.config import DATA_DIR, ROOT_DIR, SITE_URL
from rag.llm import AnswerError, answer
from rag.retrieval import search


def load_questions():
    return json.loads((ROOT_DIR / "eval" / "questions.json").read_text(encoding="utf-8"))


def evaluate(k=5):
    """Run every question. "rank" is the position of the first expected page, or None."""
    questions = load_questions()
    with ThreadPoolExecutor(max_workers=5) as pool:
        all_results = list(pool.map(lambda item: search(item["question"], k), questions))
    report = []
    for item, results in zip(questions, all_results, strict=True):
        ranks = [i for i, r in enumerate(results, 1) if r["path"] in item["expected"]]
        report.append({**item, "rank": ranks[0] if ranks else None, "results": results})
    return report


def print_report(report):
    answerable = [item for item in report if item["expected"]]
    unanswerable = [item for item in report if not item["expected"]]

    print("Rank  Score  Pages  Question")
    for item in answerable:
        pages = len({r["path"] for r in item["results"]})
        rank = item["rank"] or "MISS"
        print(f"{rank:>4}  {item['results'][0]['score']:.3f}  {pages:>5}  {item['question']}")
    found = sum(item["rank"] is not None for item in answerable)
    first = sum(item["rank"] == 1 for item in answerable)
    print(f"\nExpected page found: {found}/{len(answerable)}, ranked first: {first}/{len(answerable)}")

    print("\nNo answer in the content (lower scores are better):")
    for item in unanswerable:
        top = item["results"][0]
        print(f"      {top['score']:.3f}         {item['question']} -> {top['title']}")


def evaluate_answers(k=5):
    """Have Claude answer every question. Read the answers too: this can't check their facts."""

    def run(item):
        # One failure shouldn't lose the answers already paid for.
        try:
            return {**item, **answer(item["question"], k)}
        except (AnswerError, APIError) as error:
            return {**item, "error": f"{type(error).__name__}: {error}"}

    with ThreadPoolExecutor(max_workers=5) as pool:
        report = list(pool.map(run, load_questions()))
    (DATA_DIR / "answers.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return report


def print_answers(report):
    correct = 0
    for item in report:
        if "error" in item:
            print(f"\nERROR {item['question']}\n{item['error']}")
            continue
        expected = {SITE_URL + path for path in item["expected"]}
        cited = {source["url"] for source in item["sources"]}
        ok = item["found_answer"] == bool(expected)
        correct += ok
        print(f"\n{'OK   ' if ok else 'CHECK'} {item['question']}")
        if expected and not expected & cited:
            print("      (does not cite an expected page)")
        print(item["answer"])
        for source in item["sources"]:
            print(f"  [{source['number']}] {source['title']}: {source['url']}")
    print(f"\nAnswered, or declined, as expected: {correct}/{len(report)}")
    costs = [item["usage"]["cost"] for item in report if "usage" in item]
    if costs:
        average = sum(costs) / len(costs)
        print(f"Claude cost: ${sum(costs):.3f} total, ${average:.4f} average, ${max(costs):.4f} highest")


if __name__ == "__main__":
    if "--answers" in sys.argv[1:]:
        print_answers(evaluate_answers())
    else:
        print_report(evaluate())
