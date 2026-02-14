from django.shortcuts import render
from django.http import JsonResponse
from django.core.cache import cache
from rdkit import Chem
from rdkit.Chem import AllChem, rdMolDescriptors
from molgen.ai_helper import get_ai_molecule_info
from difflib import get_close_matches
import pubchempy as pcp
import logging

# If you have AI info helper (optional)
try:
    from .ai_helper import get_ai_molecule_info
except ImportError:
    def get_ai_molecule_info(name):
        return f"No AI info available for {name}"

logger = logging.getLogger(__name__)

# Local dictionary for fast lookups
MOLECULE_DICT = {
    'benzene': 'C1=CC=CC=C1',
    'ethanol': 'CCO',
    'water': 'O',
    'acetone': 'CC(=O)C',
    'methane': 'C',
    'ammonia': 'N',
    'formaldehyde': 'C=O',
    'phenol': 'C1=CC=C(C=C1)O',
    'toluene': 'CC1=CC=CC=C1',
    'paracetamol': 'CC(=O)NC1=CC=C(C=C1)O',
    'aspirin': 'CC(=O)OC1=CC=CC=C1C(=O)O',
    'ibuprofen': 'CC(C)CC1=CC=C(C=C1)C(C)C(=O)O',
    'caffeine': 'CN1C=NC2=C1C(=O)N(C(=O)N2C)C',
    'penicillin g': 'CC1(C)SCC(N1C(=O)C2=CC=CC=C2C(=O)O)C(=O)O',
    'morphine': 'CN1CCC23C4C1CC(O)(C2C=CC3O)C4=O',
    'dopamine': 'C1=CC(=CC=C1CCN)O',
}

CACHE_PREFIX = "molgen_smiles_"
CACHE_TIMEOUT_SECONDS = 60 * 60 * 24 * 30  # 30 days

def home(request):
    return render(request, "molgen/home.html")

def index(request):
    return render(request, "molgen/index.html")


def _lookup_local(name: str):
    """Case-insensitive lookup from MOLECULE_DICT"""
    return MOLECULE_DICT.get(name.lower())


def _lookup_pubchem(name: str):
    """Query PubChem for a molecule by name"""
    try:
        compounds = pcp.get_compounds(name, 'name')
        if compounds:
            cmpd = compounds[0]
            smiles = cmpd.canonical_smiles
            preferred = cmpd.iupac_name or cmpd.synonyms[0] if cmpd.synonyms else name
            return smiles, preferred
    except Exception as e:
        logger.warning(f"PubChem lookup failed for {name}: {e}")
    return None, None


def generate(request):
    """Main view for molecule generation and info retrieval."""
    if request.method != "POST":
        return JsonResponse({"success": False, "message": "POST required."})

    raw_input = request.POST.get("input_text", "").strip()
    if not raw_input:
        return JsonResponse({"success": False, "message": "No input provided."})

    exact_match = True
    suggestions = []
    used_name = raw_input

    # 1️⃣ Try SMILES directly
    mol = Chem.MolFromSmiles(raw_input)

    # 2️⃣ Local dictionary lookup
    if mol is None:
        exact_match = False
        name = raw_input.lower()
        cached_smiles = cache.get(CACHE_PREFIX + name)

        if cached_smiles:
            mol = Chem.MolFromSmiles(cached_smiles)
            used_name = name
            exact_match = True

        if mol is None:
            local_smiles = _lookup_local(name)
            if local_smiles:
                mol = Chem.MolFromSmiles(local_smiles)
                used_name = name
                exact_match = True

    # 3️⃣ Fuzzy match suggestions
    if mol is None:
        suggestions = get_close_matches(raw_input.lower(), MOLECULE_DICT.keys(), n=3, cutoff=0.6)
        if suggestions:
            smi = MOLECULE_DICT[suggestions[0]]
            mol = Chem.MolFromSmiles(smi)
            used_name = suggestions[0]

    # 4️⃣ Try PubChem API if still None
    if mol is None:
        smiles, preferred = _lookup_pubchem(raw_input)
        if smiles:
            mol = Chem.MolFromSmiles(smiles)
            if mol:
                used_name = preferred or raw_input
                cache.set(CACHE_PREFIX + raw_input.lower(), smiles, CACHE_TIMEOUT_SECONDS)

    # 5️⃣ Final fail check
    if mol is None:
        return JsonResponse({
            "success": False,
            "message": "Invalid SMILES or unknown molecule.",
            "suggestions": suggestions
        })

    # 6️⃣ Generate 3D structure safely
    try:
        mol_h = Chem.AddHs(mol)
        if AllChem.EmbedMolecule(mol_h, randomSeed=0xf00d) == -1:
            raise ValueError("Embedding failed.")
        AllChem.UFFOptimizeMolecule(mol_h)
        molblock = Chem.MolToMolBlock(mol_h)
    except Exception as e:
        logger.error(f"RDKit 3D generation failed: {e}")
        return JsonResponse({
            "success": False,
            "message": f"Failed to generate 3D coordinates: {e}"
        })

    # 7️⃣ Calculate properties
    props = {
        "NumAtoms": mol_h.GetNumAtoms(),
        "Formula": rdMolDescriptors.CalcMolFormula(mol_h)
    }

    # 8️⃣ Atom labels + adjacency list
    atoms = []
    adjacency = {}
    for i, atom in enumerate(mol_h.GetAtoms(), start=1):
        label = f"{atom.GetSymbol()}{i}"
        atoms.append(label)
        adjacency[label] = [
            f"{nbr.GetSymbol()}{nbr.GetIdx() + 1}" for nbr in atom.GetNeighbors()
        ]

    # 9️⃣ Optional AI info
    smiles_str = Chem.MolToSmiles(mol) if mol else None
    ai_info = get_ai_molecule_info(used_name, smiles=smiles_str)

    # ✅ Final response
    return JsonResponse({
        "success": True,
        "molblock": molblock,
        "properties": props,
        "atoms": atoms,
        "adjacency": adjacency,
        "used_name": used_name,
        "exact_match": exact_match,
        "suggestions": suggestions,
        "ai_info": ai_info,
    })