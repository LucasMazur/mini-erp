"""Safety defaults for the automated test suite."""

import os

# Tests must never open the real business database by default.
os.environ["MINI_ERP_ENV"] = "test"
