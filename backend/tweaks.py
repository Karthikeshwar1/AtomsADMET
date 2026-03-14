from rdkit import Chem

from scoring import (
    get_normalized_predictions,
    score_molecule,
    KEY_PROPERTIES,
    RADAR_PROPERTY_KEYS,
    PROPERTY_MAP,
)
from transforms import TRANSFORMS, apply_transform

_transform_map = {t["id"]: t for t in TRANSFORMS}


def _worst_margin_keys(original_raw, key_properties, n=5):
    """Return the n property keys with worst margin to threshold (so we can still rank tweaks when nothing 'fails')."""
    margins = []
    for prop_def in key_properties:
        key = prop_def["key"]
        if key not in original_raw:
            continue
        if prop_def.get("context_dependent"):
            continue
        value = original_raw[key]
        th = prop_def["threshold"]
        if prop_def["good_direction"] == "above":
            margin = value - th  # negative = failing
        else:
            margin = th - value  # negative = failing
        margins.append((key, margin))
    margins.sort(key=lambda x: x[1])  # worst (most negative or smallest positive) first
    return {k for k, _ in margins[:n]}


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
    original_raw = get_normalized_predictions(canonical)
    failing_keys = {f["key"] for f in original_scores["failing"]}
    if not failing_keys:
        failing_keys = _worst_margin_keys(original_raw, KEY_PROPERTIES, n=5)
    if not failing_keys:
        return {
            "smiles": canonical,
            "message": "No ADMET properties available to rank suggestions.",
            "tweaks": [],
        }

    candidates = []

    for transform in TRANSFORMS:
        products = apply_transform(mol, transform)
        if not products:
            continue

        best_for_transform = None
        best_score = -float("inf")

        for prod_smiles, highlight_indices in products:
            try:
                new_raw = get_normalized_predictions(prod_smiles)
            except Exception:
                continue

            score, details = _calc_improvement(original_raw, new_raw, failing_keys)

            if not details:
                continue
            if score > best_score:
                best_score = score
                radar_data = [
                    {
                        "key": key,
                        "name": PROPERTY_MAP[key]["name"] if key in PROPERTY_MAP else key,
                        "before": round(original_raw.get(key, 0), 4),
                        "after": round(new_raw.get(key, 0), 4),
                    }
                    for key in RADAR_PROPERTY_KEYS
                    if key in original_raw and key in new_raw
                ]
                best_for_transform = {
                    "transform_id": transform["id"],
                    "transform_name": transform["name"],
                    "description": transform["description"],
                    "explanation": transform["explanation"],
                    "smiles_before": canonical,
                    "smiles_after": prod_smiles,
                    "highlight_atom_indices": highlight_indices,
                    "improvement_score": round(score, 4),
                    "improved_properties": details,
                    "radar_data": radar_data,
                }

        if best_for_transform is not None:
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


def apply_single_transform(smiles, transform_id):
    """Apply one specific transform to a molecule, re-score, and return structured results."""
    transform = _transform_map.get(transform_id)
    if transform is None:
        raise ValueError(f"Unknown transform: {transform_id}")

    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"Invalid SMILES: {smiles}")

    canonical = Chem.MolToSmiles(mol)
    products = apply_transform(mol, transform)
    if not products:
        return {
            "applied": False,
            "message": f"'{transform['name']}' cannot be applied to this molecule (no matching substructure).",
            "smiles_before": canonical,
        }

    prod_smiles, highlight_indices = products[0]
    original_raw = get_normalized_predictions(canonical)
    new_raw = get_normalized_predictions(prod_smiles)

    changes = []
    for prop_def in KEY_PROPERTIES:
        key = prop_def["key"]
        if key not in original_raw or key not in new_raw:
            continue
        changes.append({
            "key": key,
            "name": prop_def["name"],
            "before": round(original_raw[key], 4),
            "after": round(new_raw[key], 4),
            "good_direction": prop_def["good_direction"],
        })

    radar_data = [
        {
            "key": key,
            "name": PROPERTY_MAP[key]["name"] if key in PROPERTY_MAP else key,
            "before": round(original_raw.get(key, 0), 4),
            "after": round(new_raw.get(key, 0), 4),
        }
        for key in RADAR_PROPERTY_KEYS
        if key in original_raw and key in new_raw
    ]

    return {
        "applied": True,
        "transform_id": transform_id,
        "transform_name": transform["name"],
        "description": transform["description"],
        "explanation": transform["explanation"],
        "smiles_before": canonical,
        "smiles_after": prod_smiles,
        "highlight_atom_indices": highlight_indices,
        "changes": changes,
        "radar_data": radar_data,
    }
