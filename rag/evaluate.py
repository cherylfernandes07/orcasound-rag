"""Check whether search finds the expected pages for the questions in eval/questions.json.

Run with: uv run python -m rag.evaluate
"""

import json
from concurrent.futures import ThreadPoolExecutor

from rag.config import ROOT_DIR
from rag.retrieval import search


def evaluate(k=5):
    """Run every question. "rank" is the position of the first expected page, or None."""
    questions = json.loads((ROOT_DIR / "eval" / "questions.json").read_text(encoding="utf-8"))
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


if __name__ == "__main__":
    print_report(evaluate())
