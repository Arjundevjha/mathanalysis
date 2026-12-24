#!/usr/bin/env python3
"""
H2 Mathematics (9758) PDF Extraction & Analytics Pipeline.
Reads all downloaded JC prelim and GCE A-Level PDFs from papers/manifest.json,
extracts text per paper (P1, P2), segments questions, classifies them across
the 18 official H2 Mathematics syllabus topics (Pure Mathematics + Probability & Statistics),
computes difficulty & closeness metrics separately for Paper 1 and Paper 2,
and outputs web/src/data/analytics.json.
"""
import concurrent.futures
import json
import math
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path

import fitz  # PyMuPDF

BASE_DIR = Path("/Users/abc/Desktop/Study & School/H2_Math")
PAPERS_DIR = BASE_DIR / "papers"
MANIFEST_PATH = PAPERS_DIR / "manifest.json"
OUT_JSON = BASE_DIR / "web" / "src" / "data" / "analytics.json"

SCHOOL_NAMES = {
    "A-Level": "GCE A-Level (SEAB / Cambridge)",
    "ACJC": "Anglo-Chinese Junior College",
    "ASRJC": "Anderson Serangoon Junior College",
    "CJC": "Catholic Junior College",
    "DHS": "Dunman High School",
    "EJC": "Eunoia Junior College",
    "HCI": "Hwa Chong Institution",
    "JPJC": "Jurong Pioneer Junior College",
    "MI": "Millennia Institute",
    "NJC": "National Junior College",
    "NYJC": "Nanyang Junior College",
    "RI": "Raffles Institution",
    "RVHS": "River Valley High School",
    "SAJC": "St. Andrew's Junior College",
    "TJC": "Temasek Junior College",
    "TMJC": "Tampines Meridian Junior College",
    "VJC": "Victoria Junior College",
    "YIJC": "Yishun Innova Junior College",
}

SCHOOL_ORDER = [
    "A-Level",
    "RI", "HCI", "NYJC", "VJC", "EJC", "NJC", "DHS", "RVHS",
    "TJC", "ACJC", "SAJC", "ASRJC", "CJC", "TMJC", "JPJC", "YIJC", "MI",
]

THEMES = [
    {"id": "functions", "name": "Functions, Graphs & Inequalities", "color": "#BE5A33"},
    {"id": "algebra_geom", "name": "Series, Vectors & Complex", "color": "#B08A2E"},
    {"id": "calculus", "name": "Calculus & Differential Equations", "color": "#1F7A9E"},
    {"id": "probability", "name": "Combinatorics & Probability", "color": "#5C8534"},
    {"id": "distributions", "name": "Random Variables & Distributions", "color": "#44568C"},
    {"id": "inference", "name": "Sampling, Hypothesis & Regression", "color": "#8A5BA6"},
]

TOPICS = [
    {"id": 1, "code": "T01", "name": "Functions", "theme": "functions", "color": "#D97B54"},
    {"id": 2, "code": "T02", "name": "Graphs & Transformations", "theme": "functions", "color": "#BE5A33"},
    {"id": 3, "code": "T03", "name": "Equations & Inequalities", "theme": "functions", "color": "#964222"},
    {"id": 4, "code": "T04", "name": "Sequences & Series", "theme": "algebra_geom", "color": "#C99F38"},
    {"id": 5, "code": "T05", "name": "Vectors (Dot & Cross)", "theme": "algebra_geom", "color": "#B08A2E"},
    {"id": 6, "code": "T06", "name": "3D Vector Geometry", "theme": "algebra_geom", "color": "#947221"},
    {"id": 7, "code": "T07", "name": "Complex Numbers", "theme": "algebra_geom", "color": "#785B16"},
    {"id": 8, "code": "T08", "name": "Differentiation & Applications", "theme": "calculus", "color": "#3494BA"},
    {"id": 9, "code": "T09", "name": "Maclaurin Series", "theme": "calculus", "color": "#2682A8"},
    {"id": 10, "code": "T10", "name": "Integration Techniques", "theme": "calculus", "color": "#1F7A9E"},
    {"id": 11, "code": "T11", "name": "Definite Integrals & Volumes", "theme": "calculus", "color": "#166280"},
    {"id": 12, "code": "T12", "name": "Differential Equations", "theme": "calculus", "color": "#0E4B63"},
    {"id": 13, "code": "T13", "name": "Permutations & Combinations", "theme": "probability", "color": "#74A146"},
    {"id": 14, "code": "T14", "name": "Probability", "theme": "probability", "color": "#4E732A"},
    {"id": 15, "code": "T15", "name": "Discrete RVs & Binomial", "theme": "distributions", "color": "#5E71AB"},
    {"id": 16, "code": "T16", "name": "Normal Distribution", "theme": "distributions", "color": "#394A7D"},
    {"id": 17, "code": "T17", "name": "Sampling & Hypothesis Testing", "theme": "inference", "color": "#A372C2"},
    {"id": 18, "code": "T18", "name": "Correlation & Regression", "theme": "inference", "color": "#734691"},
]

TOPIC_BY_ID = {t["id"]: t for t in TOPICS}

# Weighted regex lexicon grounded in SEAB H2 Mathematics 9758 syllabus
TOPIC_PATTERNS = {
    1: [
        (r"\bcomposite\s+function\b|\binverse\s+function\b|\bf\s*[-−]1\s*\(x\)\b|\bself[- ]inverse\b", 6),
        (r"\bone[- ]to[- ]one\b|\bhorizontal\s+line\s+test\b|\bdomain\s+of\s+(?:f|g|fg|gf)\b|\brange\s+of\s+(?:f|g|fg|gf)\b", 6),
        (r"\b(?:fg|gf)\(x\)\b|\bexistence\s+of\s+(?:the\s+)?(?:inverse|composite)\b|\blargest\s+value\s+of\s+[a-z]\s+for\s+which\s+f[-−]?1\b", 6),
        (r"\b(?:domain|range)\b.*\bf\(x\)\b|\breflection\s+in\s+the\s+line\s+y\s*=\s*x\b", 5),
    ],
    2: [
        (r"\boblique\s+asymptote\b|\bvertical\s+asymptote\b|\bhorizontal\s+asymptote\b|\basymptote(?:s)?\b", 6),
        (r"\bsequence\s+of\s+transformations?\b|\bscaling\s+parallel\s+to\b|\btranslation\s+of\b|\breflection\s+in\s+the\b", 6),
        (r"\by\s*=\s*1\s*/\s*f\(x\)\b|\by\s*=\s*\|f\(x\)\|\b|\by\s*=\s*f\(\|x\|\)\b|\by\s*=\s*f'\(x\)\b", 6),
        (r"\bhyperbola\b|\bellipse\b|\bconic\b|\baxial\s+intercepts?\b|\bturning\s+point(?:s)?\b.*\bsketch\b", 5),
        (r"\bparametric\s+equations?\b.*\b(?:sketch|curve|cartesian)\b|\bsketch\s+the\s+(?:graph|curve)\s+of\b", 5),
    ],
    3: [
        (r"\bsystem\s+of\s+linear\s+equations?\b|\bsimultaneous\s+(?:linear\s+)?equations?\b", 6),
        (r"\bsolve\s+the\s+inequalit(?:y|ies)\b|\bhence\s+solve\s+the\s+inequality\b|\bwithout\s+using\s+a\s+calculator\b.*\binequality\b", 6),
        (r"\bmodulus\s+inequality\b|\b\|[a-z0-9\s\+\-−]+\|\s*[<>≤≥]\b|\bcritical\s+values?\b.*\binequality\b", 6),
        (r"\bgraphical\s+method\b.*\binequality\b|\brange\s+of\s+values\s+of\s+x\s+for\s+which\b", 5),
    ],
    4: [
        (r"\barithmetic\s+(?:progression|series|sequence)\b|\bgeometric\s+(?:progression|series|sequence)\b|\bcommon\s+(?:difference|ratio)\b", 6),
        (r"\bsum\s+to\s+infinity\b|\bconverg(?:es|ent|ence)\s+(?:series|sequence)\b|\bmethod\s+of\s+differences\b|\btelescoping\b", 6),
        (r"\brecurrence\s+relation\b|\bu\s*n\+1\b|\bs\s*n\s*=\b|\bsigma\s+notation\b|[∑Σ]", 6),
        (r"\bnth\s+term\b|\bfirst\s+n\s+terms\b|\b(?:ap|gp)\b.*\b(?:term|sum)\b|\bcompound\s+interest\b|\brepayment\b|\binstall?ment\b", 5),
    ],
    5: [
        (r"\bratio\s+theorem\b|\bposition\s+vector(?:s)?\b|\bunit\s+vector\b|\bcollinear\b", 6),
        (r"\bscalar\s+product\b|\bdot\s+product\b|\bvector\s+product\b|\bcross\s+product\b", 6),
        (r"\blength\s+of\s+projection\b|\barea\s+of\s+(?:triangle|parallelogram)\b.*\bvector\b|\bperpendicular\s+vectors?\b", 6),
        (r"\ba\s*[·\.]\s*b\b|\ba\s*[×x]\s*b\b|\bangle\s+between\s+(?:the\s+)?(?:two\s+)?vectors?\b", 5),
    ],
    6: [
        (r"\bfoot\s+of\s+(?:the\s+)?perpendicular\b|\bshortest\s+distance\s+from\b|\bpoint\s+of\s+reflection\b", 6),
        (r"\bcartesian\s+equation\s+of\s+(?:the\s+)?plane\b|\bvector\s+equation\s+of\s+(?:the\s+)?(?:line|plane)\b|\bnormal\s+vector\b", 6),
        (r"\bskew\s+lines?\b|\bcoplanar\b|\bline\s+of\s+intersection\b|\bacute\s+angle\s+between\s+(?:the\s+)?(?:line|plane|two\s+planes)\b", 6),
        (r"\bplane\s+[πp]\d?\b|\bline\s+l\d?\b.*\bplane\b|\blies\s+on\s+the\s+plane\b|\bparallel\s+to\s+the\s+plane\b", 6),
    ],
    7: [
        (r"\bcomplex\s+number(?:s)?\b|\bargand\s+diagram\b|\bcomplex\s+conjugate\b|\bconjugate\s+roots?\b", 6),
        (r"\bexponential\s+form\b|\bpolar\s+form\b|\bcartesian\s+form\b.*\b(?:complex|z)\b|\bde\s+moivre\b", 6),
        (r"\b(?:modulus|argument)\s+of\s+(?:z|w)\b|\barg\s*\([zw]\)|\breal\s+coefficients?\b.*\broot\b|\broot(?:s)?\s+of\s+unity\b", 6),
        (r"\b(?:re|im)\s*\([zw]\)|\bz\*\b|\bprincipal\s+argument\b|\bi\s*=\s*√|\b[zw]\s*=\s*r\s*e\s*i", 5),
    ],
    8: [
        (r"\bimplicit\s+differentiation\b|\bparametric\s+differentiation\b|\bconnected\s+rates?\s+of\s+change\b|\brate\s+of\s+(?:change|increase|decrease)\b", 6),
        (r"\bequation\s+of\s+(?:the\s+)?(?:tangent|normal)\b|\bstationary\s+point(?:s)?\b|\bpoint\s+of\s+inflexion\b|\bmaximum\s+(?:volume|area|surface\s+area|value)\b|\bminimum\s+(?:cost|area|surface\s+area|length)\b", 6),
        (r"\bdy\s*/\s*dx\b|\bd2y\s*/\s*dx2\b|\bdx\s*/\s*dt\b|\bdy\s*/\s*dt\b|\bf'\(x\)\b|\bf''\(x\)\b", 5),
        (r"\bstrictly\s+(?:increasing|decreasing)\b|\bconcave\s+(?:upwards?|downwards?)\b|\bfirst\s+derivative\b|\bsecond\s+derivative\b", 5),
    ],
    9: [
        (r"\bmaclaurin\s+(?:series|expansion)\b|\bseries\s+expansion\b|\bup\s+to\s+and\s+including\s+the\s+term\s+in\s+x\b", 6),
        (r"\bsmall[- ]angle\s+approximation\b|\bsufficiently\s+small\b.*\bx\b|\bstandard\s+series\b|\bmf2[67]\b", 6),
        (r"\bbinomial\s+expansion\b.*\bx\s*[234]\b|\bascending\s+powers\s+of\s+x\b", 5),
    ],
    10: [
        (r"\bintegration\s+by\s+parts\b|\busing\s+the\s+substitution\b|\buse\s+the\s+substitution\b|\bpartial\s+fractions?\b", 6),
        (r"\bindefinite\s+integral\b|\bfind\s+∫|\bevaluate\s+∫|\bantiderivative\b|\bcompleting\s+the\s+square\b.*\bintegrat", 6),
        (r"\bintegrate\b|\b∫\b.*\bd[xutθ]\b", 4),
    ],
    11: [
        (r"\bvolume\s+of\s+(?:revolution|the\s+solid\s+formed)\b|\brotated\s+(?:through\s+)?2π\b|\brotated\s+completely\s+about\s+the\s+[xy][- ]axis\b", 6),
        (r"\barea\s+of\s+(?:the\s+)?(?:shaded\s+)?region\b|\bbounded\s+by\s+the\s+curve\b|\bexact\s+area\b|\bexact\s+volume\b", 6),
        (r"\bdefinite\s+integral\b|\bparametric\b.*\barea\b|\btrapezium\b.*\barea\b", 5),
    ],
    12: [
        (r"\bdifferential\s+equation(?:s)?\b|\bgeneral\s+solution\b|\bparticular\s+solution\b|\bfamily\s+of\s+solution\s+curves\b", 6),
        (r"\bseparat(?:ing|e)\s+variables\b|\bvariable\s+separable\b|\bsubstituting\s+y\s*=\b|\bd[yvhnp]\s*/\s*dt\s*=\b|\bproportional\s+to\b.*\brate\b", 6),
        (r"\blong[- ]term\s+behaviour\b|\bt\s*→\s*∞\b|\bsteady\s+state\b|\bnewton'?s\s+law\s+of\s+cooling\b|\blogistic\b", 5),
    ],
    13: [
        (r"\bnumber\s+of\s+(?:ways|arrangements|selections|combinations|permutations)\b", 6),
        (r"\bround\s+table\b|\bcircular\s+(?:table|arrangement)\b|\bseated\s+in\s+a\s+(?:row|circle)\b|\bstanding\s+in\s+a\s+row\b", 6),
        (r"\bno\s+two\s+\w+\s+are\s+(?:adjacent|next\s+to|together)\b|\bseparated\b.*\bways\b|\bcommittee\b|\bteam\s+of\b|\bletters?\s+of\s+the\s+word\b", 6),
        (r"\b\d+\s*!\b|\bn\s*[CP]\s*r\b|\bidentical\s+(?:objects|letters|balls)\b", 5),
    ],
    14: [
        (r"\bconditional\s+probability\b|\bmutually\s+exclusive\b|\bindependent\s+events?\b|\bvenn\s+diagram\b|\btree\s+diagram\b", 6),
        (r"\bp\s*\(\s*[a-z]\s*\|\s*[a-z]\s*\)|\bp\s*\(\s*[a-z]\s*[∩∪]\s*[a-z]\s*\)|\bp\s*\(\s*[a-z]'\s*\)", 6),
        (r"\bgiven\s+that\b.*\bprobability\b|\bwithout\s+replacement\b|\bwith\s+replacement\b|\bprobability\s+that\b", 5),
    ],
    15: [
        (r"\bbinomial\s+distribution\b|\b[xXyY]\s*~\s*B\s*\(|\bbinomial\s+model\b|\bassumptions?\s+for\s+.*binomial\b", 6),
        (r"\bdiscrete\s+random\s+variable\b|\bprobability\s+distribution\s+(?:table|of)\b|\bexpectation\b|\bexpected\s+value\b|\bmode\s+of\b", 6),
        (r"\be\s*\(\s*[xy]\s*\)|\bvar\s*\(\s*[xy]\s*\)|\bstandard\s+deviation\s+of\s+[xy]\b|\bgeometric\s+distribution\b", 6),
        (r"\bp\s*\(\s*[xy]\s*[=≤≥<>]\s*\d+\s*\)|\bconstant\s+probability\s+of\s+success\b|\bindependent\s+trials?\b", 5),
    ],
    16: [
        (r"\bnormal\s+distribution\b|\bnormally\s+distributed\b|\b[xXyY]\s*~\s*N\s*\(|\bstandard\s+normal\b", 6),
        (r"\binvnorm\b|\bnormalcdf\b|\bz[- ]score\b|\bstandardis(?:e|ed|ation)\b|\bsymmetry\s+of\s+the\s+normal\b", 6),
        (r"\blinear\s+combination\b.*\bnormal\b|\bmean\s+\d+.*standard\s+deviation\s+\d+\b|\bvariance\s+\d+\b.*\bnormal\b", 5),
    ],
    17: [
        (r"\bhypothesis\s+test(?:ing)?\b|\bnull\s+hypothesis\b|\balternative\s+hypothesis\b|\bsignificance\s+level\b|\bp[- ]value\b", 6),
        (r"\bcentral\s+limit\s+theorem\b|\bunbiased\s+estimate\b|\bsample\s+mean\b|\btest\s+statistic\b|\bcritical\s+region\b", 6),
        (r"\b(?:1|2|5|10)%\s+level\s+of\s+significance\b|\b(?:one|two)[- ]tailed\s+test\b|\breject\s+h\s*0\b|\bdo\s+not\s+reject\s+h\s*0\b", 6),
        (r"\bh\s*0\s*:|\bh\s*1\s*:|\brandom\s+sample\s+of\s+\d+\b|\bclaim\s+that\s+the\s+mean\b", 5),
    ],
    18: [
        (r"\bproduct[- ]moment\s+correlation\s+coefficient\b|\bcorrelation\s+coefficient\b|\bscatter\s+diagram\b", 6),
        (r"\bregression\s+line\b|\bleast\s+squares\b|\bline\s+of\s+best\s+fit\b|\by\s+on\s+x\b|\bx\s+on\s+y\b", 6),
        (r"\blinearis(?:e|ation|ing)\b|\breliab(?:le|ility)\s+of\s+the\s+estimate\b|\bextrapolation\b|\binterpolation\b", 6),
        (r"\br\s*=\s*[\-−]?0\.\d+|\bcurvilinear\b|\bstrong\s+(?:positive|negative)\s+linear\s+correlation\b", 5),
    ],
}

COMPILED_TOPIC_PATTERNS = {
    tid: [(re.compile(pat, re.IGNORECASE), w) for pat, w in pats]
    for tid, pats in TOPIC_PATTERNS.items()
}

HIGHER_ORDER_PATTERNS = [
    re.compile(p, re.IGNORECASE) for p in [
        r"\bshow\s+that\b",
        r"\bprove\s+that\b",
        r"\bdeduce\b",
        r"\bderive\b",
        r"\bexplain\s+why\b",
        r"\bstate\s+and\s+explain\b",
        r"\bsuggest\s+(?:why|how|one|two|a\s+reason)\b",
        r"\bhence\b",
        r"\bsketch\b",
        r"\bjustify\b",
        r"\bcomment\s+on\b",
        r"\binterpret\b",
        r"\bwithout\s+using\s+a\s+calculator\b",
        r"\bexact\s+(?:value|form|answer|area|volume)\b",
        r"\bin\s+context\b",
    ]
]

SYMBOLIC_PATTERNS = [
    re.compile(p, re.IGNORECASE) for p in [
        r"\b(?:sin|cos|tan|sec|cosec|cot|ln|lg|exp|arcsin|arctan)\b",
        r"\b(?:dy/dx|d2y/dx2|∫|∑|Σ|π|θ|λ|μ|σ|∞|≤|≥|≠|∈|ℝ)\b",
        r"\b(?:exact|prove|show\s+that|modulus|argument|asymptote|parametric)\b",
        r"\b(?:P\(|E\(|Var\(|B\(|N\()\b",
    ]
]

PAPER_HEADER_RE = [
    ("P1", re.compile(r"(?:^|\n)\s*(?:H2\s+Math(?:ematics)?[^\n]{0,40})?(?:paper\s*1\b|9758\s*/\s*0?1\b)[^\n]{0,60}", re.IGNORECASE)),
    ("P2", re.compile(r"(?:^|\n)\s*(?:H2\s+Math(?:ematics)?[^\n]{0,40})?(?:paper\s*2\b|9758\s*/\s*0?2\b)[^\n]{0,60}", re.IGNORECASE)),
]


def is_boilerplate_page(page_text: str, page_idx: int) -> bool:
    low = page_text.lower()
    if "list of formulae" in low and ("mf26" in low or "mf27" in low or "pure mathematics" in low):
        return True
    if page_idx <= 1 and (
        "read these instructions first" in low
        or "candidates answer on" in low
        or "answer all the questions" in low and "(a)" not in low and "(i)" not in low and len(page_text.strip()) < 1500
        or ("this document consists of" in low and "printed pages" in low and "(a)" not in low and "(i)" not in low)
    ):
        return True
    if "blank page" in low and len(page_text.strip()) < 250:
        return True
    return False


def strip_page_noise(page_text: str) -> str:
    lines = page_text.splitlines()
    out = []
    for ln in lines:
        s = ln.strip()
        if not s:
            continue
        low = s.lower()
        if any(
            skip in low
            for skip in [
                "do not write in this",
                "turn over",
                "blank page",
                "for examiner's use",
                "candidates answer on",
                "read these instructions first",
                "copyright",
                "this document consists of",
                "list of formulae (mf",
            ]
        ):
            continue
        out.append(s)
    if len(out) >= 2 and re.fullmatch(r"\d{1,2}", out[0]):
        nxt = out[1].lower()
        if not (nxt.startswith("(a)") or nxt.startswith("(i)") or nxt.startswith("section")):
            out = out[1:]
    if len(out) >= 2 and re.fullmatch(r"\d{1,2}", out[-1]):
        out = out[:-1]
    return "\n".join(out)


def extract_pdf_pages(pdf_path: Path):
    pages = []
    try:
        doc = fitz.open(str(pdf_path))
        for page in doc:
            pages.append(page.get_text("text") or "")
        doc.close()
    except Exception:
        return []
    return pages


def split_combined_pages(pages, declared_paper: str):
    if declared_paper in ("P1", "P2"):
        cleaned_pages = [
            strip_page_noise(p) for idx, p in enumerate(pages)
            if not is_boilerplate_page(p, idx)
        ]
        return {declared_paper: "\n".join(cleaned_pages)}

    cleaned_pages = [
        strip_page_noise(p) for idx, p in enumerate(pages)
        if not is_boilerplate_page(p, idx)
    ]
    full_text = "\n".join(cleaned_pages)
    if not full_text.strip():
        return {}

    anchors = {}
    search_from = 0
    for pcode, rx in PAPER_HEADER_RE:
        for m in rx.finditer(full_text, search_from):
            line = m.group(0).strip()
            if len(line) > 85:
                continue
            if re.search(r"\b(?:from|in|see|refer\s+to|of)\s+paper\s*[12]\b", line, re.IGNORECASE):
                continue
            anchors[pcode] = m.start()
            search_from = m.end()
            break

    if len(anchors) == 2:
        ordered = sorted(anchors.items(), key=lambda kv: kv[1])
        result = {}
        for i, (pcode, start) in enumerate(ordered):
            end = ordered[i + 1][1] if i + 1 < len(ordered) else len(full_text)
            chunk = full_text[start:end].strip()
            if len(chunk) >= 250:
                result[pcode] = chunk
        if result:
            return result

    if len(anchors) == 1:
        only_pcode = next(iter(anchors))
        return {only_pcode: full_text}

    # Check if text has Section B: Probability and Statistics -> Paper 2
    if re.search(r"section\s+b\s*[:\-–]?\s*probability\s+and\s+statistics", full_text, re.IGNORECASE):
        return {"P2": full_text}

    n = len(cleaned_pages)
    if declared_paper == "P1-2" and n >= 4:
        mid = n // 2
        return {"P1": "\n".join(cleaned_pages[:mid]), "P2": "\n".join(cleaned_pages[mid:])}
    return {"P1": full_text}


def segment_questions(text: str, paper: str):
    cleaned = text.strip()
    if len(cleaned) < 250:
        return []

    max_q = 13
    q_re = re.compile(
        r"(?:^|\n)[ \t]*(?:"
        r"(?:Question[ \t]+|Q[ \t]*)(\d{1,2})(?=[ \t]*[\.\)\(a\n]|[ \t]+[A-Za-z])"
        r"|(\d{1,2})(?:"
        r"[ \t]*[\.\)]\s+(?=[A-Z][a-z]+|A[ \t]+[a-z]|\(a\)|\(i\))"
        r"|[ \t]*(?:\(a\)|\(i\))"
        r"|[ \t]+(?=[A-Z][a-z]+|A[ \t]+[a-z])"
        r"|(?=\n+[ \t]*(?:\(a\)|\(i\)|[A-Z][a-z]+|A[ \t]+[a-z]))"
        r")"
        r")"
    )

    matches = []
    for m in q_re.finditer(cleaned):
        qnum = int(next(g for g in m.groups() if g is not None))
        if 1 <= qnum <= max_q:
            matches.append((qnum, m.start()))

    best_seq = []
    best_score = -1.0
    start_indices = [idx for idx, (qnum, _) in enumerate(matches) if qnum <= 2]
    if not start_indices and matches:
        start_indices = [0]

    min_avg_len = 220
    max_gap = 12000

    for s_idx in start_indices[:20]:
        seq = []
        expected = matches[s_idx][0]
        for qnum, pos in matches[s_idx:]:
            if seq and (pos - seq[-1][1]) > max_gap:
                break
            if expected <= qnum <= min(expected + 3, max_q):
                if seq and (pos - seq[-1][1]) < 110:
                    continue
                seq.append((qnum, pos))
                expected = qnum + 1
        if not seq:
            continue
        span_len = (seq[-1][1] - seq[0][1]) + min(1500, len(cleaned) - seq[-1][1])
        avg_len = span_len / len(seq)
        len_factor = min(1.35, avg_len / min_avg_len) if avg_len >= min_avg_len else 0.4
        quality = len(seq) * len_factor
        if quality > best_score:
            best_score = quality
            best_seq = seq

    questions = []
    if len(best_seq) >= 5:
        last_start = best_seq[-1][1]
        tail_end = len(cleaned)
        end_marker_re = re.compile(
            r"(?:^|\n)[ \t]*(?:End\s+of\s+Paper|Mark\s+Scheme|Suggested\s+Solutions?|Answer\s+Key|Worked\s+Solutions?|Solutions?\s+to\s+Paper)\b",
            re.IGNORECASE,
        )
        m_end = end_marker_re.search(cleaned, last_start + 300)
        if m_end:
            tail_end = min(tail_end, m_end.start())
        for qnum, pos in matches:
            if pos >= last_start + 300 and qnum <= 2:
                tail_end = min(tail_end, pos)
                break

        for i, (num, start) in enumerate(best_seq):
            end = best_seq[i + 1][1] if i + 1 < len(best_seq) else tail_end
            chunk = cleaned[start:end].strip()
            if len(chunk) >= 90:
                questions.append({"num": num, "text": chunk})
    else:
        target_n = 11
        chunk_len = max(250, len(cleaned) // target_n)
        for i in range(0, len(cleaned), chunk_len):
            chunk = cleaned[i : i + chunk_len].strip()
            if len(chunk) >= 80:
                questions.append({"num": len(questions) + 1, "text": chunk})

    return questions


def classify_question(q_text: str, paper: str = "P1"):
    scores = {}
    for tid, pats in COMPILED_TOPIC_PATTERNS.items():
        # In Paper 1 (Pure Math only), suppress Stats topics (13..18) unless overwhelmingly explicit
        if paper == "P1" and tid >= 13:
            continue
        s = 0
        for rx, weight in pats:
            hits = len(rx.findall(q_text))
            if hits:
                s += weight * min(hits, 3)
        if s > 0:
            scores[tid] = s

    if not scores:
        return None, []

    ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
    primary_id, primary_score = ranked[0]
    if primary_score < 4:
        return None, []

    secondaries = [
        tid for tid, sc in ranked[1:4]
        if sc >= 4 and sc >= primary_score * 0.45
    ]
    return primary_id, secondaries


def extract_question_difficulty_features(q_text: str, paper: str, is_cross_topic: bool):
    words = len(re.findall(r"[A-Za-z0-9]+", q_text))
    higher_hits = sum(1 for rx in HIGHER_ORDER_PATTERNS if rx.search(q_text))
    sym_hits = sum(1 for rx in SYMBOLIC_PATTERNS if rx.search(q_text))
    subparts = len(re.findall(r"\([a-f]\)|\((?:i|ii|iii|iv)\)", q_text))
    marks = sum(int(m) for m in re.findall(r"\[(\d{1,2})\]", q_text))
    return {
        "words": min(words, 600),
        "higher_hits": min(higher_hits, 8),
        "sym_hits": min(sym_hits, 8),
        "subparts": min(subparts, 15),
        "marks": min(marks, 25),
        "cross_topic": 1.0 if is_cross_topic else 0.0,
    }


def process_manifest_item(item):
    pdf_path = PAPERS_DIR / item["rel_path"]
    if not pdf_path.exists():
        return None
    pages = extract_pdf_pages(pdf_path)
    total_chars = sum(len(p.strip()) for p in pages)
    if total_chars < 250:
        return {"item": item, "readable": False, "chars": total_chars, "splits": {}}
    splits = split_combined_pages(pages, item["paper"])
    return {"item": item, "readable": True, "chars": total_chars, "splits": splits}


def cosine_sim(v1, v2):
    num = sum(a * b for a, b in zip(v1, v2))
    d1 = math.sqrt(sum(a * a for a in v1))
    d2 = math.sqrt(sum(b * b for b in v2))
    return 0.0 if (d1 == 0 or d2 == 0) else num / (d1 * d2)


def jensen_shannon_sim(p, q):
    sp, sq = sum(p), sum(q)
    if sp == 0 or sq == 0:
        return 0.0
    pn = [x / sp for x in p]
    qn = [x / sq for x in q]
    m = [0.5 * (a + b) for a, b in zip(pn, qn)]
    js = 0.0
    for a, b, c in zip(pn, qn, m):
        if a > 0 and c > 0:
            js += 0.5 * a * math.log2(a / c)
        if b > 0 and c > 0:
            js += 0.5 * b * math.log2(b / c)
    return max(0.0, min(1.0, 1.0 - math.sqrt(max(0.0, js))))


def classical_mds_2d(sim_matrix):
    n = len(sim_matrix)
    if n == 0:
        return []
    d2 = [[(1.0 - sim_matrix[i][j]) ** 2 for j in range(n)] for i in range(n)]
    row_means = [sum(row) / n for row in d2]
    total_mean = sum(row_means) / n
    B = [
        [-0.5 * (d2[i][j] - row_means[i] - row_means[j] + total_mean) for j in range(n)]
        for i in range(n)
    ]

    def mat_vec(M, v):
        return [sum(M[i][j] * v[j] for j in range(n)) for i in range(n)]

    def power_iter(M, seed_offset=1):
        v = [math.sin((i + 1) * 1.7 + seed_offset) + 0.1 for i in range(n)]
        for _ in range(80):
            w = mat_vec(M, v)
            norm = math.sqrt(sum(x * x for x in w))
            if norm < 1e-12:
                return 0.0, [0.0] * n
            v = [x / norm for x in w]
        w = mat_vec(M, v)
        eig = sum(v[i] * w[i] for i in range(n))
        return max(0.0, eig), v

    eig1, v1 = power_iter(B, 1)
    B2 = [[B[i][j] - eig1 * v1[i] * v1[j] for j in range(n)] for i in range(n)]
    eig2, v2 = power_iter(B2, 3)

    s1, s2 = math.sqrt(eig1), math.sqrt(eig2)
    coords = [(v1[i] * s1, v2[i] * s2) for i in range(n)]
    max_x = max((abs(c[0]) for c in coords), default=1.0) or 1.0
    max_y = max((abs(c[1]) for c in coords), default=1.0) or 1.0
    return [(round(c[0] / max_x, 4), round(c[1] / max_y, 4)) for c in coords]


def main():
    with open(MANIFEST_PATH) as f:
        manifest = json.load(f)

    ok_items = [m for m in manifest if m.get("status") == "ok"]
    print(f"Processing {len(ok_items)} downloaded PDFs...")

    extracted = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        for res in ex.map(process_manifest_item, ok_items):
            if res is not None:
                extracted.append(res)

    readable_count = sum(1 for r in extracted if r["readable"])
    print(f"Readable text PDFs: {readable_count}/{len(extracted)}")

    KIND_PRIORITY = {"QP": 5, "QP_Ans": 4, "Ans": 3, "Ans_RI": 2}
    slots = defaultdict(list)
    for r in extracted:
        if not r["readable"]:
            continue
        it = r["item"]
        for pcode, txt in r["splits"].items():
            if pcode not in ("P1", "P2"):
                continue
            if len(txt.strip()) < 250:
                continue
            slots[(it["school"], it["year"], pcode)].append(
                {
                    "priority": KIND_PRIORITY.get(it["kind"], 1),
                    "chars": len(txt),
                    "kind": it["kind"],
                    "rel_path": it["rel_path"],
                    "title": it["title"],
                    "text": txt,
                }
            )

    def analyze_text_chunk(txt: str, paper: str):
        questions = segment_questions(txt, paper)
        topic_counts = Counter()
        multi_topic_counts = Counter()
        feat_rows = []
        samples = []
        for q in questions:
            primary, secondaries = classify_question(q["text"], paper)
            if primary is None:
                continue
            topic_counts[primary] += 1
            multi_topic_counts[primary] += 1
            for s in secondaries:
                multi_topic_counts[s] += 1
            feats = extract_question_difficulty_features(
                q["text"], paper, is_cross_topic=len(secondaries) > 0
            )
            feat_rows.append(feats)
            if len(samples) < 3:
                snippet = re.sub(r"\s+", " ", q["text"])[:180].strip()
                samples.append(
                    {
                        "num": q["num"],
                        "topic_id": primary,
                        "topic_name": TOPIC_BY_ID[primary]["name"],
                        "cross_topics": [TOPIC_BY_ID[s]["name"] for s in secondaries],
                        "snippet": snippet,
                    }
                )
        if not feat_rows:
            return None
        n_q = len(feat_rows)
        return {
            "question_count": n_q,
            "topic_counts": dict(topic_counts),
            "multi_topic_counts": dict(multi_topic_counts),
            "raw_features": {
                "words": sum(r["words"] for r in feat_rows) / n_q,
                "higher_hits": sum(r["higher_hits"] for r in feat_rows) / n_q,
                "sym_hits": sum(r["sym_hits"] for r in feat_rows) / n_q,
                "subparts": sum(r["subparts"] for r in feat_rows) / n_q,
                "cross_topic": sum(r["cross_topic"] for r in feat_rows) / n_q,
            },
            "samples": samples,
        }

    def looks_like_ans_key(txt: str) -> bool:
        head = txt[:4000]
        ms_hits = len(
            re.findall(
                r"\b(?:[MBAC][12]|ECF|OWTTE|Mark\s+scheme|Examiners['’]\s+Report|Suggested\s+Solutions?|Solutions?)\b",
                head,
            )
        )
        return ms_hits >= 4

    paired_deltas = {p: defaultdict(list) for p in ("P1", "P2")}
    paper_records = []
    total_questions = 0

    for (school, year, paper), candidates in sorted(slots.items()):
        analyzed = []
        for cand in candidates:
            c_res = analyze_text_chunk(cand["text"], paper)
            if c_res is not None:
                analyzed.append((cand, c_res))
        if not analyzed:
            continue

        min_healthy_q = 6

        def cand_rank(pair):
            cand, c_res = pair
            q_cnt = c_res["question_count"]
            is_qp = cand["kind"] == "QP" and not looks_like_ans_key(cand["text"])
            is_qp_ans = cand["kind"] == "QP_Ans"
            healthy = 1 if q_cnt >= min_healthy_q else 0
            tier = 3 if (is_qp and healthy) else (2 if (is_qp_ans and healthy) else (1 if healthy else 0))
            return (tier, min(q_cnt, 12), cand["priority"], cand["chars"])

        analyzed.sort(key=cand_rank, reverse=True)
        best, res = analyzed[0]

        qp_pairs = [(c, r) for c, r in analyzed if c["kind"] == "QP" and not looks_like_ans_key(c["text"])]
        ans_pairs = [(c, r) for c, r in analyzed if c["kind"].startswith("Ans")]
        if qp_pairs and ans_pairs:
            qp_res = qp_pairs[0][1]
            ans_res = ans_pairs[0][1]
            for fk in qp_res["raw_features"]:
                paired_deltas[paper][fk].append(ans_res["raw_features"][fk] - qp_res["raw_features"][fk])

        total_questions += res["question_count"]
        is_ans = best["kind"].startswith("Ans") or (
            best["kind"] == "QP" and looks_like_ans_key(best["text"])
        )
        paper_records.append(
            {
                "school": school,
                "year": year,
                "paper": paper,
                "rel_path": best["rel_path"],
                "kind": best["kind"],
                "is_ans_only": is_ans,
                "question_count": res["question_count"],
                "topic_counts": res["topic_counts"],
                "multi_topic_counts": res["multi_topic_counts"],
                "raw_features": res["raw_features"],
                "samples": res["samples"],
            }
        )

    for paper in ("P1", "P2"):
        offsets = {
            fk: statistics.mean(vals) if vals else 0.0
            for fk, vals in paired_deltas[paper].items()
        }
        print(
            f"Paired (Ans - QP) bias correction for {paper} (n={len(paired_deltas[paper].get('words', []))}): "
            + ", ".join(f"{k}={v:+.2f}" for k, v in offsets.items())
        )
        for r in paper_records:
            if r["paper"] == paper and r["is_ans_only"]:
                for fk, bias in offsets.items():
                    r["raw_features"][fk] = max(0.0, r["raw_features"][fk] - bias)

    print(f"Canonical (school, year, paper) records: {len(paper_records)}, classified questions: {total_questions}")

    for paper in ("P1", "P2"):
        recs = [r for r in paper_records if r["paper"] == paper]
        if not recs:
            continue
        feat_weights = {"higher_hits": 0.30, "cross_topic": 0.25, "sym_hits": 0.20, "subparts": 0.15, "words": 0.10}
        stats = {}
        for k in feat_weights:
            vals = [r["raw_features"][k] for r in recs]
            stats[k] = (statistics.mean(vals), statistics.pstdev(vals) or 1.0)

        raw_z = []
        for r in recs:
            z = sum(w * ((r["raw_features"][k] - stats[k][0]) / stats[k][1]) for k, w in feat_weights.items())
            r["_z"] = z
            raw_z.append(z)

        alevel_zs = [r["_z"] for r in recs if r["school"] == "A-Level"]
        anchor_z = statistics.mean(alevel_zs) if alevel_zs else statistics.mean(raw_z)
        spread_z = statistics.pstdev(raw_z) or 1.0

        for r in recs:
            score = 50.0 + ((r["_z"] - anchor_z) / spread_z) * 12.0
            r["difficulty"] = round(max(18.0, min(92.0, score)), 1)

    schools_data = {}
    for sc in SCHOOL_ORDER:
        sc_recs = [r for r in paper_records if r["school"] == sc]
        sc_pdfs = [m for m in ok_items if m["school"] == sc]
        years_present = sorted({r["year"] for r in sc_recs})

        papers_obj = {}
        for pcode in ("P1", "P2"):
            precs = [r for r in sc_recs if r["paper"] == pcode]
            overall_counts = Counter()
            overall_multi = Counter()
            by_year = {}
            diff_vals = []
            diff_by_year = {}
            feat_agg = defaultdict(list)
            sample_list = []

            for r in sorted(precs, key=lambda x: x["year"]):
                yr = str(r["year"])
                for tid_k, cnt in r["topic_counts"].items():
                    overall_counts[int(tid_k)] += cnt
                for tid_k, cnt in r["multi_topic_counts"].items():
                    overall_multi[int(tid_k)] += cnt
                diff_vals.append(r["difficulty"])
                diff_by_year[yr] = r["difficulty"]
                for fk, fv in r["raw_features"].items():
                    feat_agg[fk].append(fv)

                yr_total = sum(r["topic_counts"].values()) or 1
                yr_theme_counts = Counter()
                for tid_k, cnt in r["topic_counts"].items():
                    yr_theme_counts[TOPIC_BY_ID[int(tid_k)]["theme"]] += cnt

                by_year[yr] = {
                    "year": r["year"],
                    "question_count": r["question_count"],
                    "difficulty": r["difficulty"],
                    "rel_path": r["rel_path"],
                    "topics": {str(t["id"]): r["topic_counts"].get(t["id"], 0) for t in TOPICS},
                    "themes": {th["id"]: yr_theme_counts.get(th["id"], 0) for th in THEMES},
                    "total": yr_total,
                }
                if len(sample_list) < 4:
                    for s in r["samples"][:2]:
                        sample_list.append({**s, "year": r["year"]})

            total_q = sum(overall_counts.values())
            theme_counts = Counter()
            for tid, cnt in overall_counts.items():
                theme_counts[TOPIC_BY_ID[tid]["theme"]] += cnt

            topic_vec = [overall_counts.get(t["id"], 0) for t in TOPICS]
            topic_pcts = [round((c / total_q) * 100.0, 2) if total_q else 0.0 for c in topic_vec]

            papers_obj[pcode] = {
                "paper": pcode,
                "years_covered": sorted({r["year"] for r in precs}),
                "paper_count": len(precs),
                "question_count": total_q,
                "topic_counts": {str(t["id"]): overall_counts.get(t["id"], 0) for t in TOPICS},
                "topic_pcts": {str(t["id"]): topic_pcts[i] for i, t in enumerate(TOPICS)},
                "multi_topic_counts": {str(t["id"]): overall_multi.get(t["id"], 0) for t in TOPICS},
                "theme_counts": {th["id"]: theme_counts.get(th["id"], 0) for th in THEMES},
                "theme_pcts": {
                    th["id"]: round((theme_counts.get(th["id"], 0) / total_q) * 100.0, 2) if total_q else 0.0
                    for th in THEMES
                },
                "by_year": by_year,
                "difficulty": {
                    "mean": round(statistics.mean(diff_vals), 1) if diff_vals else None,
                    "min": round(min(diff_vals), 1) if diff_vals else None,
                    "max": round(max(diff_vals), 1) if diff_vals else None,
                    "by_year": diff_by_year,
                    "features": {fk: round(statistics.mean(fv), 2) for fk, fv in feat_agg.items()},
                },
                "samples": sample_list[:4],
                "_vec": topic_vec,
            }

        schools_data[sc] = {
            "code": sc,
            "name": SCHOOL_NAMES[sc],
            "is_alevel": sc == "A-Level",
            "pdf_count": len(sc_pdfs),
            "years_covered": years_present,
            "total_questions": sum(papers_obj[p]["question_count"] for p in ("P1", "P2")),
            "papers": papers_obj,
        }

    closeness_by_paper = {}
    for pcode in ("P1", "P2"):
        active_schools = [sc for sc in SCHOOL_ORDER if schools_data[sc]["papers"][pcode]["question_count"] > 0]
        alevel_vec = schools_data["A-Level"]["papers"][pcode]["_vec"]
        alevel_diff = schools_data["A-Level"]["papers"][pcode]["difficulty"]["mean"] or 50.0

        rankings = []
        for sc in active_schools:
            pobj = schools_data[sc]["papers"][pcode]
            vec = pobj["_vec"]
            diff = pobj["difficulty"]["mean"] or 50.0
            cos_sim = cosine_sim(vec, alevel_vec) * 100.0
            js_sim = jensen_shannon_sim(vec, alevel_vec) * 100.0
            topic_sim = round(0.5 * cos_sim + 0.5 * js_sim, 1)
            diff_delta = round(diff - alevel_diff, 1)
            diff_closeness = round(100.0 * math.exp(-abs(diff_delta) / 18.0), 1)
            combined = round(0.5 * topic_sim + 0.5 * diff_closeness, 1)

            entry = {
                "school": sc,
                "name": SCHOOL_NAMES[sc],
                "is_alevel": sc == "A-Level",
                "question_count": pobj["question_count"],
                "years_count": len(pobj["years_covered"]),
                "difficulty": diff,
                "difficulty_delta": diff_delta,
                "difficulty_closeness": diff_closeness,
                "topic_similarity": topic_sim,
                "cosine_similarity": round(cos_sim, 1),
                "js_similarity": round(js_sim, 1),
                "combined_closeness": combined,
            }
            pobj["closeness_to_alevel"] = entry
            rankings.append(entry)

        n = len(active_schools)
        sim_mat = [[1.0] * n for _ in range(n)]
        for i in range(n):
            si = active_schools[i]
            vi = schools_data[si]["papers"][pcode]["_vec"]
            di = schools_data[si]["papers"][pcode]["difficulty"]["mean"] or 50.0
            for j in range(i + 1, n):
                sj = active_schools[j]
                vj = schools_data[sj]["papers"][pcode]["_vec"]
                dj = schools_data[sj]["papers"][pcode]["difficulty"]["mean"] or 50.0
                t_sim = 0.5 * cosine_sim(vi, vj) + 0.5 * jensen_shannon_sim(vi, vj)
                d_sim = math.exp(-abs(di - dj) / 18.0)
                pair_sim = round(0.6 * t_sim + 0.4 * d_sim, 4)
                sim_mat[i][j] = pair_sim
                sim_mat[j][i] = pair_sim

        mds_coords = classical_mds_2d(sim_mat)
        mds_points = []
        for idx, sc in enumerate(active_schools):
            r_entry = next(r for r in rankings if r["school"] == sc)
            peers = sorted(
                [
                    {"school": active_schools[j], "similarity": round(sim_mat[idx][j] * 100.0, 1)}
                    for j in range(n)
                    if j != idx
                ],
                key=lambda x: -x["similarity"],
            )[:3]
            mds_points.append(
                {
                    "school": sc,
                    "name": SCHOOL_NAMES[sc],
                    "is_alevel": sc == "A-Level",
                    "x": mds_coords[idx][0],
                    "y": mds_coords[idx][1],
                    "difficulty": r_entry["difficulty"],
                    "difficulty_delta": r_entry["difficulty_delta"],
                    "topic_similarity": r_entry["topic_similarity"],
                    "combined_closeness": r_entry["combined_closeness"],
                    "nearest_peers": peers,
                }
            )

        closeness_by_paper[pcode] = {
            "paper": pcode,
            "alevel_difficulty": alevel_diff,
            "schools": active_schools,
            "rankings": sorted(rankings, key=lambda x: (-x["combined_closeness"], x["school"])),
            "matrix": [[round(v * 100.0, 1) for v in row] for row in sim_mat],
            "mds_points": mds_points,
        }

    for sc in schools_data.values():
        for pcode in ("P1", "P2"):
            sc["papers"][pcode].pop("_vec", None)

    output = {
        "meta": {
            "title": "The H2 Mathematics Archive",
            "syllabus": "9758",
            "total_pdfs": len(ok_items),
            "readable_pdfs": readable_count,
            "canonical_papers": len(paper_records),
            "total_questions": total_questions,
            "jc_count": len(SCHOOL_ORDER) - 1,
            "years_jc": [2022, 2023, 2024, 2025, 2026],
            "years_alevel": [2021, 2022, 2023, 2024, 2025],
            "alevel_2026_note": (
                "Official 2026 GCE A-Level H2 Mathematics (9758) papers are copyright-restricted by SEAB/Cambridge "
                "and not yet publicly released in full; 2021–2025 A-Level solutions and 2022–2026 JC prelims "
                "(17 Singapore JCs) are indexed."
            ),
            "methodology": {
                "difficulty": (
                    "Composite difficulty index (0–100) calibrated separately per paper (Paper 1 Pure Math; "
                    "Paper 2 Pure Math + Probability & Statistics) with A-Level anchored at 50.0. Derived from "
                    "higher-order cognitive verbs (show that, prove, deduce, hence, sketch, justify, exact form, "
                    "in context), cross-topic synthesis rate, symbolic density, and structural sub-part depth."
                ),
                "closeness": (
                    "Computed separately for Paper 1 and Paper 2. Topic Closeness averages Cosine "
                    "and Jensen-Shannon similarity across the 18 syllabus topics. Difficulty Closeness uses "
                    "exp(-|Δdifficulty|/18). Overall Closeness combines both 50/50. School-to-school proximity "
                    "uses 60% topic similarity + 40% difficulty proximity projected via Classical MDS."
                ),
            },
        },
        "themes": THEMES,
        "topics": TOPICS,
        "school_order": SCHOOL_ORDER,
        "schools": schools_data,
        "closeness_by_paper": closeness_by_paper,
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_JSON, "w") as f:
        json.dump(output, f, indent=2)

    print(f"\nWrote {OUT_JSON} ({OUT_JSON.stat().st_size / 1024:.1f} KB)")
    for pcode in ("P1", "P2"):
        top3 = [r for r in closeness_by_paper[pcode]["rankings"] if not r["is_alevel"]][:3]
        hardest = sorted(
            [r for r in closeness_by_paper[pcode]["rankings"] if not r["is_alevel"]],
            key=lambda x: -x["difficulty"],
        )[:3]
        print(f"\n=== {pcode} SUMMARY ===")
        print("  Closest to A-Level:", [(r["school"], r["combined_closeness"], f"diff={r['difficulty']}") for r in top3])
        print("  Hardest JCs:       ", [(r["school"], r["difficulty"], f"Δ={r['difficulty_delta']:+.1f}") for r in hardest])


if __name__ == "__main__":
    main()
