import os

# DeepEval and RAGAS send anonymous usage statistics unless told not to.
os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "1")
os.environ.setdefault("RAGAS_DO_NOT_TRACK", "true")
