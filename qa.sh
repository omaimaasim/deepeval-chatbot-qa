#!/bin/bash
# One command for the whole framework.   ./qa.sh help
cd "$(dirname "$0")" || exit 1
PY=.venv/bin/python
LOGS=reports/qa
mkdir -p "$LOGS"
FAILED=0

usage() {
  cat <<'TEXT'
./qa.sh                       everything that is free (installs the project the first time)
./qa.sh ai                    all tests with the AI judge        costs money
./qa.sh attack shop [new]     attack the AI shop bot             costs money
./qa.sh attack mybot [new]    attack your own real bot (.env)    costs money
./qa.sh compare               compare the graders with AI        costs money
./qa.sh view                  open Promptfoo's results in the browser
./qa.sh install-promptfoo     install Promptfoo, about 700 MB
Add --yes to a command that costs money to skip the question.
TEXT
}

install() {
  [ -x "$PY" ] && return
  command -v uv >/dev/null || { echo "Please install uv first: https://docs.astral.sh/uv/getting-started/installation/"; exit 1; }
  echo "First time here: installing (needs internet)..."
  # on failure remove the half-made folder, so that the next run installs again
  { uv venv -q --python 3.12 .venv && uv pip install -q --python "$PY" -e ".[dev]"; } || { rm -rf .venv; echo "The install failed."; exit 1; }
}

# check "name" logfile command...
check() {
  local name=$1 log="$LOGS/$2.log"
  shift 2
  if "$@" >"$log" 2>&1; then
    echo "✓ $name: $(grep -E '[0-9]+ passed|✓ Every' "$log" | tail -1 | sed 's/^[ =✓]*//; s/ in [0-9.]*s.*//')"
  else
    FAILED=1
    echo "✗ $name: FAILED. The end of $log:"
    tail -15 "$log" | sed 's/^/    /'
  fi
}

need_key() {
  if [ -z "$ANTHROPIC_API_KEY" ] && ! grep -qE '^ANTHROPIC_API_KEY=.+' .env 2>/dev/null; then
    echo "NOT RUN: this needs ANTHROPIC_API_KEY in .env (README, step 7)."
    exit 1
  fi
}

agree() { # agree "what it costs" "$@"
  local what=$1 answer
  shift
  case " $* " in *" --yes "*) return ;; esac
  read -r -p "$what It costs money. Go on? (y/n) " answer
  [ "$answer" = y ] || { echo "Stopped. Nothing was sent."; exit 1; }
}

promptfoo_ready() { [ -d promptfoo/node_modules/promptfoo ] && command -v npm >/dev/null; }

need_promptfoo() { promptfoo_ready || { echo "NOT RUN: Promptfoo is not installed. Run: ./qa.sh install-promptfoo"; exit 1; }; }

case "${1:-free}" in
free)
  install
  export ANTHROPIC_API_KEY= # empty on purpose: the free run must never use the key in .env
  echo "Running every free check, less than a minute..."
  # at the same time as Promptfoo, whose own checks share one database and must take turns
  (check "Main tests (DeepEval, RAGAS, Langfuse)" tests "$PY" -m pytest -q; exit $FAILED) &
  if promptfoo_ready; then
    check "Promptfoo, 20 questions" questions npm test --prefix promptfoo
    check "Promptfoo, notices 7 broken bots" bugs npm run bugs --prefix promptfoo
    check "Attack check" attacks npm run attack:check --prefix promptfoo
  else
    echo "– Promptfoo and attacks: NOT TESTED, not installed (./qa.sh install-promptfoo)"
  fi
  wait $! || FAILED=1
  echo
  [ $FAILED = 0 ] && echo "RESULT: all free checks are fine." || echo "RESULT: something failed, see above."
  echo "\"skipped\" means NOT TESTED: those need an AI key (./qa.sh ai). \"xfailed\" are 2 gaps we already know."
  ;;
ai)
  install; need_key
  agree "All tests with the AI judge: about 400 AI calls." "$@"
  check "All tests with the AI judge" ai "$PY" -m pytest -q
  ;;
attack)
  case "$2" in shop | mybot) ;; *) usage; exit 1 ;; esac
  case "$3" in new) kind=:new ;; "" | --yes) kind= ;; *) usage; exit 1 ;; esac
  install; need_key; need_promptfoo
  agree "Attacks on: $2. Up to about 40 AI calls, or about 400 with 'new'." "$@"
  npm run "attack:$2$kind" --prefix promptfoo || FAILED=1
  ;;
compare)
  install; need_key
  agree "Comparing the graders: about 240 AI calls." "$@"
  "$PY" compare.py --judge || FAILED=1
  ;;
view) need_promptfoo; npm run view --prefix promptfoo ;;
install-promptfoo) npm install --prefix promptfoo || FAILED=1 ;;
help | -h | --help) usage ;;
*) usage; exit 1 ;;
esac
exit $FAILED
