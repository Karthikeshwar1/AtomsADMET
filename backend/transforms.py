from rdkit import Chem
from rdkit.Chem import AllChem


TRANSFORMS = [
    {
        "id": "aromatic_fluorination",
        "name": "Aromatic Fluorination",
        "smirks": "[cH:1]>>[c:1]F",
        "description": "Adds fluorine at an aromatic C\u2013H position to block CYP-mediated oxidation.",
        "explanation": (
            "Cytochrome P450 enzymes oxidize unsubstituted aromatic positions as a primary "
            "clearance pathway. Fluorine forms a C\u2013F bond nearly the same size as C\u2013H but far "
            "stronger, resisting oxidation. Strategic fluorination improved metabolic stability "
            "10-fold in the development of ezetimibe (Zetia)."
        ),
        "improves": ["CYP3A4_Veith", "CYP2D6_Veith"],
    },
    {
        "id": "oh_to_f",
        "name": "Hydroxyl \u2192 Fluorine",
        "smirks": "[CX4:1][OH]>>[CX4:1]F",
        "description": "Replaces an aliphatic hydroxyl with fluorine to block glucuronidation.",
        "explanation": (
            "Hydroxyl groups are prime targets for Phase II glucuronidation, rapidly clearing "
            "drugs from the body. Fluorine mimics oxygen\u2019s electronegativity and size without "
            "serving as a glucuronidation substrate. This bioisosteric swap is one of the most "
            "common moves in lead optimization."
        ),
        "improves": ["Clearance_Hepatocyte_AZ", "Clearance_Microsome_AZ"],
    },
    {
        "id": "methyl_to_cf3",
        "name": "Methyl \u2192 Trifluoromethyl",
        "smirks": "[c:1][C:2]([H])([H])[H]>>[c:1][C:2](F)(F)F",
        "description": "Replaces an aromatic methyl with \u2013CF\u2083 to block CYP oxidation of the benzylic position.",
        "explanation": (
            "Aromatic methyl groups are readily oxidized by CYP enzymes to hydroxymethyl and "
            "then carboxylic acid metabolites. The \u2013CF\u2083 group is metabolically inert due to "
            "the strength of C\u2013F bonds. This increased half-life by 3\u00d7 in the development of "
            "celecoxib (Celebrex)."
        ),
        "improves": ["CYP3A4_Veith", "Half_Life_Obach"],
    },
    {
        "id": "n_methylation",
        "name": "N-Methylation",
        "smirks": "[NH1:1]>>[N:1]C",
        "description": "Methylates a secondary amine to reduce H-bond donor count and improve permeability.",
        "explanation": (
            "N\u2013H bonds act as hydrogen bond donors, increasing polarity and reducing passive "
            "membrane permeation. Methylation removes this donor while adding lipophilicity, "
            "often improving oral absorption. Sumatriptan (Imitrex) used N-methylation to "
            "optimize its pharmacokinetic profile."
        ),
        "improves": ["HIA_Hou", "Caco2_Wang"],
    },
    {
        "id": "ester_to_amide",
        "name": "Ester \u2192 Amide",
        "smirks": "[C:1](=[O:2])O[C:3]>>[C:1](=[O:2])[NH][C:3]",
        "description": "Converts an ester to an amide to resist esterase-mediated hydrolysis.",
        "explanation": (
            "Ester bonds are rapidly cleaved by ubiquitous esterases in plasma and liver, "
            "giving many ester-containing drugs very short half-lives. The amide bond is "
            "resistant to esterase hydrolysis while maintaining similar geometry. This is "
            "one of the most fundamental transformations in medicinal chemistry."
        ),
        "improves": ["Half_Life_Obach", "Clearance_Microsome_AZ"],
    },
    {
        "id": "phenol_to_methoxy",
        "name": "Phenol \u2192 Methyl Ether",
        "smirks": "[c:1][OH]>>[c:1]OC",
        "description": "Caps a phenolic \u2013OH as methyl ether to block Phase II conjugation.",
        "explanation": (
            "Phenolic \u2013OH groups are rapidly conjugated by UDP-glucuronosyltransferases "
            "(UGTs) and sulfotransferases, leading to fast clearance. Capping as a methyl "
            "ether removes the UGT substrate while retaining the oxygen\u2019s electronic effects "
            "on the ring. This improved oral bioavailability of raloxifene analogs."
        ),
        "improves": ["Bioavailability_Ma", "Clearance_Hepatocyte_AZ"],
    },
    {
        "id": "nitro_to_amino",
        "name": "Nitro \u2192 Amino",
        "smirks": "[c:1][N+:2](=[O])[O-]>>[c:1][NH2:2]",
        "description": "Replaces a nitro group with amino to eliminate mutagenicity risk.",
        "explanation": (
            "Aromatic nitro groups are a well-known structural alert for mutagenicity \u2014 "
            "they are reduced by nitroreductases to reactive nitroso and hydroxylamine "
            "intermediates that form DNA adducts. Replacing \u2013NO\u2082 with \u2013NH\u2082 eliminates this "
            "liability. This was critical in the evolution from nilutamide to enzalutamide "
            "for prostate cancer."
        ),
        "improves": ["AMES", "DILI"],
    },
    {
        "id": "aniline_to_acetamide",
        "name": "Aniline \u2192 Acetamide",
        "smirks": "[c:1][NH2:2]>>[c:1][NH:2]C(=O)C",
        "description": "Acetylates an aniline nitrogen to reduce oxidative toxicity risk.",
        "explanation": (
            "Free anilines (aromatic \u2013NH\u2082) can be oxidized by CYP enzymes to reactive "
            "hydroxylamine metabolites, causing idiosyncratic toxicity and methemoglobinemia. "
            "Acetylation blocks this oxidation pathway. The toxicity difference between aniline "
            "and acetanilide (precursor to Tylenol) demonstrated this principle over a century ago."
        ),
        "improves": ["DILI", "ClinTox"],
    },
    {
        "id": "thioether_to_sulfone",
        "name": "Thioether \u2192 Sulfone",
        "smirks": "[C:1][S:2][C:3]>>[C:1][S:2](=O)(=O)[C:3]",
        "description": "Oxidizes a thioether to sulfone to prevent CYP-mediated S-oxidation.",
        "explanation": (
            "Thioether groups are readily oxidized by CYP enzymes to sulfoxide and then "
            "sulfone metabolites, contributing to metabolic instability and sometimes reactive "
            "metabolite formation. Pre-oxidizing to the sulfone eliminates this pathway. "
            "Dapsone\u2019s sulfone form (used in leprosy treatment) exemplifies improved stability."
        ),
        "improves": ["Clearance_Microsome_AZ", "Half_Life_Obach"],
    },
    {
        "id": "chloro_to_fluoro",
        "name": "Chlorine \u2192 Fluorine",
        "smirks": "[c:1]Cl>>[c:1]F",
        "description": "Replaces aromatic chlorine with fluorine to reduce lipophilicity and toxicity risk.",
        "explanation": (
            "Aromatic chlorines increase lipophilicity and can form reactive glutathione "
            "conjugates via nucleophilic aromatic substitution, leading to idiosyncratic "
            "toxicity. Fluorine provides similar electronic effects with lower lipophilicity "
            "and no reactive metabolite risk, often improving the overall safety profile."
        ),
        "improves": ["DILI", "Lipophilicity_AstraZeneca"],
    },
    {
        "id": "cyclopropyl_for_methyl",
        "name": "Methyl \u2192 Cyclopropyl",
        "smirks": "[c:1][C:2]([H])([H])[H]>>[c:1][C:2]1CC1",
        "description": "Replaces an aromatic methyl with cyclopropyl to improve metabolic stability.",
        "explanation": (
            "Cyclopropyl is similar in size to methyl but far more resistant to CYP oxidation "
            "because ring strain makes ring-opening unfavorable. This swap is increasingly "
            "popular in modern drug design \u2014 cyclopropyl groups appear in blockbusters like "
            "ticagrelor (Brilinta) and abemaciclib (Verzenio)."
        ),
        "improves": ["CYP3A4_Veith", "Half_Life_Obach"],
    },
    {
        "id": "primary_amine_dimethyl",
        "name": "Primary Amine \u2192 Dimethylamine",
        "smirks": "[CX4:1][NH2:2]>>[CX4:1][N:2](C)C",
        "description": "Converts a primary aliphatic amine to dimethylamine to reduce basicity.",
        "explanation": (
            "Primary aliphatic amines are highly basic (pKa ~10), extensively protonated at "
            "physiological pH, and subject to MAO-mediated oxidative deamination. Dimethylation "
            "reduces basicity, blocks MAO oxidation, and often improves oral absorption. This "
            "strategy was used in the optimization of many CNS drug candidates."
        ),
        "improves": ["HIA_Hou", "Caco2_Wang"],
    },
]


_compiled_reactions = {}


def _get_reaction(smirks):
    if smirks not in _compiled_reactions:
        rxn = AllChem.ReactionFromSmarts(smirks)
        if rxn is None:
            return None
        _compiled_reactions[smirks] = rxn
    return _compiled_reactions[smirks]


def _get_new_atom_indices(product_mol):
    """Return 0-based indices of atoms in the product that are 'new' (no atom map from reactant)."""
    return [
        i for i in range(product_mol.GetNumAtoms())
        if product_mol.GetAtomWithIdx(i).GetAtomMapNum() == 0
    ]


def apply_transform(mol, transform):
    """Apply a SMIRKS transformation to a molecule.

    Returns a list of (smiles, highlight_indices) for up to 3 products.
    highlight_indices are 0-based atom indices in the product to highlight (the changed/new atoms).
    """
    rxn = _get_reaction(transform["smirks"])
    if rxn is None:
        return []

    try:
        product_sets = rxn.RunReactants((mol,))
    except Exception:
        return []

    original_smiles = Chem.MolToSmiles(mol)
    seen = set()
    products = []

    for product_set in product_sets:
        if not product_set:
            continue
        product = product_set[0]
        try:
            Chem.SanitizeMol(product)
            smi = Chem.MolToSmiles(product)
        except Exception:
            continue

        if not smi or smi == original_smiles or smi in seen:
            continue

        valid = True
        for atom in product.GetAtoms():
            if atom.GetNumRadicalElectrons() > 0:
                valid = False
                break
        if not valid:
            continue

        highlight = _get_new_atom_indices(product)
        seen.add(smi)
        products.append((smi, highlight))
        if len(products) >= 3:
            break

    return products


def validate_transforms():
    """Validate all SMIRKS at startup. Returns list of (id, ok, error)."""
    test_mol = Chem.MolFromSmiles("c1ccc(C)cc1O")
    results = []
    for t in TRANSFORMS:
        rxn = _get_reaction(t["smirks"])
        if rxn is None:
            results.append((t["id"], False, "Invalid SMIRKS"))
            continue
        try:
            products = apply_transform(test_mol, t)
            results.append((t["id"], True, f"{len(products)} products"))
        except Exception as e:
            results.append((t["id"], False, str(e)))
    return results
