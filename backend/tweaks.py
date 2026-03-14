from rdkit import Chem

from scoring import predict_raw, score_molecule, KEY_PROPERTIES, PROPERTY_MAP
from transforms import TRANSFORMS, apply_transform


def _calc_improvement(original_raw, new_raw, failing_keys):
    """Calculate improvement of a tweak on failing properties.

    Returns (score, details) where score is a composite ranking value
    and details is a list of per-property changes.
    """
    fixes = 0
    delta = 0.0
    details = []

    for prop_def in KEY_PROPERTIES:
        key = prop_def["key"]
        if key not in failing_keys:
            continue
        if key not in original_raw or key not in new_raw:
            continue

        orig_val = original_raw[key]
        new_val = new_raw[key]

        if prop_def["good_direction"] == "below":
            improvement = orig_val - new_val
            now_passing = new_val < prop_def["threshold"]
        else:
            improvement = new_val - orig_val
            now_passing = new_val >= prop_def["threshold"]

        was_passing = key not in failing_keys
        if not was_passing and now_passing:
            fixes += 1

        if improvement > 0:
            details.append({
                "key": key,
                "name": prop_def["name"],
                "before": round(orig_val, 4),
                "after": round(new_val, 4),
                "fixed": not was_passing and now_passing,
                "good_direction": prop_def["good_direction"],
            })

        delta += improvement

    # Fixes count most, then total delta as tiebreaker
    composite = fixes * 1000 + delta
    return composite, details


def generate_tweaks(smiles):
    """Generate ranked structural tweaks for a molecule.

    Applies the transformation library, re-scores each variant on failing
    properties, and returns the top 3 most impactful changes.
    """
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"Invalid SMILES string: {smiles}")

    canonical = Chem.MolToSmiles(mol)
    original_scores = score_molecule(canonical)
    original_raw = predict_raw(canonical)
    failing_keys = {f["key"] for f in original_scores["failing"]}

    if not failing_keys:
        return {
            "smiles": canonical,
            "message": "No failing properties detected \u2014 molecule has a clean ADMET profile.",
            "tweaks": [],
        }

    candidates = []

    for transform in TRANSFORMS:
        products = apply_transform(mol, transform)
        if not products:
            continue

        best_for_transform = None
        best_score = -float("inf")

        for prod_smiles in products:
            try:
                new_raw = predict_raw(prod_smiles)
            except Exception:
                continue

            score, details = _calc_improvement(original_raw, new_raw, failing_keys)

            if score > best_score and details:
                best_score = score
                best_for_transform = {
                    "transform_id": transform["id"],
                    "transform_name": transform["name"],
                    "description": transform["description"],
                    "explanation": transform["explanation"],
                    "smiles_before": canonical,
                    "smiles_after": prod_smiles,
                    "improvement_score": round(score, 4),
                    "improved_properties": details,
                }

        if best_for_transform is not None and best_score > 0:
            candidates.append(best_for_transform)

    candidates.sort(key=lambda x: x["improvement_score"], reverse=True)

    # Deduplicate: one result per transform type
    seen = set()
    unique = []
    for c in candidates:
        if c["transform_id"] not in seen:
            seen.add(c["transform_id"])
            c["rank"] = len(unique) + 1
            unique.append(c)

    return {
        "smiles": canonical,
        "tweaks": unique[:3],
    }
