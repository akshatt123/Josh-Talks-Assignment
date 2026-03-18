"""Central configuration and constants for Question 4.

This file is necessary to keep paths, model column names, token mappings, and
scoring thresholds in one place so behavior stays consistent and tunable.
"""

from pathlib import Path

INPUT_XLSX = Path(r"C:\Users\Lenovo\Downloads\Question 4.xlsx")
OUTPUT_DIR = Path(r"F:\Project\Josh talks Assignment 2\question 4\outputs")
MODEL_COLUMNS = ["Model H", "Model i", "Model k", "Model l", "Model m", "Model n"]
ALL_COLUMNS = ["Human"] + MODEL_COLUMNS

LATIN_TO_CANONICAL = {
    "sir": "sir",
    "feedback": "feedback",
    "pure": "pure",
    "heart": "heart",
    "face": "face",
    "desktop": "desktop",
    "laptop": "laptop",
    "easy": "easy",
}

TOKEN_TO_CANONICAL = {
    "सर": "sir",
    "फीडबैक": "feedback",
    "फिडबऐक": "feedback",
    "प्योर": "pure",
    "पूरे": "pure",
    "हार्ट": "heart",
    "हाट": "heart",
    "फेस": "face",
    "डेस्कटॉप": "desktop",
    "लैपटॉप": "laptop",
    "इजी": "easy",
    "ईसी": "easy",
    "इसी": "easy",
}

FILLER_KEYS = {"हमम", "हममम", "हमम्", "हम्म", "ह्म्म"}
PUNCT_TRANSLATION = str.maketrans({
    "।": " ",
    "?": " ",
    "!": " ",
    ",": " ",
    ";": " ",
    ":": " ",
    "“": " ",
    "”": " ",
    '"': " ",
    "'": " ",
    "—": " ",
    "–": " ",
    "-": " ",
    "_": " ",
    "(": " ",
    ")": " ",
    "[": " ",
    "]": " ",
    "{": " ",
    "}": " ",
    "/": " ",
    "\\": " ",
})

PIVOT_EQUIV_SIM = 0.98
MERGE_SPLIT_SIM = 0.84
SUB_LOW_COST_SIM = 0.90
SUB_MED_COST_SIM = 0.80
SUB_SOFT_SIM = 0.65

HIGH_CONF_SUPPORT = 4
MEDIUM_CONF_SUPPORT = 3
HIGH_CONF_MARGIN = 2
MEDIUM_CONF_MARGIN = 1
