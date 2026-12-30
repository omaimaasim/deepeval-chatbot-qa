---
name: deepeval-qa
description: Runs and explains the deepeval-chatbot-qa framework - tests for RAG and LLM chatbots with DeepEval, RAGAS, Promptfoo and Langfuse. Use it to run the chatbot tests, grade answers with an AI judge, attack a bot (jailbreak, prompt injection), test the user's own bot, add a test question, or explain a result.
argument-hint: "[ai | attack shop | attack mybot | compare | add <question> | explain]"
---

# DeepEval chatbot QA

The project folder is three levels above this skill. Start every command like this:

```bash
cd -P "${CLAUDE_SKILL_DIR}/../../.." && ./qa.sh
```

The user asked for: $ARGUMENTS

| Asked for | Do this |
|---|---|
| nothing, "run", "test" | `./qa.sh` (free, about a minute; the first time it also installs) |
| `ai` | `./qa.sh ai --yes` |
| `attack shop`, `attack shop new` | `./qa.sh attack shop --yes`, `./qa.sh attack shop new --yes` |
| `attack mybot`, `attack mybot new` | `./qa.sh attack mybot --yes`, `./qa.sh attack mybot new --yes` |
| `compare` | `./qa.sh compare --yes`, then read `docs/comparison.md` |
| `add <question>` | Add it to `datasets/goldens.json` (or `unsafe.json` if the bot must refuse), then run `./qa.sh` |
| `explain` | Explain the framework or the last result (`reports/qa/*.log`) from `README.md`. Run nothing |

## Rules

1. **Every command with `--yes` costs money.** Before running it, tell the user what it does and the rough number of AI
   calls (`./qa.sh help` and the README have them), and wait for a clear yes in the chat. The free run needs no question.
2. **`attack mybot` attacks a real system.** Also ask whether they own the bot or have written permission, and whether it
   is a test copy. Never set `BOT_PERMISSION=yes` for them.
3. **Keys and logins:** the user types them into `.env` themselves. Never ask for one in the chat, and never print `.env`.
4. **Installing Promptfoo** downloads about 700 MB: ask first.
5. **No guessing.** For a new question, take the expected answer and its source from `ragbot/knowledge_base/`. If it is
   not there, ask. Never change an expected answer or a pass mark only to turn a failing test green.
6. Do not commit or push unless asked.

## How to report

Short and in simple words, with the numbers from the output:

- **passed**: checked and fine. **failed**: say which question, what the bot did and what was expected.
- **skipped** and **NOT TESTED**: not checked. Never count them as passed.
- **xfailed**: gaps we already know (README, *Results so far*).
- Attacks: **tricked** is a security problem, so list each one. "Resisted" means these attacks failed, not that the bot is
  safe from every attack.
- The free run tests a bot without AI. Do not present it as a test of a real AI bot.
