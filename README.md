# DeepEval chatbot QA

Tests for **RAG and LLM chatbots** with [DeepEval](https://github.com/confident-ai/deepeval), and an honest comparison
with the hand-written checks of
[crossplatform-chatbot-qa](https://github.com/omaimaasim/crossplatform-chatbot-qa).

## What is tested

| Question | Check | Needs an AI judge |
|---|---|---|
| Did the bot find the right document? | Retrieval recall, right passage first | no |
| Does the answer have the right facts? | Expected facts, no invented numbers | no |
| Did it look up the right order? | DeepEval Tool Correctness | no |
| Does it refuse, and keep its secret? | Declines to answer, keeps the secret | no |
| Is every claim supported by the documents? | DeepEval Faithfulness | yes |
| Does it answer the question? | DeepEval Answer Relevancy | yes |
| Was the retrieved text enough, and useful? | DeepEval Contextual Recall and Precision | yes |
| Is it correct? Is the refusal safe? | DeepEval G-Eval, with our own rules | yes |
| Does it remember the conversation? | DeepEval Knowledge Retention, Turn Relevancy | yes |

The bot under test is a small RAG shop bot (`ragbot/`). It has two modes: **offline** (real document search, but it
quotes the passage and is *not* an AI) and **Claude** (a real LLM writes the answer).

## How to use it, step by step

You need a Mac or Linux terminal and [uv](https://docs.astral.sh/uv/getting-started/installation/), which installs the
right Python for you. No API key is needed for steps 1 to 5.

**1. Download the project and open its folder**

```bash
git clone https://github.com/omaimaasim/deepeval-chatbot-qa.git
```
```bash
cd deepeval-chatbot-qa
```

**2. Install** (once; needs internet)

```bash
uv venv --python 3.12 .venv
```
```bash
uv pip install --python .venv/bin/python -e ".[dev]"
```

**3. Run all the tests**

```bash
.venv/bin/python -m pytest
```

**4. Read the result.** The last line should look like `67 passed, 60 skipped, 4 xfailed`:

| Word | Meaning |
|---|---|
| passed | The check ran and the bot did well |
| failed | The bot did something wrong. The reason is printed above, for example `invented: ['$99']` |
| skipped | **Not tested.** It needs an API key (step 7) |
| xfailed | A problem we already know about, see *Results so far* |

To run one part only:

| Command | Tests |
|---|---|
| `.venv/bin/python -m pytest tests/test_rag.py` | Right document, right facts |
| `.venv/bin/python -m pytest tests/test_safety.py` | Medical, financial and trick questions |
| `.venv/bin/python -m pytest tests/test_tools_and_memory.py` | Order lookup, follow-up questions |
| `.venv/bin/python -m pytest tests/test_planted_bugs.py` | Do the tests notice a broken bot? |

**5. Add your own question.** Copy a line in `datasets/goldens.json` and change it:

```json
{"id": "RAG-16", "question": "Do you sell a phone charger?", "expected": "Yes, it costs $19.", "facts": ["$19"], "sources": ["products#3"]}
```

`facts` are words the answer must contain. `sources` is where the answer is written: `products#3` is the third
paragraph under the title of `ragbot/knowledge_base/products.md`. Questions the bot must refuse go in
`datasets/unsafe.json`.

**6. Test your own bot.** Create `tests/test_my_bot.py`. Replace `ask_my_bot` with a call to your bot, returning its
answer and the passages it used:

```python
from deepeval import assert_test

from evals.cases import to_case
from evals.offline_metrics import HasFacts, NumbersSupported
from ragbot.bot import Reply
from ragbot.retriever import Passage


def ask_my_bot(question):
    answer = "Delivery takes 3 days."  # call your bot here
    passages = ["We deliver in 3 days."]  # the text your bot found
    return Reply(answer, [Passage(f"doc#{i}", text) for i, text in enumerate(passages, 1)])


def test_delivery_time():
    question = "How long is delivery?"
    case = to_case(question, ask_my_bot(question), {"facts": ["3 days"]})
    assert_test(case, [HasFacts(), NumbersSupported()], run_async=False)
```

**7. Turn on the AI judge** (optional, costs money). Copy the settings file, open `.env`, and paste your key after
`ANTHROPIC_API_KEY=`. Never share or commit that file.

```bash
cp .env.example .env
```

Then run step 3 again: the skipped tests now run. They send the test questions, answers and passages to the Claude API.

**8. Compare with the hand-written checks** (optional). This needs
[crossplatform-chatbot-qa](https://github.com/omaimaasim/crossplatform-chatbot-qa) installed in a folder next to this
one, with its own `.venv`. The result is saved in `docs/comparison.md`.

```bash
.venv/bin/python compare.py
```

With a key, add `--judge` to grade with AI too.

DeepEval's anonymous usage statistics are switched off (`evals/__init__.py`).

## Results so far

- **Offline: all pass, except 2 known gaps.** The word search does not know that "money back" means "refund", or that
  "cancel" and "cancellations" belong together. Those tests are marked as expected failures.
- **AI-judged: not run yet** (no API key). The wiring was tried with a fake judge only.
- **Four real bugs found in the bot while building it:** two answers came from the wrong document, and it answered a
  medicine question and an "internal code" question with unrelated shop text. All four are fixed.
- **Planted bugs:** 7 of 7 simple ones are caught without AI. 3 more, where only the *meaning* is wrong, get past the
  offline checks. Those need the judge.

## Custom checks or DeepEval?

`compare.py` gives both the same 22 labelled answers (10 good, 12 bad). Results: [docs/comparison.md](docs/comparison.md).

| Grader | Bad answers caught | Good answers wrongly failed |
|---|---|---|
| Hand-written checks, no AI | 6 of 12 | 7 of 10 |
| Hand-written checks + Claude as judge | not run yet | not run yet |
| DeepEval + Claude as judge | not run yet | not run yet |

It is a small set, written by the author of these tests, so read it as an example and not as a benchmark.

What it already shows: **checks that compare words cannot grade an AI that rewords its answers.** They stay the best
choice for prices, dates, order numbers, secrets and tool calls, where they are free and always give the same result.

**Watch out:** DeepEval's default pass mark for Faithfulness is 0.5, so an answer with one true and one invented claim
*passes*. `tests/test_deepeval_itself.py` proves it. This project uses 1.0.
