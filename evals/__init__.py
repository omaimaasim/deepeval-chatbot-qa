import os

# DeepEval sends anonymous usage statistics unless told not to.
os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "1")
