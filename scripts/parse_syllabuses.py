#!/usr/bin/env python3
"""
Parse official SEAB H2 Mathematics syllabus PDF (9758_y26_sy.pdf).
Extracts Section A (Pure Mathematics) and Section B (Probability and Statistics)
topics and sub-topics, saving syllabus/syllabus_reference.json.
"""
import json
import re
from pathlib import Path
import fitz

BASE_DIR = Path("/Users/abc/Desktop/Study & School/H2_Math")
SYLLABUS_DIR = BASE_DIR / "syllabus"


def main():
    doc = fitz.open(str(SYLLABUS_DIR / "9758_y26_sy.pdf"))
    pages = [p.get_text("text") or "" for p in doc]
    doc.close()

    # Content outline is pages 6..13 (0-indexed 5..12)
    outline_text = "\n".join(pages[5:13])
    lines = [ln.strip() for ln in outline_text.splitlines() if ln.strip()]

    topics = []
    cur_section = "Pure Mathematics"
    for idx, ln in enumerate(lines):
        if "SECTION A: PURE MATHEMATICS" in ln.upper():
            cur_section = "Pure Mathematics"
        elif "SECTION B: PROBABILITY AND STATISTICS" in ln.upper():
            cur_section = "Probability and Statistics"
        m = re.match(r"^(\d+\.\d+)\s+(.+)$", ln)
        if m:
            topics.append({"section": cur_section, "code": m.group(1), "title": m.group(2)})

    ref = {
        "9758": {
            "code": "9758",
            "topic_count": len(topics),
            "topics": topics,
            "outline_excerpt": outline_text[:5000],
        }
    }
    out = SYLLABUS_DIR / "syllabus_reference.json"
    out.write_text(json.dumps(ref, indent=2))
    print(f"Wrote {out}")
    print(f"=== 9758 ({len(topics)} sub-topics) ===")
    for t in topics:
        print(f"  [{t['section']}] {t['code']} {t['title']}")


if __name__ == "__main__":
    main()
