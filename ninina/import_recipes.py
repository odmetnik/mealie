"""Import editorially reviewed Croatian schema.org recipes into Mealie."""
import argparse
import json
import os
import sys
import urllib.request
from pathlib import Path

def main():
    p = argparse.ArgumentParser()
    p.add_argument("file", type=Path)
    p.add_argument("--apply", action="store_true")
    p.add_argument("--journal", type=Path, default=Path("nina-import-journal.json"))
    args = p.parse_args()
    rows = json.loads(args.file.read_text(encoding="utf-8"))
    if not isinstance(rows, list):
        raise ValueError("Očekuje se JSON lista recepata.")
    seen = set()
    for row in rows:
        recipe = row["recipe"]
        key = row["source_id"]
        if key in seen:
            raise ValueError("Duplikat: " + key)
        seen.add(key)
        if row.get("reviewed") is not True or recipe.get("inLanguage") != "hr-HR":
            raise ValueError("Recept nije urednički potvrđen: " + key)
        for field in ("name", "recipeIngredient", "recipeInstructions", "recipeCategory", "image"):
            if not recipe.get(field):
                raise ValueError(f"Nedostaje {field}: {key}")
        for field in ("source", "license", "image_credit", "image_license"):
            if not row.get(field):
                raise ValueError(f"Nedostaje {field}: {key}")
        if recipe.get("@type") != "Recipe" or recipe.get("@context") != "https://schema.org":
            raise ValueError("Neispravna schema.org struktura: " + key)
    print(f"Provjereno zapisa: {len(rows)}")
    if not args.apply:
        print("Probni način: baza nije izmijenjena.")
        return
    base = os.environ["MEALIE_URL"].rstrip("/")
    token = os.environ["MEALIE_TOKEN"]
    journal = json.loads(args.journal.read_text()) if args.journal.exists() else {}
    for row in rows:
        key = row["source_id"]
        if key in journal:
            continue
        recipe = dict(row["recipe"])
        credit = f"Izvor: {row['source']} | Licenca: {row['license']} | Fotografija: {row['image_credit']} ({row['image_license']}) | Hrvatska prilagodba."
        recipe["description"] = (recipe.get("description") or "") + "\n\n" + credit
        payload = {"data": json.dumps(recipe, ensure_ascii=False), "includeCategories": True, "includeTags": True}
        if row["source"].startswith(("https://", "http://")):
            payload["url"] = row["source"]
        request = urllib.request.Request(base + "/api/recipes/create/html-or-json", data=json.dumps(payload).encode(), headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"}, method="POST")
        # Stop on any failure; do not retry an ambiguous write automatically.
        with urllib.request.urlopen(request, timeout=120) as response:
            slug = json.load(response)
        journal[key] = slug
        tmp = args.journal.with_suffix(".tmp")
        tmp.write_text(json.dumps(journal, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(args.journal)
        print(key, slug)

if __name__ == "__main__":
    main()
