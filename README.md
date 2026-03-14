The simplest tool that takes any molecule and instantly delivers not just ADMET scores, but 3 ranked minimal 1-atom structural tweaks that fix violations + plain-English mechanistic explanations tied to real medchem choke points.

Directly addresses the #1 daily need in hit-to-lead: turning a bad scorer into concrete, testable synthesis ideas while teaching "why."

---

## Run

```bash
pip install -r requirements.txt
cd backend && python main.py
```

Open http://localhost:8000. Enter a SMILES string or drug name (e.g. Aspirin); the search box shows the name, with the resolved SMILES below. Use the **Nitrobenzene** preset to see suggested fixes and radar charts (molecules with no failing properties show no tweaks).

---

# 1. Problem Statement

90% of drug candidates fail in development, with ADMET issues causing ~40–50% of early attrition. Existing tools either:

- Give black-box scores only (SwissADME, ADMETlab 3.0, pkCSM) 
- Give physicochemical descriptors but no actual ADMET endpoints (basic RDKit scripts)
- Are complex, not explainable (REINVENT, Chemprop)

**The critical distinction:** most "ADMET" tools actually compute physicochemical properties (MW, logP, TPSA, HBD/HBA via RDKit) — not real ADMET endpoints. A molecule can pass all Lipinski rules and still be a CYP3A4 inhibitor or hERG blocker. No popular free/offline tool predicts real endpoints *and* suggests scaffold-preserving fixes with mechanistic explanations.

---

# 2. Solution

Input SMILES or compound name → output:

- Full ADMET score report across 41 real endpoints (not just Lipinski descriptors)
- Traffic light dashboard: all endpoints color-coded against clinical thresholds
- 3 ranked 1-atom tweaks (from a curated medicinal chemistry transformation library) with before/after scores on failing endpoints specifically
- Per-tweak: highlighted structural diff + before/after radar chart + plain-English explanation
- Hardcoded explanation cards for each transformation type — mechanistically accurate, always correct

---

## Connection to Bigger World of Drug Discovery

Early optimization is manual, expensive, and knowledge-intensive. This tool accelerates hypothesis generation for medchem teams, small labs, academics, and open-science groups (OSDD, TB/malaria pipelines). It reduces synthesis waste, shortens hit-to-lead timelines, and builds intuition for the next generation of chemists. In 2026 it complements (never replaces) heavy AI/generative platforms by delivering fast, transparent, scaffold-preserving ideas that industry and academia still need daily.

---

# 3. Tech Stack

IMPORTANT: Any feature or tech package or any element we will use/implement, only if its necessary or serves important purpose. 

**Full Tech Stack in TECH_STACK.md.** Summary:

- **Backend:** FastAPI, ADMET-AI (41 endpoints), RDKit (SMIRKS transforms, 3D via ETKDG + MMFF → SDF), PubChem name lookup. Responses include `display_label` (name or SMILES) for the UI.
- **3D:** RDKit generates 3D coordinates (SDF); `GET /structure3d?smiles=...` returns MOL block; frontend 3Dmol.js with optional atom highlight for tweak “After”.
- **Frontend:** Vanilla JS, Chart.js (radar per tweak), 3Dmol.js (one viewer, dropdown: input / tweak before–after). Input shows name; SMILES shown below.

**Tweak Engine — how it works:**
Uses a hardcoded library of ~12 medicinal chemistry SMIRKS transformations (RDKit `ReactionFromSmarts` / `RunReactants`). Each product gets `highlight_atom_indices` (new atoms) for 3D highlight. Tweaks are ranked by improvement on *failing endpoints only* (not overall average). Transformations include:


| Transformation   | Purpose                                         |
| ---------------- | ----------------------------------------------- |
| Aromatic H → F   | Block metabolic soft spot (CYP oxidation)       |
| OH → F           | Block glucuronidation, reduce TPSA              |
| CH₃ → CF₃        | Improve metabolic stability, lipophilicity      |
| NH → N-CH₃       | Reduce H-bond donor count, improve permeability |
| COOH → tetrazole | Bioisostere: same pKa, better permeability      |
| Ester → amide    | Improve metabolic stability                     |
| Remove OH        | Reduce TPSA, improve permeability               |


This avoids enumerating all possible atom substitutions (generates chemically nonsensical output) and ensures every suggestion is something a real chemist would consider.

---

# 4. Key Features

**Full Features in ROADMAP.md**

**Version 1 (Week 1):**

1. SMILES or name input → PubChem lookup for name → SMILES
2. ADMET-AI scoring: 41 real endpoints (CYP inhibition, hERG, BBB, solubility, metabolic stability, mutagenicity, Pgp, etc.)
3. Traffic light dashboard — all endpoints color-coded red/yellow/green vs. clinical thresholds
4. "Failing endpoints" summary — worst 3–5 properties, named and explained
5. Tweak engine → top 3 ranked by improvement on failing endpoints
6. Per-tweak display:
  - 2D structure comparison with changed atom highlighted (RDKit `Draw.rdMolDraw2D` atom highlight)
  - Before/after radar chart (8 key axes: absorption, CYP3A4, hERG, BBB, solubility, metabolic stability, mutagenicity, Pgp)
  - Explanation card: mechanism in plain English + real-world drug example that succeeded/failed on this property
7. Validate against known drugs: aspirin, ibuprofen, known clinical failures

**Version 2 (Week 2+):**

- Manual what-if tweaks (user picks their own transformation, sees instant re-score)
- ChEMBL matched molecular pair evidence: "In 312 pairs in ChEMBL, aromatic fluorination improved microsomal stability by median 2.8×" — real experimental backing per suggestion (ChEMBL free REST API)

**Version 3 (Future):**

- NTD focus mode (TB, malaria, leishmaniasis — preloaded known failures and targets)
- Web-hosted version (Streamlit Community Cloud — free)
- Expanded transformation library from ChEMBL MMP mining

**Version 4**

- Batch mode (upload CSV of SMILES)
- Export: PDF one-pager per molecule

---

# 5. Unique Value

No popular free tool (SwissADME, ADMETlab 3.0, pkCSM) generates ranked minimal fixes with mechanistic explanations. Generative AI does large scaffold hops but often breaks key pharmacophores and lacks transparency. This fills the exact "quick actionable hypothesis + teach me why" gap — especially in education, open drug discovery, and small-biotech hit-to-lead.

The explanation cards are the key differentiator. They are hardcoded (not LLM-generated), mechanistically accurate, and written once — which means they're always correct and always fast.

---

# 6. Roadmap

- ADMET-AI integration + 41-endpoint traffic light dashboard
- Transformation library (15 SMARTS rules) + tweak engine
- Ranked output by failing endpoints
- Radar chart (before/after per tweak) + highlighted structural diff
- Hardcoded explanation cards (one per transformation type)
- Name lookup + validation on known drugs
- GitHub launch with clear README
- ChEMBL MMP evidence layer (Version 2)
- Manual what-if mode + batch mode (Version 2)
- Web deployment + NTD focus mode (Version 3)

---

