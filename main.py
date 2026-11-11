"""COPUS reader: scanned sheets in, one CSV per scan out.

Run from the project folder:   python main.py

Reads every PDF / PNG / JPG in scans/ (except the blank forms) that hasn't been
read yet. For each scan: groups its pages into observations, reads every
checkbox and the InterI / InterT tally counts, and saves out/results/<scan>.csv.
To read a scan again, delete its CSV in out/results/.
Needs the Ollama app running (for the tally counts).
"""

from pathlib import Path                                          # NEW

from image_prep import prepare_pages, SCANS_DIR, OUT_DIR, IMAGE_EXTS
from observations import group_observations
from export import build_table, save_csv
from vlm import check_vlm

# The blank forms (no data) - skipped when looking for scans
TEMPLATES = {"blank_50.pdf", "blank_80.pdf", "blank_110.pdf"}

# File types we can read
SCAN_EXTS = {".pdf"} | IMAGE_EXTS          # .pdf, .png, .jpg, .jpeg

RESULTS_DIR = OUT_DIR / "results"          # one CSV per scanned file      # CHANGED (was OUTPUT_CSV)


def find_scans():
    """Names of all scan files in scans/, sorted alphabetically.

    Skips folders (like converted_png/), other file types, and the blank forms.
    """
    names = []
    for path in sorted(SCANS_DIR.iterdir()):
        if not path.is_file():
            continue                              # skip folders
        if path.suffix.lower() not in SCAN_EXTS:
            continue                              # skip other file types
        if path.name in TEMPLATES:
            continue                              # skip the blank forms
        names.append(path.name)
    return names


def result_path(file_name):                                                   # NEW
    """Where a scan's CSV goes: scans/obs01.pdf -> out/results/obs01.csv"""
    return RESULTS_DIR / f"{Path(file_name).stem}.csv"


def process_file(file_name):                                                  # NEW
    """Read ONE scanned file and save its own CSV."""
    pages = prepare_pages([file_name])                  # load, straighten, measure grid, find role
    observations = group_observations(pages)            # FIRST, MIDDLE..., LAST -> 50/80/110 min
    print(f"  {len(pages)} page(s) -> {len(observations)} observation(s)")

    table = build_table(observations)                   # checkboxes + tallies, one row per interval
    save_csv(table, result_path(file_name))
    print(f"  Saved {len(table)} rows to {result_path(file_name)}")

    # Rows where the model's tally answer couldn't be used -> a person should check the paper
    review = table[table["needs_review"] != ""]
    for _, row in review.iterrows():
        print(f"  needs review: {row['observation']}  {row['interval']:>7}  {row['needs_review']}")


def main():                                                                   # CHANGED
    files = find_scans()
    if not files:
        print(f"No scans found in {SCANS_DIR}")
        return

    new_files = [f for f in files if not result_path(f).exists()]     # skip scans already done
    print(f"Found {len(files)} scan(s), {len(new_files)} new")
    if not new_files:
        print(f"Nothing to do - delete a CSV in {RESULTS_DIR} to read that scan again")
        return

    check_vlm()                                         # Ollama running + model ready? (before the slow part)

    for file_name in new_files:
        print(f"\n{file_name}")
        try:
            process_file(file_name)
        except ValueError as e:                         # e.g. a page whose grid can't be measured
            print(f"  ERROR - skipped: {e}")            # report it, then go on with the next scan


if __name__ == "__main__":
    main()