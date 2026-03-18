"""Spell pipeline package entrypoint.

This module re-exports `run_pipeline` so callers can invoke the full
classification and evaluation workflow from a single import.
"""

from .pipeline import run_pipeline
