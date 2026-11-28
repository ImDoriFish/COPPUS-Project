# COPPUS — Classroom Observation Form Digitization

**A Python research tool that converts scanned COPUS observation forms into structured CSV data using computer vision and local AI.**

Built with Python, OpenCV, NumPy, pandas, PyMuPDF, Ollama, Qwen3-VL, and pytest.

> **Development status:** Testing and real-data validation are ongoing. This README describes the current local implementation; some changes may not yet be published in the repository.

## Overview

COPPUS digitizes paper forms used with the **Classroom Observation Protocol for Undergraduate STEM (COPUS)**. These forms record student activities, instructor activities, engagement, and interaction tallies in two-minute intervals.

The tool combines two extraction methods: traditional computer vision reads checkbox marks, while a locally hosted vision-language model counts handwritten tally marks.

The current implementation targets the 2026-10 forms for **50-, 80-, and 110-minute observations**.

## Research Motivation

Paper observation forms capture classroom behavior in a consistent format, but their contents must be transferred into structured data before analysis.

I am developing COPPUS to automate that transcription workflow while preserving a connection between extracted values and their source pages. Visual review outputs let researchers compare extraction results with the original forms.

**All public images and demonstrations use blank templates. Classroom observation data is excluded to protect research confidentiality.**

## Video Demonstration

[▶ Watch the narrated COPPUS demonstration](https://youtu.be/gt7GhsZ5wsg)

Demonstrates table detection and dynamic checkbox-cell identification using blank COPUS forms to protect research confidentiality.

## Key Features

- **Automatic orientation correction** for rotated scans.
- **Table detection and straightening** before extraction.
- **Dynamic grid measurement** instead of fixed cell coordinates.
- **Multi-page observation grouping** for supported observation lengths.
- **Paper-relative ink detection** designed to retain faint pencil marks.
- **Local AI tally recognition** with blank-cell detection to avoid unnecessary model calls.
- **Review flags** for unusable tally responses.
- **CSV export** with observation identifiers, source pages, intervals, and model information.
- **Visual review images** showing detected marks and ambiguous cells.

## System Architecture

```mermaid
flowchart TD
    A["PDF or image input"] --> B["Load and prepare pages: image_prep.py"]
    B --> C["Measure grid and classify page: grid.py"]
    C --> D["Group ordered pages: observations.py"]
    D --> E["Read checkboxes: extract.py"]
    D --> F["Prepare tally crops: extract.py"]
    F --> G["Count tallies: vlm.py / Ollama"]
    E --> H["Combine interval records: export.py"]
    G --> H
    H --> I["CSV output"]
    H --> J["Visual review: review.py"]
```

`main.py` coordinates the workflow and saves one CSV per input file. `layout.py` defines the code names, column meanings, and interval labels for each supported form.

### Table Detection

PDF pages are rendered at 300 DPI. The preprocessing pipeline converts each page to grayscale, corrects its orientation, and uses thresholding and contour detection to locate the table.

The detected boundary is used to crop and straighten the table.

![Detected table boundary on a blank COPUS form](docs/images/copus-border.png)

### Dynamic Grid and Checkbox Recognition

The grid detector isolates long horizontal and vertical lines using morphological operations. It then merges neighboring detections and identifies interval rows from their relative heights. The detected grid must contain 35 column lines, and the interval-row count must match the page role.

Checkbox crops are placed inside the measured cell boundaries to reduce interference from printed grid lines. Each checkbox is classified using the fraction of pixels detected as ink.

![Checkbox extraction regions measured from the blank form](docs/images/copus-grid.png)

## Hybrid Computer Vision and AI Extraction

Checkboxes and tally marks use separate extraction methods. Computer vision classifies checkbox marks from their ink coverage, while a local vision-language model processes nonblank tally cells.

```mermaid
flowchart TD
    A["Straightened table"] --> B["Measure grid boundaries"]
    B --> C{"Cell category"}

    C -->|Checkbox| D["Paper-relative ink mask"]
    D --> E["Calculate ink fraction inside cell"]
    E --> F{"Above threshold?"}
    F -->|Yes| G["1 — Checked"]
    F -->|No| H["0 — Unchecked"]

    C -->|Tally marks| I["Crop, enlarge, and clean"]
    I --> J{"Blank cell?"}
    J -->|Yes| K["Return 0"]
    J -->|No| L["Ollama / Qwen3-VL"]
    L --> M{"Valid integer from 0 to 10?"}
    M -->|Yes| N["Return tally count"]
    M -->|No| O["Missing value and review flag"]

    G --> P["Structured observation record"]
    H --> P
    K --> P
    N --> P
    O --> P
```

The checkbox ink mask is created once per table, then measured within individual cells. For InterI and InterT tally cells, the tool enlarges each crop, applies paper-relative ink detection, joins small gaps in strokes, and removes small specks before inference.

Blank crops return zero without a model call. Remaining crops are sent to `qwen3-vl:4b-instruct` through Ollama. Unusable responses remain missing values in the CSV, with the affected tally columns recorded in `needs_review`.

Response validation checks format and range; it does not guarantee that an accepted count is correct.

## Engineering Decisions

| Challenge | Approach |
|---|---|
| Different form proportions | Measure grid positions independently on each page. |
| Slightly slanted grid lines | Dilate isolated lines before calculating their positions. |
| Faint pencil marks | Detect ink relative to the estimated paper brightness. |
| Printed borders interfering with extraction | Shrink cell crops inward. |
| Fragmented tally strokes | Apply morphological closing before model inference. |
| Invalid model responses | Validate replies and identify affected tally columns for review. |
| Repeated processing | Skip inputs whose result CSV already exists. |

## Testing and Validation

The latest verified local run completed **123 passing tests**.

The suite includes:

- **Unit tests:** image transformations, grid rules, cell coordinates, page grouping, and response parsing.
- **Integration tests:** preprocessing and extraction on the nine blank-template pages, observation assembly, and CSV export.
- **Mocked AI tests:** request formatting, blank-cell bypass, valid responses, rejected responses, and model availability handling.

A separate tally evaluation workflow uses manually labeled crops to compare predictions with expected counts and record processing time. `make_quiz.py` prepares the crops and answer-key template; `score_quiz.py` evaluates predictions against the completed key.

**Automated test results do not establish recognition accuracy on real classroom observations.** Real-data validation remains ongoing, and confidential evaluation crops and outputs are not included in the public demonstration.

## Installation and Usage

### 1. Install prerequisites

Install:

- Python and Git.
- [Ollama](https://ollama.com/download), which runs the vision-language model locally.

Start the Ollama application before running the extraction pipeline. Installing the Python dependencies alone does not install the Ollama application.

The following commands use Windows PowerShell.

### 2. Clone the repository and install dependencies

```powershell
git clone https://github.com/ImDoriFish/COPPUS-Project.git
cd COPPUS-Project

python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 3. Download the vision model

With Ollama running:

```powershell
ollama pull qwen3-vl:4b-instruct
```

Verify that the model appears in:

```powershell
ollama list
```

### 4. Explore the blank-form demonstration

Generate preprocessing images and checkbox-cell overlays:

```powershell
.\.venv\Scripts\python.exe image_prep.py
.\.venv\Scripts\python.exe review.py blank_50.pdf
```

Preprocessing images are saved under `out/`, and cell overlays are saved under `out/review/blank_50/`.

These two commands do not require model inference.

### 5. Process observation scans

With Ollama running and the model downloaded, place supported scans in `scans/`, then run:

```powershell
.\.venv\Scripts\python.exe main.py
```

Each observation must be complete, with its pages together and in order within one input file. Blank templates are automatically excluded from this batch-processing command.

Outputs:

- `out/results/<input-name>.csv`
- `out/review/<input-name>/`

Inputs with an existing result CSV are skipped. Delete the corresponding CSV to process an input again.

### 6. Run automated tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Model-interface tests use mocked responses and do not require a running Ollama service.

## Current Limitations and Future Work

- Handwritten comments, header fields, and summary text are not extracted.
- Pages are not automatically reordered.
- The main runner processes files independently; it does not assemble observations split across separate files.
- A plausible but incorrect tally count may pass response validation.
- Orange checkbox highlights are visual review cues; they are not included in the CSV's `needs_review` field.
- Blank-form checks verify layout handling, not handwritten-mark accuracy.
- Existing outputs must be removed manually to reprocess a changed scan.

Next steps include validating complete observations against manual transcription, evaluating tally recognition across more handwriting examples, and refining preprocessing and review behavior.
