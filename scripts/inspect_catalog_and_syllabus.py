#!/usr/bin/env python3
"""Inspect H2 Math SEAB syllabus (9758) and A-Level/JC grail catalog coverage."""
import json
from pathlib import Path
import fitz

BASE = Path("/Users/abc/Desktop/Study & School/H2_Math")

doc = fitz.open(str(BASE / "syllabus" / "9758_y26_sy.pdf"))
print(f"=== 9758_y26_sy.pdf ({len(doc)} pages) ===")
for i in range(len(doc)):
    txt = doc[i].get_text("text")
    print(f"--- Page {i+1} ---")
    print(txt[:1500])
doc.close()

catalog = json.loads((BASE / "scripts" / "grail_catalog.json").read_text())
print("\n=== A-Level / TYS 2021-2025 Candidates ===")
for it in sorted(catalog, key=lambda x: (x.get("year") or 0, x["id"])):
    yr = it.get("year") or 0
    name = it.get("document_name") or ""
    low = name.lower()
    if 2021 <= yr <= 2026 and (
        any(k in low for k in ["a level", "a-level", "alevel", "tys"])
        or (it.get("doc_type") or {}).get("name") == "TYS Answers"
    ):
        print(f"  [{it['id']}] ({yr}) [{(it.get('doc_type') or {}).get('name')}] {name}")
