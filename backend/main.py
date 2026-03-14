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

from scoring import score_molecule, get_model, get_available_properties
from tweaks import generate_tweaks
from transforms import validate_transforms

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


# Simple in-memory cache for name resolution
_name_cache = {}


def resolve_input(query: str) -> str:
    """
    Resolve input string to a canonical SMILES.
    First tries RDKit SMILES parsing, then local cache, then PubChem name lookup.
    """
    query = query.strip()
    if not query:
        raise ValueError("Input query is empty")

    query_lower = query.lower()

    # 1. Try as SMILES first (fastest)
    mol = Chem.MolFromSmiles(query)
    if mol is not None:
        return Chem.MolToSmiles(mol)

    # 2. Check local cache
    if query_lower in _name_cache:
        print(f"  Resolved '{query}' from cache: {_name_cache[query_lower]}")
        return _name_cache[query_lower]

    # 3. Try as name via PubChem
    print(f"Resolving name '{query}' via PubChem...")
    try:
        compounds = pcp.get_compounds(query, 'name')
        if compounds and compounds[0].isomeric_smiles:
            resolved = compounds[0].isomeric_smiles
            print(f"  Resolved to: {resolved}")
            _name_cache[query_lower] = resolved
            return resolved
    except (pcp.PubChemHTTPError, Exception) as e:
        error_msg = str(e).lower()
        if "connection" in error_msg or "timeout" in error_msg or "failed to establish" in error_msg:
             print(f"  PubChem lookup failed (Internet issue): {e}")
             raise ValueError(f"Could not resolve '{query}'. Internet connection required for name lookup. Please provide a SMILES string for offline use.")
        print(f"  PubChem lookup failed: {e}")

    raise ValueError(f"Could not resolve '{query}' as a valid SMILES or chemical name.")


@app.post("/score")
async def score(request: MoleculeRequest):
    try:
        smiles = resolve_input(request.smiles)
        return score_molecule(smiles)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Scoring failed: {e}")


@app.post("/tweaks")
async def tweaks(request: MoleculeRequest):
    try:
        smiles = resolve_input(request.smiles)
        return generate_tweaks(smiles)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Tweak generation failed: {e}")


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "properties_available": len(get_available_properties()),
    }


app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
