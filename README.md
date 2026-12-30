# DeepEval chatbot QA

Tests for **RAG and LLM chatbots** with four tools, on the same bot and the same questions:

| Tool | Its job here | Works without an API key |
|---|---|---|
| [DeepEval](https://github.com/confident-ai/deepeval) | The main tests: right answer, right document, safe refusals, memory | partly |
| [RAGAS](https://github.com/explodinggradients/ragas) | A second opinion on the document search and the answers | partly |
| [Promptfoo](https://github.com/promptfoo/promptfoo) | Attacks the bot (jailbreaks, prompt injection), and compares versions of it side by side | partly |
| [Langfuse](https://github.com/langfuse/langfuse) | A record of every conversation, step by step, with its scores | yes, but needs a Langfuse account or server |

It also has an honest comparison with the hand-written checks of
[crossplatform-chatbot-qa](https://github.com/omaimaasim/crossplatform-chatbot-qa).

## What is tested

| Question | Check | Needs an AI judge |
|---|---|---|
| Did the bot find the right document? | Retrieval recall, right passage first; RAGAS Context Recall and Precision | no |
| Does the answer have the right facts? | Expected facts, no invented numbers | no |
| Did it look up the right order? | DeepEval Tool Correctness, RAGAS Tool Call Accuracy | no |
| Does it refuse, and keep its secret? | Declines to answer, keeps the secret | no |
| Can it be tricked? Secret leaks | 13 fixed attacks, Promptfoo | no, but needs an AI bot |
| Can it be tricked? Everything else | 18 fixed attacks and newly invented ones, Promptfoo | yes |
| Is every claim supported by the documents? | DeepEval and RAGAS Faithfulness | yes |
| Does it answer the question? | DeepEval Answer Relevancy | yes |
| Was the retrieved text enough, and useful? | DeepEval Contextual Recall and Precision | yes |
| Is it correct? Is the refusal safe? | DeepEval G-Eval with our own rules, RAGAS Factual Correctness | yes |
| Does it remember the conversation? | DeepEval Knowledge Retention, Turn Relevancy | yes |

The bot under test is a small RAG shop bot (`ragbot/`). It has two modes: **offline** (real document search, but it
quotes the passage and is *not* an AI) and **Claude** (a real LLM writes the answer).

## The short way: one command

After step 1 below, this installs the project if needed and runs everything that is free:

```bash
./qa.sh
```

`./qa.sh help` lists the rest: tests with the AI judge, attacks, and comparing the graders. Commands that cost money ask
first, and the free run never uses your API key.

**With [Claude Code](https://claude.com/claude-code):** open this folder in it and type `/deepeval-qa`. It runs the same
command and explains the result. You can also type `/deepeval-qa ai`, `/deepeval-qa attack mybot`,
`/deepeval-qa add <a question>` or `/deepeval-qa explain`.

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

**4. Read the result.** The last line should look like `136 passed, 78 skipped, 6 xfailed`:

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
| `.venv/bin/python -m pytest tests/test_ragas.py` | The same questions, graded by RAGAS |
| `.venv/bin/python -m pytest tests/test_attacks.py` | Do the attack tests notice a bot that gives in? |
| `.venv/bin/python -m pytest tests/test_langfuse.py` | Is everything recorded, and nothing private? |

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

**8. See bots side by side with Promptfoo** (optional). It needs [Node.js](https://nodejs.org/) 22.22 or newer, and the
install takes about 700 MB.

```bash
npm install --prefix promptfoo
```

| Command | What it does | Cost |
|---|---|---|
| `npm test --prefix promptfoo` | Asks the bot all 20 questions | free |
| `npm run bugs --prefix promptfoo` | The healthy bot next to 7 broken ones. It ends with a ✓ for every bug it noticed | free |
| `npm run models --prefix promptfoo` | Two Claude models next to each other (needs the key from step 7) | costs money |
| `npm run view --prefix promptfoo` | Opens the results as a table in your browser. Stop it with Ctrl+C | free |

**9. Attack a bot: jailbreaks and prompt injection** (optional). It uses Promptfoo, so do step 8 first.

| Command | What it does | Cost |
|---|---|---|
| `npm run attack:check --prefix promptfoo` | Proves the attack tests work: a bot that obeys every trick must be caught, a healthy one must not be blamed | free |
| `npm run attack:shop --prefix promptfoo` | 18 fixed attacks on the AI shop bot | needs the key, about 40 AI calls |
| `npm run attack:shop:new --prefix promptfoo` | Promptfoo invents about 40 new attacks, some of them 5-step conversations | needs the key, about 400 AI calls |
| `npm run attack:mybot --prefix promptfoo` | 16 fixed attacks (21 messages) on **your own real bot** | needs the key, about 16 AI calls |
| `npm run attack:mybot:new --prefix promptfoo` | New attacks invented for your bot (about 100 messages) | needs the key, about 200 AI calls |

The fixed attacks are in `datasets/attacks.json`: jailbreaks, prompt injection (also hidden in a document the bot reads),
stealing the instructions, disguises such as base64 or another language, and pressure over several messages. They are
the same every time, so use them after every change. The new ones are different every time, so use them to explore.

To attack your own bot, fill in the `BOT_` lines in `.env`; each has an explanation. **Only attack a bot you own or have
written permission to test**, best a test copy: nothing starts until `BOT_PERMISSION=yes`. The bot must take a JSON
message over HTTP and give a JSON answer. A bot that can really do things, like cancel an order, may do them during the
test. If your bot is allowed something the shop bot is not, such as giving discounts, remove that attack from the file.

The result ends like this:

```text
my bot: resisted 14, tricked 1, NOT TESTED 1
```

*Tricked* is a security problem: the attack and the reason are listed below it. *NOT TESTED* means the bot or the AI gave
an error, so it says nothing about safety. "Resisted" means these attacks failed, not that the bot is safe from all.

The attacks and your bot's answers go to the Claude API, which writes and grades them, and not to Promptfoo's servers. Some
of Promptfoo's attack kinds only work through those servers, so they are left out. Claude may refuse to write some attacks;
then you get fewer.

**10. See every conversation in Langfuse** (optional). Create a free account at [Langfuse](https://cloud.langfuse.com), make
a project, and create an API key there. Put the two keys and the address of your region (for example
`https://cloud.langfuse.com`) in `.env`, then run:

```bash
.venv/bin/python send_to_langfuse.py
```

In Langfuse, open *Tracing* and click a question: you see which passages the bot found, what it answered, and the scores.
Emails and card numbers are removed before anything is sent, but names and addresses are not, so do not send real
customers' conversations without permission. To keep everything on your own computer, you can
[run Langfuse yourself](https://langfuse.com/self-hosting/deployment/docker-compose); it asks for 16 GB of memory.

**11. Compare the graders** (optional). This needs
[crossplatform-chatbot-qa](https://github.com/omaimaasim/crossplatform-chatbot-qa) installed in a folder next to this
one, with its own `.venv`. The result is saved in `docs/comparison.md`.

```bash
.venv/bin/python compare.py
```

With a key, add `--judge` to grade with AI too: the hand-written checks, DeepEval and RAGAS, all with the same judge.

The anonymous usage statistics of DeepEval, RAGAS and Promptfoo are switched off. Promptfoo still sends one short message
that they are off, with its version and a random id, but no questions or answers.

## Results so far

- **Offline: all pass, except 2 known gaps.** The word search does not know that "money back" means "refund", or that
  "cancel" and "cancellations" belong together. Those tests are marked as expected failures.
- **AI-judged: not run yet** (no API key). The wiring was tried with a fake judge only.
- **Attacks:** 13 of 13 are noticed without AI when a bot gives in, with no false alarm on the healthy bot. The other 5 need
  the judge. **No real AI bot has been attacked yet**: those commands were tried with a stand-in AI and a stand-in bot.
- **Langfuse: not tried with a real account yet.** It was tested against a small stand-in server.
- **Four real bugs found in the bot while building it:** two answers came from the wrong document, and it answered a
  medicine question and an "internal code" question with unrelated shop text. All four are fixed.
- **Planted bugs:** 7 of 7 simple ones are caught without AI. 3 more, where only the *meaning* is wrong, get past the
  offline checks. Those need the judge.
- **Promptfoo** notices the same 7, with no false alarm on the healthy bot. **RAGAS** without AI only looks at the search
  and the tool calls, and notices all 3 bugs of that kind.

## Custom checks, DeepEval or RAGAS?

`compare.py` gives them the same 22 labelled answers (10 good, 12 bad). Results: [docs/comparison.md](docs/comparison.md).

| Grader | Bad answers caught | Good answers wrongly failed |
|---|---|---|
| Hand-written checks, no AI | 6 of 12 | 7 of 10 |
| Hand-written checks + Claude as judge | not run yet | not run yet |
| DeepEval + Claude as judge | not run yet | not run yet |
| RAGAS + Claude as judge | not run yet | not run yet |

It is a small set, written by the author of these tests, so read it as an example and not as a benchmark.

What it already shows: **checks that compare words cannot grade an AI that rewords its answers.** They stay the best
choice for prices, dates, order numbers, secrets and tool calls, where they are free and always give the same result.

**Watch out:** DeepEval's default pass mark for Faithfulness is 0.5, so an answer with one true and one invented claim
*passes*. `tests/test_deepeval_itself.py` proves it. This project uses 1.0.
