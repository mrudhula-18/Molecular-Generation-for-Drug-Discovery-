# molgen/ai_helper.py
import os
import logging
from openai import OpenAI

logger = logging.getLogger(__name__)

def get_ai_molecule_info(name, smiles=None):
    """
    Return textual info about a molecule: properties, uses, safety.
    Compatible with openai>=1.0.0 SDK.
    """
    api_key = ("OPEN-API-KEY")

    if not api_key:
        return "No AI info available (OPENAI_API_KEY not set)."

    try:
        client = OpenAI(api_key=api_key)

        prompt = f"""
        You are a chemistry expert.
        Given the molecule "{name}" {f'with SMILES {smiles}' if smiles else ''}, provide:

        1. Physical properties (melting/boiling point, density)
        2. Chemical properties (solubility, stability)
        3. Common uses and applications
        4. Safety information

        Format your answer clearly with headings.
        """

        # ✅ New OpenAI SDK syntax
        response = client.chat.completions.create(
            model="gpt-4o-mini",  # free if you have API key; or use "gpt-4o"
            messages=[
                {"role": "system", "content": "You are a helpful chemistry assistant."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
            max_tokens=400,
        )

        text_info = response.choices[0].message.content.strip()
        return text_info

    except Exception as e:
        logger.error(f"OpenAI call failed for {name}: {e}")
        return f"Could not fetch AI info: {e}"