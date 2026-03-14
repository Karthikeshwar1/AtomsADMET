import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(_BACKEND_DIR))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn

from scoring import score_molecule, get_model, get_available_properties
from tweaks import generate_tweaks
from transforms import validate_transforms

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app = FastAPI(title="OpenADMET", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class MoleculeRequest(BaseModel):
    smiles: str


@app.on_event("startup")
async def startup():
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


@app.post("/score")
async def score(request: MoleculeRequest):
    smiles = request.smiles.strip()
    if not smiles:
        raise HTTPException(status_code=400, detail="SMILES string is required")
    try:
        return score_molecule(smiles)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Scoring failed: {e}")


@app.post("/tweaks")
async def tweaks(request: MoleculeRequest):
    smiles = request.smiles.strip()
    if not smiles:
        raise HTTPException(status_code=400, detail="SMILES string is required")
    try:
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
