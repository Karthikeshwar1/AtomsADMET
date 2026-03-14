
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
| `rdkit` | Parses SMILES, applies SMIRKS transforms, generates 3D (ETKDG/ETKDGv2 + MMFF), outputs SDF | Industry-standard cheminformatics engine |
| `fastapi` | Thin HTTP server wrapping the above | Minimal, fast, gives you clean JSON endpoints |
| `pubchempy` | Name → SMILES lookup via PubChem API | Trivial wrapper, saves you writing HTTP calls |

**3D structure (V2):** `structure3d.py` uses RDKit: `AddHs` → `AllChem.EmbedMolecule(mol, ETKDGv2())` (fallback `ETKDG()` then `useRandomCoords`) → `MMFFOptimizeMolecule` → `Chem.MolToMolBlock(mol)` (SDF). Served as plain text; frontend 3Dmol.js parses SDF.

**Do NOT add:** pandas, numpy (unless ADMET-AI pulls them in), celery, any database for V1.

---

## API Design
```
POST /score
  body: { smiles: "CCO" }  (or drug name)
  returns: { smiles, display_label, properties: [...], failing: [...], verdict }
  display_label: name if resolved via PubChem, else canonical SMILES.

POST /tweaks
  body: { smiles: "CCO" }
  returns: { smiles, display_label, tweaks: [{ transform_name, smiles_before, smiles_after, highlight_atom_indices, improved_properties, radar_data, explanation }] }

GET /structure3d?smiles=CCO
  returns: SDF (MOL block) with 3D coordinates. Input resolved via same name/SMILES logic as above.
  Used by the frontend 3D viewer (3Dmol.js).
```

---

## Frontend (V2)

Plain HTML + CSS + vanilla JS. No build step.

- HTML, CSS, one app.js. Fetch `/score`, `/tweaks`, `/structure3d`.
- **3D viewer:** 3Dmol.js (CDN). One viewer; dropdown to pick input molecule or a tweak’s before/after. Structure loaded via `GET /structure3d?smiles=...` (SDF). Changed atoms on “After” highlighted (orange) using `highlight_atom_indices` from the tweaks response.
- **Radar chart:** Chart.js (CDN), type `radar`, one chart per tweak (before vs after on 8 properties).
- Input shows **display label** (name when resolved via PubChem); canonical **SMILES** shown below the search box.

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