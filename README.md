# GradeBench

A grading desk for the University of Salford × Ace Grading KTP. It takes one card photograph, squares it, measures the front margins, flags whitening and a pale rub, reads the title, and matches the print to a catalogue. The grader sets the grade. The label is a draft.

FastAPI holds the measurement. The React desk is the screen a grader already sits at: one card, the figures, and the override on the same page.

Live desk: https://waqas-thinkcentre-m91p.tail92ae0.ts.net/gradebench/

This is not an Ace certification, and these are not Ace's cards.

## What is real

- The centring bands are Ace's published front scale: https://acegrading.com/grading-scale
- Grade 10 is "less than a 60/40 split". Grades 9, 8, 7 and 6 are read as worst-allowed splits of 65/35, 70/30, 75/25 and 80/20. Grades 5 and 4 use the same 80/20 bar as a 6, so centring alone never suggests them. Worse than 80/20 and within 85/15 allows a 3. Worse than 85/15 allows a 1.
- The OC qualifier follows the public page: centring two or more grades below the other three subgrades, and the overall grade is then not pulled down to the centring grade.
- Title reading is RapidOCR, an ONNX model, on the title band.
- The catalogue match is ORB feature matching. That is the right question for "which printing is this". A semantic embedding would answer a different one.
- The rear of the card is not in the photograph, so Ace's rear bars are not applied.
- Millimetres assume the squared card is 63 mm wide. This is not Ace's 1/1000 mm stage.

## What is stand-in

The sixteen cards are original drawings with a black border and a saturated inner frame. They are not a published trading-card set. Off-centre print, corner and edge whitening, the pale rub, and the bench photograph are synthetic, with a known answer.

The flag cuts were chosen with this whole set in view, including the cards reported below as hold-out. A real tray of Ace photographs would need its own cut, chosen before the cards used to judge it. Print lines, dents and foil scratches are not in this set.

## Hold-out, 8 photographs

| | GradeBench | 50/50 guess |
|---|---|---|
| Centring, mean absolute error on the four side percentages | 0.63 points | 8.29 points |

Identification 8/8. The title read agrees with the match 8/8. Corner, edge and surface flags: F1 1.00. Those three are perfect because the detector was built for this painted wear, not because it has seen a grader's tray. The train split, 24 photographs, is the same shape: centring error 0.54 points against 7.11 for 50/50.

## Architecture

```mermaid
flowchart LR
  UI[React desk<br/>ui/src] -->|REST| API[FastAPI<br/>api.py]
  API --> P[pipeline.py]
  P --> G[geometry.py<br/>find, square, margins]
  P --> D[defects.py<br/>whitening, rub]
  P --> I[identify.py<br/>ORB match]
  P --> O[ocr_read.py<br/>RapidOCR]
  P --> POL[policy.py<br/>Ace bands, OC]
  API --> S[(store.py<br/>grader decisions)]
  API --> L[label.py<br/>draft label]
  API --> E[explain.py<br/>capped note]
```

Measurement, policy and storage are separate modules, so Ace's own rules or a calibrated stage can replace one layer without touching the others. FastAPI + React was chosen because grading is a desk workflow: one card, the figures, and an override a grader saves, which a notebook-style dashboard does not do well.

## Flow

```
bench photograph
    → find the card, square it, measure the four margins
    → whitening on corners and edges, pale pixels on the print
    → ORB match against the stand-in catalogue
    → RapidOCR on the title band
    → suggested subgrades from the published bands and the fixed cuts
    → grader override, stored
    → draft label
```

An optional note can be written by grok-4.7 when `XAI_API_KEY` is set. It is capped at 40 calls a day. With no key, or after a failed call, the note is filled from the measurements. The key stays in the environment.

## Run

```bash
python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
cd ui && npm ci && npm run build && cd ..
.venv/bin/uvicorn gradebench.api:app --host 127.0.0.1 --port 8511
```

Open http://127.0.0.1:8511/gradebench/

Or with Docker:

```bash
docker compose up --build
```

```bash
.venv/bin/pytest -q
.venv/bin/python scripts/evaluate.py
```

Start with Northline Heron (even print) and Quiet Lantern (off-centre, nothing else painted). Quiet Lantern is the OC example.
