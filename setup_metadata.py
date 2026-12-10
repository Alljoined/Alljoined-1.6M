import argparse
import pandas as pd

parser = argparse.ArgumentParser(
    prog="preprocessing.py",
    description=(
        "Preprocess EEG data for a specific subject: epoching, filtering, "
        "MVNN, and saving."
    ),
)
parser.add_argument(
    "--project_dir",
    help="Root of the project directory tree",
)

ARGS = parser.parse_args()

project_dir = 