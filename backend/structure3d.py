"""
Generate 3D molecular coordinates for display.
Uses RDKit ETKDG to produce a reasonable conformation; output is SDF string for 3Dmol.js.
"""

from rdkit import Chem
from rdkit.Chem import AllChem


def get_3d_sdf(smiles: str) -> str:
    """
    Return an SDF block (string) with 3D coordinates for the given SMILES.
    Adds hydrogens, embeds with ETKDG, and returns MOL block format.
    """
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"Invalid SMILES: {smiles}")

    mol = Chem.AddHs(mol)
    try:
        params = AllChem.ETKDGv2()
    except AttributeError:
        params = AllChem.ETKDG()
    result = AllChem.EmbedMolecule(mol, params)
    if result != 0:
        AllChem.EmbedMolecule(mol, useRandomCoords=True)

    AllChem.MMFFOptimizeMolecule(mol, maxIters=200)

    return Chem.MolToMolBlock(mol)
