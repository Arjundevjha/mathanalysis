#!/usr/bin/env python3
"""Comprehensive diagnostic audit CLI for H2 Mathematics (9758) Archive."""
import json
import re
import statistics
import sys
from pathlib import Path

BASE = Path("/Users/abc/Desktop/Study & School/H2_Math")
DATA = json.loads((BASE / "web" / "src" / "data" / "analytics.json").read_text(encoding="utf-8"))
STRATS = json.loads((BASE / "web" / "src" / "data" / "strategies.json").read_text(encoding="utf-8"))
PAPERS_DIR = BASE / "papers"
HTML_PATH = BASE / "web" / ".next" / "server" / "app" / "index.html"

sys.path.insert(0, str(BASE / "scripts"))
import analyze_papers as ap  # noqa: E402
import analyze_strategies as astg  # noqa: E402

if "--inspect-s08" in sys.argv:
    for pcode in ("P1", "P2"):
        for yr, yd in DATA["schools"]["A-Level"]["papers"][pcode]["by_year"].items():
            rel = yd["rel_path"]
            pages = ap.extract_pdf_pages(PAPERS_DIR / rel)
            splits = ap.split_combined_pages(pages, "P1" if pcode == "P1" else "P2")
            txt = splits.get(pcode) or "\n".join(pages)
            for q in ap.segment_questions(txt, pcode):
                tid, _ = ap.classify_question(q["text"], pcode)
                if tid == 7 or re.search(r"argand|complex|locus|arg\s*\(|modulus|\|z", q["text"], re.I):
                    snip = re.sub(r"\s+", " ", q["text"])[:220]
                    print(f"A-Level {yr} {pcode} Q{q['num']} (tid={tid}): {snip}")
    sys.exit(0)

print("=== 1. DIFFICULTY & COVERAGE AUDIT ===")
for pcode in ("P1", "P2"):
    al = DATA["schools"]["A-Level"]["papers"][pcode]
    jcs = [DATA["schools"][sc]["papers"][pcode] for sc in DATA["school_order"] if sc != "A-Level"]
    jc_diffs = [p["difficulty"]["mean"] for p in jcs if p["difficulty"]["mean"] is not None]
    print(f"\n[{pcode}]")
    print(f"  A-Level: q={al['question_count']}, yrs={al['years_covered']}, diff={al['difficulty']['mean']}, feats={al['difficulty']['features']}")
    print(f"  JC mean diff={statistics.mean(jc_diffs):.1f} (min={min(jc_diffs):.1f}, max={max(jc_diffs):.1f})")
    jc_feats = {
        fk: round(statistics.mean(p["difficulty"]["features"][fk] for p in jcs if fk in p["difficulty"]["features"]), 2)
        for fk in al["difficulty"]["features"]
    }
    print(f"  JC avg feats={jc_feats}")
    for sc in DATA["school_order"]:
        p = DATA["schools"][sc]["papers"][pcode]
        if p["question_count"] == 0:
            print(f"  [WARN] {sc} {pcode}: 0 questions")

print("\n=== 2. QUESTION COUNT SYNC ===")
aq = DATA["meta"]["total_questions"]
sq = STRATS["meta"]["total_questions_scanned"]
print(f"  analytics.json total_questions = {aq}")
print(f"  strategies.json total_questions_scanned = {sq}")
print(f"  MATCH = {aq == sq} (delta = {aq - sq})")

print("\n=== 3. SAMPLE BOILERPLATE LEAKAGE CHECK ===")
BANNED = [
    "this document consists of",
    "do not write in this",
    "list of formulae (mf26)",
    "list of formulae (mf27)",
    "turn over",
    "additional materials: list of formulae",
]
leaks = 0
for sc, sobj in DATA["schools"].items():
    for pcode in ("P1", "P2"):
        for s in sobj["papers"][pcode]["samples"]:
            low = s["snippet"].lower()
            for b in BANNED:
                if b in low:
                    leaks += 1
                    print(f"  [LEAK] {sc} {pcode} {s['year']} Q{s['num']} ({b}): {s['snippet'][:120]}")
print(f"  Total boilerplate leaks: {leaks}")

print("\n=== 4. STRATEGIES & WORKED EXAMPLES AUDIT ===")
mark_bracket_re = re.compile(r"\[(\d+)\]")
ui_tag_re = re.compile(r"\[[BMAC]\d(?:[\s,/]+[BMAC]\d)*\]")
strat_issues = []
seen_ex = set()
seen_diag = set()

for st in STRATS["strategies"]:
    sid = st["id"]
    bp = st["stats"]["by_paper"]
    bs = st["stats"]["by_source"]
    ac = st["stats"]["appearance_count"]
    if bp["P1"] + bp["P2"] != ac:
        strat_issues.append(f"{sid}: by_paper sum != appearance_count ({bp} vs {ac})")
    for pc in ("P1", "P2"):
        if pc not in st["papers"] and bp[pc] > 0:
            strat_issues.append(f"{sid}: leaked {bp[pc]} matches into undeclared paper {pc}")
    if bs["alevel"] + bs["jc"] != ac:
        strat_issues.append(f"{sid}: by_source sum != appearance_count ({bs} vs {ac})")
    if bs["alevel"] == 0:
        strat_issues.append(f"{sid}: 0 A-Level appearances")
    for ex in st["examples"]:
        key = (ex.get("school"), ex.get("year"), ex.get("paper"), ex.get("question_num"))
        if key in seen_ex:
            strat_issues.append(f"{ex['id']}: duplicate example key {key}")
        seen_ex.add(key)
        for df in ("diagram_id", "diagram_solution_id"):
            did = ex.get(df)
            if did:
                if did in seen_diag:
                    strat_issues.append(f"{ex['id']}: duplicate diagram_id {did}")
                seen_diag.add(did)
        for pf in ("qp_file", "ans_file"):
            if ex.get(pf) and not (PAPERS_DIR / ex[pf]).is_file():
                strat_issues.append(f"{ex['id']}: missing {pf}={ex[pf]}")
        tags = ui_tag_re.findall(" ".join(ex["solution_steps"]))
        tag_sum = sum(int(d) for t in tags for d in re.findall(r"[BMAC](\d)", t))
        if tag_sum != ex["marks"]:
            strat_issues.append(f"{ex['id']}: solution tag sum {tag_sum} != declared marks {ex['marks']} (tags={tags})")
        _, actives, is_fb = astg.classify_question_strategies(
            ex["question"] + "\n" + " ".join(ex["solution_steps"]),
            paper=ex["paper"],
        )
        if is_fb or sid not in actives:
            strat_issues.append(f"{ex['id']}: self-classification failed (sid={sid}, actives={actives}, fb={is_fb})")

print(f"  Strategy issues found: {len(strat_issues)}")
for iss in strat_issues:
    print(f"  [ISSUE] {iss}")

print("\n=== 5. PRERENDERED HTML CHECK ===")
if HTML_PATH.is_file():
    html = HTML_PATH.read_text(encoding="utf-8")
    print(f"  HTML size: {len(html):,} bytes")
    print(f"  Contains NaN: {'NaN' in html}")
    meth_pos = html.find('id="methodology"')
    strat_pos = html.find('id="strategies"')
    footer_pos = html.find("<footer")
    print(f"  Section order: methodology={meth_pos}, strategies={strat_pos}, footer={footer_pos} (valid={0 < meth_pos < strat_pos < footer_pos})")
else:
    print("  [WARN] Missing prerendered HTML")
