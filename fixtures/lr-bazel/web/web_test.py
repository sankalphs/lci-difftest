import os
assert "API_URL" not in os.environ
assert "GITHUB_ACTIONS" not in os.environ      # bazel test clears the environment
