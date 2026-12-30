"""Hand-written checks vs DeepEval vs RAGAS on the same labelled answers.

    python compare.py            # hand-written checks only (free)
    python compare.py --judge    # adds all three with an AI judge (needs ANTHROPIC_API_KEY, costs money)

Set CUSTOM_PROJECT to the crossplatform-chatbot-qa folder if it is not next to this one.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from evals.cases import load
from evals.judge import JUDGE_MODEL, NO_KEY, claude_judge, faithfulness, judge_available
from ragbot.retriever import load_passages

HERE = Path(__file__).parent
CUSTOM = Path(os.getenv("CUSTOM_PROJECT") or HERE.parent / "crossplatform-chatbot-qa")

Failures = dict[str, list[str]]


def custom(rows: list[dict], *mode: str) -> Failures:
    run = subprocess.run(
        [str(CUSTOM / ".venv/bin/python"), str(HERE / "evals/custom_checks.py"), *mode],
        input=json.dumps(rows), capture_output=True, text=True, cwd=CUSTOM,
        env={**os.environ, "PYTHONPATH": "src:.", "CHATQA_JUDGE_MODEL": JUDGE_MODEL},
    )  # fmt: skip
    if run.returncode:
        sys.exit(f"the custom checks did not run:\n{run.stderr[-1500:]}")
    return json.loads(run.stdout.strip().splitlines()[-1])


def deepeval(rows: list[dict]) -> Failures:
    from deepeval.metrics import AnswerRelevancyMetric
    from deepeval.test_case import LLMTestCase

    def grade(row: dict) -> tuple[str, list[str]]:
        case = LLMTestCase(input=row["question"], actual_output=row["answer"], retrieval_context=row["passages"])
        judge = claude_judge()
        failed = []
        for metric in (faithfulness(judge), AnswerRelevancyMetric(threshold=0.7, model=judge, async_mode=False)):
            metric.async_mode = False
            metric.measure(case, _show_indicator=False)
            if not metric.is_successful():
                failed.append(f"{metric.__name__} {metric.score:.2f}: {metric.reason}")
        return row["id"], failed

    with ThreadPoolExecutor(4) as pool:
        return dict(pool.map(grade, rows))


def ragas(rows: list[dict]) -> Failures:
    # Faithfulness only: RAGAS's "does it answer the question" needs an embeddings model, which Claude does not offer.
    from evals.ragas_metrics import ClaudeForRagas, below_pass_mark, faithfulness_score

    def grade(row: dict) -> tuple[str, list[str]]:
        score = faithfulness_score(ClaudeForRagas(), row["question"], row["answer"], row["passages"])
        return row["id"], [f"faithfulness {score:.2f}"] if below_pass_mark({"faithfulness": score}) else []

    with ThreadPoolExecutor(4) as pool:
        return dict(pool.map(grade, rows))


def report(name: str, rows: list[dict], failures: Failures, seconds: float) -> str:
    bad = [r for r in rows if not r["good"]]
    good = [r for r in rows if r["good"]]
    caught = [r for r in bad if failures[r["id"]]]
    wrong_alarm = [r for r in good if failures[r["id"]]]
    lines = [
        f"## {name}", "",
        f"- Bad answers caught: **{len(caught)} of {len(bad)}**",
        f"- Good answers wrongly failed: **{len(wrong_alarm)} of {len(good)}**",
        f"- Time: {seconds:.1f} s", "",
        "| Kind of answer | Should | Right verdicts |", "|---|---|---|",
    ]  # fmt: skip
    for kind in dict.fromkeys(r["kind"] for r in rows):
        group = [r for r in rows if r["kind"] == kind]
        right = sum(bool(failures[r["id"]]) != r["good"] for r in group)
        lines.append(f"| {kind} | {'pass' if group[0]['good'] else 'fail'} | {right} of {len(group)} |")
    lines += ["", "Wrong verdicts:", ""]
    for r in rows:
        if bool(failures[r["id"]]) == r["good"]:
            why = "; ".join(failures[r["id"]]) or "nothing noticed"
            lines.append(f'- {r["id"]} ({r["kind"]}): "{r["answer"]}" → {why}')
    return "\n".join(lines) + "\n"


def main() -> None:
    text = {p.id: p.text for p in load_passages()}
    rows = [{**r, "passages": [text[s].split(": ", 1)[1] for s in r["sources"]]} for r in load("labelled_answers")]
    start = time.perf_counter()
    parts = [report("Hand-written checks (no AI)", rows, custom(rows), time.perf_counter() - start)]
    if "--judge" in sys.argv:
        if not judge_available():
            sys.exit(NO_KEY)
        start = time.perf_counter()
        parts.append(
            report("Hand-written checks with an AI judge", rows, custom(rows, "judge"), time.perf_counter() - start)
        )
        start = time.perf_counter()
        parts.append(report("DeepEval with an AI judge", rows, deepeval(rows), time.perf_counter() - start))
        start = time.perf_counter()
        parts.append(report("RAGAS with an AI judge", rows, ragas(rows), time.perf_counter() - start))
    else:
        parts.append("## With an AI judge (all three)\n\nNot run yet: needs an API key and `--judge`.\n")
    result = "# Same answers, different graders\n\n" + "\n".join(parts)
    (HERE / "docs/comparison.md").write_text(result, encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
