from rdkit import Chem

_model = None
_discovered_keys = None

KEY_PROPERTIES = [
    {
        "key": "HIA_Hou",
        "name": "Oral Absorption",
        "short": "Absorbed orally?",
        "category": "Absorption",
        "type": "classification",
        "threshold": 0.5,
        "good_direction": "above",
        "good_label": "Likely absorbed",
        "bad_label": "Poorly absorbed",
        "explanation": (
            "Probability of being absorbed through the human intestinal lining. "
            "Values above 0.5 indicate the molecule is likely orally bioavailable."
        ),
    },
    {
        "key": "Caco2_Wang",
        "name": "Caco-2 Permeability",
        "short": "Crosses gut lining?",
        "category": "Absorption",
        "type": "regression",
        "threshold": -5.15,
        "good_direction": "above",
        "good_label": "Permeable",
        "bad_label": "Low permeability",
        "explanation": (
            "Caco-2 is a standard cell-based assay that predicts how well a compound crosses "
            "the gut lining. Values above \u22125.15 log cm/s indicate good permeability for oral drugs."
        ),
    },
    {
        "key": "Solubility_AqSolDB",
        "name": "Aqueous Solubility",
        "short": "Dissolves in water?",
        "category": "Absorption",
        "type": "regression",
        "threshold": -4.0,
        "good_direction": "above",
        "good_label": "Soluble",
        "bad_label": "Poorly soluble",
        "explanation": (
            "Aqueous solubility (logS mol/L). A drug must dissolve to be absorbed. "
            "Values above \u22124.0 are generally acceptable for oral formulation."
        ),
    },
    {
        "key": "BBB_Martins",
        "name": "BBB Penetration",
        "short": "Reaches the brain?",
        "category": "Distribution",
        "type": "classification",
        "threshold": 0.5,
        "good_direction": "above",
        "good_label": "BBB-permeable",
        "bad_label": "BBB-impermeable",
        "explanation": (
            "Predicts whether the molecule can cross the blood\u2013brain barrier. Desirable for "
            "CNS drugs; often undesirable for drugs meant to act only in the body."
        ),
        "context_dependent": True,
    },
    {
        "key": "Pgp_Broccatelli",
        "name": "P-gp Substrate",
        "short": "Pumped out of cells?",
        "category": "Distribution",
        "type": "classification",
        "threshold": 0.5,
        "good_direction": "below",
        "good_label": "Not a P-gp substrate",
        "bad_label": "P-gp substrate \u2014 efflux risk",
        "explanation": (
            "P-gp is an efflux pump that pushes some drugs out of cells, reducing absorption "
            "and brain uptake. If the molecule is a P-gp substrate, oral bioavailability can be limited."
        ),
    },
    {
        "key": "CYP3A4_Veith",
        "name": "CYP3A4 Inhibition",
        "short": "Blocks liver enzyme?",
        "category": "Metabolism",
        "type": "classification",
        "threshold": 0.5,
        "good_direction": "below",
        "good_label": "Safe",
        "bad_label": "Inhibitor \u2014 drug interaction risk",
        "explanation": (
            "CYP3A4 metabolizes ~50% of marketed drugs. Inhibiting it causes dangerous "
            "drug-drug interactions. This killed mibefradil (Posicor) in 1998."
        ),
    },
    {
        "key": "CYP2D6_Veith",
        "name": "CYP2D6 Inhibition",
        "short": "Blocks CYP2D6?",
        "category": "Metabolism",
        "type": "classification",
        "threshold": 0.5,
        "good_direction": "below",
        "good_label": "Safe",
        "bad_label": "Inhibitor \u2014 drug interaction risk",
        "explanation": (
            "CYP2D6 metabolizes ~25% of drugs including many antidepressants and "
            "beta-blockers. Inhibition can cause toxic accumulation of co-administered drugs."
        ),
    },
    {
        "key": "hERG",
        "name": "hERG Blocking",
        "short": "Cardiac risk?",
        "category": "Toxicity",
        "type": "classification",
        "threshold": 0.5,
        "good_direction": "below",
        "good_label": "Safe",
        "bad_label": "Blocker \u2014 cardiac arrhythmia risk",
        "explanation": (
            "Blocking the hERG potassium channel can cause dangerous heart rhythm issues (QT prolongation). "
            "This is a standard safety screen; several drugs were withdrawn for this reason."
        ),
    },
    {
        "key": "AMES",
        "name": "AMES Mutagenicity",
        "short": "Causes DNA damage?",
        "category": "Toxicity",
        "type": "classification",
        "threshold": 0.5,
        "good_direction": "below",
        "good_label": "Non-mutagenic",
        "bad_label": "Mutagenic \u2014 DNA damage risk",
        "explanation": (
            "The AMES assay tests for DNA mutagenicity in bacteria. A positive result is a "
            "major liability and can stop a compound from advancing in development."
        ),
    },
    {
        "key": "DILI",
        "name": "Hepatotoxicity",
        "short": "Toxic to liver?",
        "category": "Toxicity",
        "type": "classification",
        "threshold": 0.5,
        "good_direction": "below",
        "good_label": "Safe",
        "bad_label": "Hepatotoxic risk",
        "explanation": (
            "Predicts risk of drug-induced liver injury. DILI is a common reason for "
            "post-market withdrawal, so this is a key safety endpoint."
        ),
    },
]

PROPERTY_MAP = {p["key"]: p for p in KEY_PROPERTIES}

# Subset of 8 properties for radar chart (before/after per tweak)
RADAR_PROPERTY_KEYS = [
    "HIA_Hou",
    "Caco2_Wang",
    "Solubility_AqSolDB",
    "BBB_Martins",
    "CYP3A4_Veith",
    "CYP2D6_Veith",
    "hERG",
    "AMES",
]


def get_model():
    global _model
    if _model is None:
        try:
            from admet_ai import ADMETModel
            _model = ADMETModel()
        except Exception as e:
            # Common points of failure: internet missing for initial download, or model file corruption
            error_msg = str(e).lower()
            if "connection" in error_msg or "timeout" in error_msg or "404" in error_msg:
                raise RuntimeError(
                    "ADMET-AI model could not be loaded. This often happens on the first run if there is no internet "
                    "connection to download the required ML model weights. Please check your connection and try again."
                ) from e
            raise RuntimeError(f"Failed to initialize ADMET-AI model: {e}") from e
    return _model


def predict_raw(smiles):
    """Run ADMET-AI prediction. Returns dict of property_name -> float value."""
    global _discovered_keys
    model = get_model()
    preds = model.predict(smiles=smiles)

    if _discovered_keys is None:
        _discovered_keys = sorted(preds.keys())

    return {k: float(v) for k, v in preds.items()}


def get_available_properties():
    """Return list of all property keys ADMET-AI provides (populated after first prediction)."""
    return _discovered_keys or []


def get_normalized_predictions(smiles):
    """Return ADMET predictions with keys normalized to our KEY_PROPERTIES names."""
    return _normalize_raw(predict_raw(smiles))


def _is_passing(value, prop_def):
    if prop_def["good_direction"] == "above":
        return value >= prop_def["threshold"]
    return value < prop_def["threshold"]


def _normalize_raw(raw):
    """Map raw ADMET-AI keys to our KEY_PROPERTIES keys (exact match, then case-insensitive)."""
    out = {}
    raw_lower = {k.lower(): v for k, v in raw.items()}
    for prop_def in KEY_PROPERTIES:
        key = prop_def["key"]
        if key in raw:
            out[key] = raw[key]
        elif key.lower() in raw_lower:
            out[key] = raw_lower[key.lower()]
    return out


def score_molecule(smiles):
    """Score a molecule and return structured results for the 10 key properties."""
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"Invalid SMILES string: {smiles}")

    canonical = Chem.MolToSmiles(mol)
    full_raw = predict_raw(canonical)
    raw = _normalize_raw(full_raw)

    properties = []
    failing = []

    for prop_def in KEY_PROPERTIES:
        key = prop_def["key"]
        if key not in raw:
            continue

        value = raw[key]
        passing = _is_passing(value, prop_def)
        context_dependent = prop_def.get("context_dependent", False)

        entry = {
            "key": key,
            "name": prop_def["name"],
            "short": prop_def["short"],
            "category": prop_def["category"],
            "value": round(value, 4),
            "passing": passing,
            "label": prop_def["good_label"] if passing else prop_def["bad_label"],
            "explanation": prop_def["explanation"],
            "good_direction": prop_def["good_direction"],
            "context_dependent": context_dependent,
        }

        properties.append(entry)
        if not passing and not context_dependent:
            failing.append(entry)

    fail_count = len(failing)
    total = len(properties)

    if fail_count == 0:
        verdict = "Excellent ADMET profile \u2014 all properties within acceptable ranges"
    elif fail_count <= 2:
        verdict = f"Good overall with {fail_count} concern{'s' if fail_count > 1 else ''} to address"
    elif fail_count <= 4:
        verdict = f"Multiple ADMET concerns ({fail_count}) \u2014 structural optimization recommended"
    else:
        verdict = f"Significant ADMET liabilities ({fail_count}) \u2014 major optimization needed"

    all_properties = sorted(
        [{"key": k, "value": round(float(v), 4)} for k, v in full_raw.items()],
        key=lambda x: x["key"],
    )

    return {
        "smiles": canonical,
        "properties": properties,
        "failing": failing,
        "passing_count": total - fail_count,
        "failing_count": fail_count,
        "total_count": total,
        "verdict": verdict,
        "all_properties": all_properties,
    }
