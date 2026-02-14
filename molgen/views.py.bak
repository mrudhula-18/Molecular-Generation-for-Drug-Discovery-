from django.shortcuts import render
from django.http import JsonResponse
from rdkit import Chem
from rdkit.Chem import AllChem

def index(request):
    return render(request, "molgen/index.html")

def generate(request):
    if request.method == "POST":
        input_text = request.POST.get("input_text", "").strip()

        # Try to parse as SMILES
        mol = Chem.MolFromSmiles(input_text)
        if mol is None:
            return JsonResponse({"success": False, "message": "Invalid SMILES!"})

        # Add hydrogens and generate 3D coordinates
        mol_h = Chem.AddHs(mol)
        AllChem.EmbedMolecule(mol_h, randomSeed=0xf00d)
        AllChem.UFFOptimizeMolecule(mol_h)

        # Convert to MolBlock (3D coordinates)
        molblock = Chem.MolToMolBlock(mol_h)

        # Simple properties
        props = {
            "NumAtoms": mol_h.GetNumAtoms(),
            "Formula": Chem.rdMolDescriptors.CalcMolFormula(mol_h)
        }

        return JsonResponse({"success": True, "molblock": molblock, "properties": props})
