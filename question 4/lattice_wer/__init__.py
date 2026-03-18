"""Public package surface for the lattice WER workflow.

This file is necessary so external callers can import `run_pipeline` directly
from the package without referencing internal module paths.
"""

from .pipeline import run_pipeline
