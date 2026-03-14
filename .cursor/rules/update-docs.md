---
description: Keep documentation in sync with code changes
alwaysApply: true
---

# Documentation Maintenance

After every code change, update the relevant documentation:

| What changed | Update |
|--------------|--------|
| API endpoints (new/removed/request/response shape) | `TECH_STACK.md` (API Design), `README.md` (run/usage) |
| Backend packages, 3D/structure, scoring logic | `TECH_STACK.md`, `requirements.txt` (if deps change) |
| ADMET-AI, RDKit, SDF, ETKDG, transforms, tweak engine | `TECH_STACK.md`, `README.md` |
| Frontend UI (3D viewer, radar, input display) | `README.md`, `ROADMAP.md` (version features) |
| Version scope (V1/V2/V3 features) | `ROADMAP.md`, `README.md` |
| Name lookup, display label, PubChem | `TECH_STACK.md`, `README.md` |
| Cursor/IDE conventions or patterns | `.cursor/rules/*.mdc` |

Keep docs concise — update only the affected sections, don't rewrite entire files.
