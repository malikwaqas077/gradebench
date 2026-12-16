# GradeBench 2.0

A grading desk for the University of Salford × Ace Grading KTP. A grader drops in the front and back photographs of a card. GradeBench squares each side and measures the margins. It flags whitening and surface marks, reads the printed text, and suggests matching catalogue prints. The grader confirms or dismisses every flag, fixes the identity and sets the grade. The label it produces is a draft.

Live desk: https://waqas-thinkcentre-m91p.tail92ae0.ts.net/gradebench/

This is not an Ace certification, and these are not Ace's cards.

![Inspection desk](docs/v2/01-desk.png)

## What the desk does

- **Paired intake and a batch queue.** Front and back go in together. Several cards can wait in the queue, and the sample tray loads six catalogue prints to try it on.
- **Geometry a grader can correct.** Corners are found automatically. If the photo is skewed or the frame is pale, the grader drags the four corner handles or the four margin guides and the card is measured again.
- **Centring.** Left/right and top/bottom splits, in pixels and percentages, mapped to Ace's published front bands. The back gets a reverse-centring reading only.
- **Review regions.** Whitening on corners and edges comes from a small logistic model. Pale rubs come from a rule. Graders can mark their own regions too. Every region must be confirmed or dismissed before the decision can be saved.
- **Identity.** RapidOCR reads the title and number. ORB feature matching ranks three catalogue candidates. A visual match only fills in the identity when the title it reads agrees with it, and otherwise the card shows as unknown. "None of these · use OCR" is always available.
- **Decision and label.** The grader sets centring, corners, edges and surface subgrades and the overall grade, and writes a note. Each save becomes a numbered revision. Reopening a decision and saving it again makes R2 and keeps R1.
- **Exports.** The label as SVG, the full evidence as JSON (images, flags, overrides) and the decision log as CSV.
- **Performance page.** Session figures (inspections, failed reads, latency, overrides) next to the whitening model's own test result, including what it misses.
- **Refusals.** A blank sheet or a plain coloured rectangle gets no grade. Light or narrow borders switch off the whitening model and say so. Soft images are flagged.

| Corners | Regions | Identity |
|---|---|---|
| ![](docs/v2/03-corners.png) | ![](docs/v2/06-regions.png) | ![](docs/v2/07-identity.png) |

| Label | Refused input | Performance |
|---|---|---|
| ![](docs/v2/09-label.png) | ![](docs/v2/13-reject.png) | ![](docs/v2/15-performance.png) |

## What is real

- The centring bands are Ace's published front scale: https://acegrading.com/grading-scale. Grade 10 is "less than a 60/40 split". Grades 9, 8, 7 and 6 are read as worst-allowed splits of 65/35, 70/30, 75/25 and 80/20.
- Title reading is RapidOCR, an ONNX model.
- The catalogue match is ORB feature matching. That suits the question "which printing is this?". A semantic embedding would answer a different question.
- Millimetres assume the squared card is 63 mm wide. This is not Ace's 1/1000 mm stage.

## What is stand-in, and how good it is

The prints are original drawings. They are not a published trading-card set. Wear, off-centre print and the bench photograph are synthetic, so every answer is known.

**Whitening model** (`results/border.json`, `scripts/train_border.py`): logistic regression on five features of 40×40 border patches. It was trained on 800 synthetic patches and tested on 200 held-out patches with a different blur. It caught 70 of 100 scuffs, raised 1 false alarm and passed 99 of 100 clean patches. That is 99% precision and 70% recall. The desk shows these figures because a grader needs to know that it misses roughly one scuff in three.

**Tray evaluation of the 1.x measurement pipeline** (`scripts/evaluate.py`), on 8 hold-out photographs. Mean absolute centring error is 0.63 points, against 8.29 for a 50/50 guess. Identification scores 8/8. Those flags are perfect only because the detector was built for this painted wear. A real tray of Ace photographs would need its own thresholds, chosen before the cards used to judge it.

## Privacy

The server holds no state. It inspects an image and returns the result. Decisions, revisions and photographs stay in the grader's browser (IndexedDB), so nothing one visitor saves can be seen by another.

## Architecture

```mermaid
flowchart LR
  UI[React desk<br/>ui/src] -->|REST| API[FastAPI<br/>studio.py]
  UI --> DB[(IndexedDB<br/>decisions, revisions)]
  API --> IN[inspect_card.py]
  IN --> G[geometry: locate, square, borders]
  IN --> W[wear.py<br/>whitening model]
  IN --> O[ocr_read.py<br/>RapidOCR]
  IN --> I[identify.py<br/>ORB match]
  IN --> POL[policy.py<br/>Ace bands]
  API --> C[collection.py<br/>catalogue, sample tray]
```

## Run

```bash
python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
cd ui && npm ci && npm run build && cd ..
.venv/bin/uvicorn gradebench.studio:app --host 127.0.0.1 --port 8511
```

Open http://127.0.0.1:8511/gradebench/

Or with Docker:

```bash
docker compose up --build
```

Tests:

```bash
.venv/bin/pytest -q                          # unit and API tests
python scripts/browser_check.py              # end-to-end in Chrome (GB_URL to point elsewhere)
python scripts/train_border.py               # retrain the whitening model
```

CI runs the tests, builds the desk, builds the Docker image and health-checks it.
