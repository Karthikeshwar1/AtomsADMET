## Version 1 — "It Works"
*Goal: input a molecule, see real scores, see 3 tweak suggestions. Nothing fancy. Main pipeline functional.*

### Input
- Text box: paste a SMILES string
- "Analyze" button
- Hardcode 3 example molecules as clickable presets (aspirin, ibuprofen, one known failure) so it works out of the box without knowing SMILES

### Scoring Panel
- Run ADMET-AI on the input molecule
- Show a simple table: property name | value | pass/fail
- Only show 8–10 most important endpoints (not all 41) — things like:
  - Is it likely absorbed orally? (Caco-2 permeability)
  - Does it block a liver enzyme? (CYP3A4 inhibition)
  - Does it affect heart rhythm? (hERG)
  - Does it reach the brain? (BBB)
  - Does it dissolve? (Aqueous solubility)
  - Is it likely toxic to cells? (hepatotoxicity)
- Color each row red/green. No radar chart yet.

### Tweak Panel
- Run the transformation library on the molecule
- Show top 3 tweaks, each as:
  - Name of the change ("Add fluorine at metabolic soft spot")
  - Which failing property it fixes and by how much
  - Plain text explanation (hardcoded — not AI-generated)
  - Two SMILES strings: before and after (no structure image yet)

### What's NOT in V1
- No 2D structure images
- No radar charts
- No name → SMILES lookup
- No batch mode
- No export

---

## Version 2 — "It Looks Good" *(implemented)*
*Goal: make the output visual and readable. A real person can now understand it at a glance.*

### 3D Structure Viewer
- Single 3D viewer (one structure at a time). Dropdown: input molecule + per-tweak "Before" / "After".
- Backend: RDKit AddHs → ETKDG (or ETKDGv2) 3D embedding → MMFF optimization → SDF (MOL block). Served via `GET /structure3d?smiles=...`.
- Frontend: 3Dmol.js; optional highlight of changed atom(s) on "After" (orange).

### Better Score Display
- Color-coded card grid (traffic light). Grouped by Absorption / Distribution / Metabolism / Toxicity with short descriptions.

### Radar Chart
- One Chart.js radar per tweak: before (red) vs after (green) across 8 key properties (HIA, Caco2, Solubility, BBB, CYP3A4, CYP2D6, hERG, AMES). Values normalized so “better” is outward.

### Name Lookup & Display
- Input: SMILES or drug name; PubChem name lookup when not valid SMILES. Search box shows name (or label); resolved canonical SMILES shown below the input.

---

## Version 3 — "It's Actually Useful"
*Goal: add the features that make a medicinal chemist actually trust and use it.*

### Experimental Evidence Per Tweak
- For each suggested tweak, show a note like:
  > "In 312 real drug pairs in the ChEMBL database, adding fluorine here improved liver stability by 2.8× on average"
- This is real experimental data from ChEMBL's free API — not a model prediction
- Makes the suggestion credible, not just algorithmic

### Manual What-If Mode
- Let the user pick their own transformation from a dropdown
- Re-score instantly and show updated radar chart
- Useful for chemists who already have an idea and want to test it

### Full 41-Endpoint View
- Expandable panel showing all 41 ADMET-AI endpoints
- Hidden by default, accessible for power users

---

## Version 4 — "It Scales"
*Goal: make it useful for teams and research groups, not just individuals.*

### Batch Mode
- Upload a CSV of SMILES strings
- Get back a table of scores + top tweak for each molecule
- Downloadable as CSV

### Export
- One-page PDF summary per molecule: structure image + scores + top 3 tweaks + explanations

### NTD Focus Mode
- Preloaded profiles for neglected tropical diseases (TB, malaria, leishmaniasis)
- Different property thresholds relevant to those diseases
- Preloaded example compounds from those pipelines

### Web Deployment
- Host on a free server (e.g., Fly.io free tier, or a simple VPS)
- Shareable link, no local install required

---