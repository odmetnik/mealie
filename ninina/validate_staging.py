"""Validate the Croatian staging collection without publishing unreviewed recipes."""
import argparse
import json
from pathlib import Path

def validate(rows):
    if not isinstance(rows, list):
        raise ValueError("Očekuje se JSON lista.")
    seen = set()
    counts = {"total": 0, "reviewed": 0, "image_candidates": 0}
    for row in rows:
        key = row["source_id"]
        if not isinstance(key, str) or not key or key in seen:
            raise ValueError(f"Neispravan ili ponovljen ID: {key}")
        seen.add(key)
        recipe = row["recipe"]
        if recipe.get("@type") != "Recipe" or recipe.get("inLanguage") != "hr-HR":
            raise ValueError(f"Neispravan format: {key}")
        for field in ("name", "recipeIngredient", "recipeInstructions", "recipeCategory"):
            if not recipe.get(field):
                raise ValueError(f"Nedostaje {field}: {key}")
        if not isinstance(row.get("source"), dict) or not row["source"] or not row.get("license"):
            raise ValueError(f"Nedostaje podrijetlo: {key}")
        counts["total"] += 1
        counts["reviewed"] += row.get("reviewed") is True
        counts["image_candidates"] += bool(row.get("image_candidate"))
    return counts

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    print(json.dumps(validate(json.loads(args.file.read_text(encoding="utf-8"))), indent=2))
    print("Samo provjera strukture; ništa nije uvezeno niti objavljeno.")

if __name__ == "__main__":
    main()
