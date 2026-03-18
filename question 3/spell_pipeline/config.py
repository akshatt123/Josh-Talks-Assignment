"""Central constants for the modular Hindi spell pipeline.

This file defines default input/output paths, Unicode boundaries, and
classification/evaluation thresholds so behavior can be tuned in one place.
"""

from pathlib import Path

DEFAULT_WORDS_XLSX = Path(r"C:\Users\Lenovo\Downloads\Unique Words Data.xlsx")
DEFAULT_MANIFEST_CSV = Path(r"C:\Users\Lenovo\Downloads\clean_manifest.csv")
DEFAULT_OUTPUT_DIR = Path("outputs")

DEVANAGARI_START = "\u0900"
DEVANAGARI_END = "\u097F"
EDGE_PUNCT_CHARS = " \t\n\r.,!?;:\"'`“”‘’()[]{}_\\/|~@#$%^&*+=<>…।-–—"
PRIMARY_MATRAS = set("ािीुूृॄॅेैॉो")
HALANT = "्"
NUKTA = "़"

CORPUS_FREQ_HIGH = 5
CORPUS_FREQ_MED = 2
HIGH_CONF_INCORRECT = 0.94
HIGH_CONF_CORRECT = 0.93
REVIEW_SAMPLE_PER_BUCKET = 30
HIGH_CONF_THRESHOLD = 0.9
TOP_RETRANSCRIPTION_CANDIDATES = 500
TRANSLITERATION_CHARS = "ऑऍॲ"
NAME_LIKE_SUFFIXES = ("शन", "मेंट", "टी", "र", "टर", "री", "ल", "वल", "फोन")
STRONG_ARTIFACT_REASONS = {
    "non_lexical_token",
    "script_or_numeric_noise:digit",
    "script_or_numeric_noise:latin",
    "script_or_numeric_noise:other_script",
    "script_or_numeric_noise:mixed_digit_devanagari",
    "script_or_numeric_noise:mixed_devanagari_latin",
    "repetition_or_tokenization_noise",
    "duplicated_word_sequence",
    "multi_word_tokenization_artifact",
    "non_devanagari_residue",
    "invalid_devanagari_shape",
    "runaway_repetition",
}
