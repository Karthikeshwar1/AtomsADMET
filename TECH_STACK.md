
# Tech Stack & Architecture

## The Core Constraint

Almost all cheminformatics packages (RDKit, ADMET-AI, PubChemPy) are Python-only. There is no Go equivalent for any of them — the entire field runs on Python. This means:

- **Backend must be Python.** No way around it.
- **Frontend can be anything.** You have full control here.
- **Go is not viable** — you'd be rewriting Python libraries from scratch, which defeats the purpose entirely.

---

## Recommended Architecture: Python Backend + Web Frontend
```
Browser (your UI — HTML/CSS/JS, full control)
        ↕  JSON over HTTP
Python FastAPI server (scoring, tweaks, image generation)
        ↕
RDKit + ADMET-AI (runs locally, no external calls)
```

This gives you:
- Full UI control — write whatever HTML/CSS/JS you want, no framework forcing its component style on you
- Python only where Python is actually needed (the science layer)
- Clean separation: the frontend knows nothing about cheminformatics, the backend knows nothing about UI

---

## Python Packages You Actually Need

These are all justified — you cannot replicate them without months of work:

| Package | What it does | Why you can't skip it |
|---|---|---|
| `admet-ai` | Predicts 41 real ADMET endpoints | Trained ML models on assay data — not replicable |
| `rdkit` | Parses SMILES, applies transformations, renders 2D images | Industry-standard cheminformatics engine, 20 years of work |
| `fastapi` | Thin HTTP server wrapping the above | Minimal, fast, gives you clean JSON endpoints |
| `pubchempy` | Name → SMILES lookup via PubChem API | Trivial wrapper, saves you writing HTTP calls |

That's it. No Streamlit, no Dash, no Jupyter. FastAPI is ~10 lines to set up an endpoint.

**Do NOT add:** pandas, numpy (unless ADMET-AI pulls them in as dependencies), celery, any database for V1.

---

## API Design (4 endpoints, that's all V1 needs)
```
POST /score
  body: { smiles: "CCO" }
  returns: { properties: [...], failing: [...] }

POST /tweaks
  body: { smiles: "CCO" }
  returns: { tweaks: [{ name, smiles_after, delta_scores, explanation }] }

GET  /image?smiles=CCO
  returns: PNG image of the molecule (rendered by RDKit)

GET  /image/diff?before=CCO&after=CCOF&atom=3
  returns: PNG with changed atom highlighted
```

---

## Frontend

Plain HTML + CSS + vanilla JS for V1. No React, no build step, no bundler.

- One HTML file, one CSS file, one JS file
- JS calls your FastAPI endpoints with `fetch()`
- Render the molecule image with a plain `<img src="/image?smiles=...">` tag
- Radar chart: use **D3.js** (single script tag, no install) — this is the one JS library worth pulling in because drawing SVG radar charts by hand is genuinely painful and D3 gives you full visual control unlike Chart.js

For V3+, if the UI grows complex, migrate to React — but V1 and V2 don't need it.

---

## Performance Notes

- ADMET-AI loads its ML models once at server startup (~2–3 seconds). Each inference after that is <1 second on CPU. Load models at boot, keep them in memory.
- RDKit operations (SMARTS matching, image rendering) are microseconds. Not a concern.
- The transformation library applies ~15 SMARTS patterns and re-runs ADMET-AI on each variant. That's 15 inference calls = ~5–10 seconds total. Run this async so the UI isn't blocked — return the `/score` result immediately, stream tweaks as they compute.
- No database needed for V1–V3. Everything is stateless: in → compute → out.

---

## What to Build First (Exact Order)

1. `POST /score` endpoint → verify ADMET-AI returns sensible numbers on aspirin
2. Hardcode the 15-transformation library → verify RDKit applies them correctly on a test molecule
3. `POST /tweaks` endpoint → verify ranking logic works
4. `GET /image` endpoint → verify RDKit renders a clean PNG
5. Minimal HTML page that calls all three and displays raw JSON → confirm the pipeline is end-to-end
6. Now build the UI on top of a working backend

Do not touch CSS or layout until step 6. The backend is the hard part.

---