import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(_BACKEND_DIR))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from contextlib import asynccontextmanager
import uvicorn
import pubchempy as pcp
from rdkit import Chem

from fastapi.responses import PlainTextResponse

from scoring import score_molecule, get_model, get_available_properties
from tweaks import generate_tweaks, apply_single_transform
from transforms import TRANSFORMS, validate_transforms
from structure3d import get_3d_sdf

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Loading ADMET-AI model...")
    try:
        model = get_model()
        print("Model loaded. Running validation prediction...")
        from scoring import predict_raw
        preds = predict_raw("C")
        print(f"  {len(preds)} ADMET properties available")
    except Exception as e:
        print(f"WARNING: Could not load ADMET-AI model: {e}", file=sys.stderr)
        print("  The /score and /tweaks endpoints will fail until the model is available.")

    print("Validating transformation library...")
    results = validate_transforms()
    for tid, ok, msg in results:
        status = "OK" if ok else "FAIL"
        print(f"  [{status}] {tid}: {msg}")

    print(f"Serving frontend from: {FRONTEND_DIR}")
    print("Ready at http://localhost:8000")
    yield
    print("Shutting down AtomsADMET backend...")


app = FastAPI(title="AtomsADMET", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class MoleculeRequest(BaseModel):
    smiles: str


class WhatIfRequest(BaseModel):
    smiles: str
    transform_id: str


# Simple in-memory cache for name resolution
_name_cache = {}


def resolve_input(query: str):
    """
    Resolve input string to (canonical_smiles, display_label).
    display_label: the name (if resolved via PubChem) or the canonical SMILES (if input was SMILES).
    """
    query = query.strip()
    if not query:
        raise ValueError("Input query is empty")

    query_lower = query.lower()

    # 1. Try as SMILES first (fastest)
    mol = Chem.MolFromSmiles(query)
    if mol is not None:
        canonical = Chem.MolToSmiles(mol)
        return canonical, canonical

    # 2. Check local cache
    if query_lower in _name_cache:
        resolved = _name_cache[query_lower]
        print(f"  Resolved '{query}' from cache: {resolved}")
        return resolved, query

    # 3. Try as name via PubChem
    print(f"Resolving name '{query}' via PubChem...")
    try:
        compounds = pcp.get_compounds(query, "name")
        if compounds and compounds[0].isomeric_smiles:
            resolved = compounds[0].isomeric_smiles
            print(f"  Resolved to: {resolved}")
            _name_cache[query_lower] = resolved
            return resolved, query
    except (pcp.PubChemHTTPError, Exception) as e:
        error_msg = str(e).lower()
        if "connection" in error_msg or "timeout" in error_msg or "failed to establish" in error_msg:
            print(f"  PubChem lookup failed (Internet issue): {e}")
            raise ValueError(
                f"Could not resolve '{query}'. Internet connection required for name lookup. "
                "Please provide a SMILES string for offline use."
            )
        print(f"  PubChem lookup failed: {e}")

    raise ValueError(f"Could not resolve '{query}' as a valid SMILES or chemical name.")


@app.post("/score")
async def score(request: MoleculeRequest):
    try:
        smiles, display_label = resolve_input(request.smiles)
        data = score_molecule(smiles)
        data["display_label"] = display_label
        return data
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Scoring failed: {e}")


@app.post("/tweaks")
async def tweaks(request: MoleculeRequest):
    try:
        smiles, display_label = resolve_input(request.smiles)
        data = generate_tweaks(smiles)
        data["display_label"] = display_label
        n = len(data.get("tweaks", []))
        print(f"  /tweaks: returning {n} suggestion(s)")
        return data
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Tweak generation failed: {e}")


@app.get("/transforms")
async def list_transforms():
    return [
        {"id": t["id"], "name": t["name"], "description": t["description"]}
        for t in TRANSFORMS
    ]


@app.post("/whatif")
async def whatif(request: WhatIfRequest):
    try:
        smiles, _ = resolve_input(request.smiles)
        return apply_single_transform(smiles, request.transform_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"What-If failed: {e}")


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "properties_available": len(get_available_properties()),
    }


@app.get("/structure3d", response_class=PlainTextResponse)
async def structure_3d(smiles: str):
    """Return 3D coordinates as SDF (MOL block) for the given SMILES. Used by the frontend 3D viewer."""
    try:
        resolved, _ = resolve_input(smiles.strip())
        sdf = get_3d_sdf(resolved)
        return PlainTextResponse(sdf, media_type="text/plain")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
