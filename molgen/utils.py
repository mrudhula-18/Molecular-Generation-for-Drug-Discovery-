# molgen/utils.py
import os
from rdkit import Chem
from rdkit.Chem import AllChem, Descriptors
import logging
import re
import os

# Optional: OpenAI client (install openai via pip)
try:
    from openai import OpenAI
    openai_client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
except Exception:
    openai_client = None

logger = logging.getLogger(__name__)

SMILES_LIKE = re.compile(r'^[A-Za-z0-9@+\-\[\]\(\)=#$%\\/]+$')

def is_smiles_like(text: str) -> bool:
    # naive check: if it contains SMILES characters and no spaces
    return bool(SMILES_LIKE.match(text.strip()))

def generate_smiles_with_llm(prompt_text: str, n: int = 3) -> list:
    """Ask an LLM to propose SMILES strings from a plain-English description.
       This uses the OpenAI responses API if available. Always validate results."""
    if openai_client is None:
        raise RuntimeError("OpenAI client not configured. Set OPENAI_API_KEY in env.")
    system = "You are an assistant that returns only valid SMILES strings, one per line."
    instructions = f"{system}\nUser description: {prompt_text}\nReturn {n} candidate SMILES, each on its own line, no other text."
    resp = openai_client.responses.create(
        model="gpt-4o-mini",  # example: pick a capable model you have access to
        input=[{"role":"user","content":instructions}],
        max_output_tokens=512
    )
    # Extract plain text (API wrappers vary) — keep robust parsing:
    text = ""
    # modern responses SDK puts text in response.output[0].content[0].text or response.output_text
    if hasattr(resp, "output_text"):
        text = resp.output_text
    else:
        # fallback: try to traverse
        try:
            text = " ".join([o.get("text","") for o in resp.output])
        except Exception:
            text = str(resp)

    # split lines and filter plausible SMILES
    candidates = []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        # sometimes LLM includes numbering: "1. CCO"
        s = re.sub(r'^\d+[\.\)\s]+', '', s).strip()
        if is_smiles_like(s):
            candidates.append(s)
    return candidates[:n]

def validate_and_build_3d(smiles: str, embed_seed: int = 42):
    """Return (molblock, properties) if valid, else (None, error_msg)"""
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None, "Invalid SMILES"
    mol = Chem.AddHs(mol)
    # embed 3D
    res = AllChem.EmbedMolecule(mol, randomSeed=embed_seed)
    if res != 0:
        # try a second time with different params
        res = AllChem.EmbedMolecule(mol, randomSeed=embed_seed+1)
        if res != 0:
            return None, "3D embedding failed"

    # optimize geometry
    try:
        AllChem.MMFFOptimizeMolecule(mol)
    except Exception:
        try:
            AllChem.UFFOptimizeMolecule(mol)
        except Exception:
            pass

    molblock = Chem.MolToMolBlock(mol)
    props = {
        "mw": Descriptors.MolWt(Chem.AddHs(mol)),
        "logp": Descriptors.MolLogP(Chem.RemoveHs(mol)),
        "num_atoms": mol.GetNumAtoms(),
        "smiles": Chem.MolToSmiles(Chem.RemoveHs(mol)),
    }
    return molblock, props
