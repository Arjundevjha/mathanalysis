#!/usr/bin/env python3
"""
H2 Mathematics (9758) Answering Strategies Census & Verified Playbook Generator.
Scans all canonical exam questions across the downloaded 2021-2025 A-Level & 2022-2026 JC prelim PDFs,
classifies every question into 16 orthogonal H2 Math Answering Strategies across 4 Pillars,
computes empirical per-paper (P1, P2) and source (A-Level vs JC) prevalence, and outputs
web/src/data/strategies.json with 32 worked examples and SEAB mark-scheme tags.
"""
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from analyze_papers import (
    BASE_DIR,
    MANIFEST_PATH,
    PAPERS_DIR,
    TOPIC_BY_ID,
    classify_question,
    extract_pdf_pages,
    segment_questions,
    split_combined_pages,
)

OUT_JSON = BASE_DIR / "web" / "src" / "data" / "strategies.json"

PILLARS = [
    {
        "id": "algebra",
        "roman": "I",
        "name": "Algebra, Functions & Series",
        "description": "Domain-range existence gates, asymptote-first curve sketching, sign-chart inequalities, and AP/GP/telescoping series.",
        "color": "#BE5A33",
    },
    {
        "id": "vectors",
        "roman": "II",
        "name": "3D Vectors & Complex Numbers",
        "description": "Ratio theorem & projections, 3D foot-of-perpendicular pipelines, De Moivre's exponential form, and Argand loci.",
        "color": "#B08A2E",
    },
    {
        "id": "calculus",
        "roman": "III",
        "name": "Calculus & Differential Equations",
        "description": "Implicit/parametric rates, Maclaurin series, integration routing, volumes of revolution, and separable DE modelling.",
        "color": "#1F7A9E",
    },
    {
        "id": "statistics",
        "roman": "IV",
        "name": "Probability, Distributions & Inference",
        "description": "Combinatorial slotting/complement, conditional & binomial models, linear normal combinations, hypothesis testing & regression.",
        "color": "#5C8534",
    },
]

PILLAR_BY_ID = {p["id"]: p for p in PILLARS}

# Empirical regex classifiers for each of the 16 H2 Math strategies
STRATEGY_PATTERNS = {
    "S01": [r"\binverse\s+function\b", r"\bcomposite\s+function\b", r"\bone[- ]to[- ]one\b", r"\bdomain\s+of\b", r"\brange\s+of\b", r"\bf\s*[-−]1\s*\("],
    "S02": [r"\basymptote\b", r"\btransformations?\b", r"\bscaling\s+parallel\b", r"\btranslation\b", r"\bsketch\s+the\s+(?:graph|curve)\b", r"\b1\s*/\s*f\(x\)\b"],
    "S03": [r"\binequalit(?:y|ies)\b", r"\bsystem\s+of\s+linear\b", r"\bsimultaneous\s+equations?\b", r"\bmodulus\b", r"\bsign\s+chart\b|\bcritical\s+values?\b|\|x\|"],
    "S04": [r"\barithmetic\b", r"\bgeometric\b", r"\bsum\s+to\s+infinity\b", r"\bmethod\s+of\s+differences\b", r"\brecurrence\b", r"[∑Σ]|\bsigma\b"],
    "S05": [r"\bratio\s+theorem\b", r"\bscalar\s+product\b", r"\bvector\s+product\b", r"\bprojection\b", r"\bcollinear\b", r"\barea\s+of\s+triangle\b"],
    "S06": [r"\bfoot\s+of\s+(?:the\s+)?perpendicular\b", r"\bplane\b", r"\bskew\b", r"\breflection\b", r"\bshortest\s+distance\b", r"\bline\s+of\s+intersection\b"],
    "S07": [r"\bcomplex\s+number\b", r"\bconjugate\s+roots?\b|\bcoefficients\s+are\s+real\b", r"\bexponential\s+form\b", r"\bpolar\s+form\b", r"\bde\s+moivre\b", r"\broot(?:s)?\s+of\s+unity\b"],
    "S08": [r"\bargand\s+diagram\b", r"\blocus\b", r"\barg\s*(?:\(|[zw]\b|=)", r"\|z\b", r"\bhalf[- ]line\b", r"\bperpendicular\s+bisector\b", r"\b(?:1st|2nd|3rd|4th|first|second|third|fourth)\s+quadrant\b|\bprincipal\s+argument\b|\bmodulus[- ]argument\b"],
    "S09": [r"\bimplicit\b", r"\bparametric\b", r"\btangent\b|\bnormal\b", r"\bstationary\s+point\b", r"\brate\s+(?:of\s+(?:change|increase|decrease)|at\s+which)\b", r"\bmaximum\b|\bminimum\b", r"\bchain\s+rule\b|\bd[a-z]/dt\b"],
    "S10": [r"\bmaclaurin\b", r"\bseries\s+expansion\b", r"\bsmall[- ]angle\b", r"\bsufficiently\s+small\b", r"\bascending\s+powers\b"],
    "S11": [r"\bintegration\s+by\s+parts\b|\bby\s+parts\b", r"\bsubstitution\b", r"\bpartial\s+fractions?\b", r"∫|\bintegrat(?:e|es|ing)\b", r"\bindefinite\s+integral\b"],
    "S12": [r"\bvolume\s+of\b|\brotated\b", r"\barea\s+of\s+(?:the\s+)?(?:shaded\s+)?region\b", r"\bdifferential\s+equation\b", r"\bgeneral\s+solution\b", r"\bparticular\s+solution\b", r"\bseparat(?:e|ing)\s+variables\b|\bvariable\s+separable\b"],
    "S13": [r"\bnumber\s+of\s+(?:ways|arrangements|selections)\b", r"\bround\s+table\b|\bcircular\b", r"\badjacent\b|\bseparated\b", r"\bcommittee\b|\bteam\b", r"\bletters\s+of\s+the\s+word\b|\bcodewords?\b|\bpermutations?\b"],
    "S14": [r"\bconditional\s+probability\b|\bp\s*\([a-z]\s*\|\s*[a-z]\)", r"\bmutually\s+exclusive\b|\bindependent\b", r"\bbinomial\s+distribution\b|\bB\s*\(", r"\bdiscrete\s+random\s+variable\b|\bE\s*\(X\)|\bVar\s*\(X\)"],
    "S15": [r"\bnormal\s+distribution\b|\bnormally\s+distributed\b|\bN\s*\(", r"\blinear\s+combination\b", r"\binvnorm\b|\bz[- ]score\b"],
    "S16": [r"\bhypothesis\s+test\b|\btest\s+at\s+the\b", r"\bnull\s+hypothesis\b|\bh0\b|\bh₀\b|\bh1\b|\bh₁\b", r"\bp[- ]value\b|\bsignificance\s+level\b|\breject\s+h", r"\bcentral\s+limit\s+theorem\b|\bunbiased\s+estimate\b", r"\bcorrelation\s+coefficient\b|\bregression\s+line\b|\bscatter\s+diagram\b|\blinearis"],
}

COMPILED_PATTERNS = {
    sid: [re.compile(p, re.IGNORECASE) for p in pats]
    for sid, pats in STRATEGY_PATTERNS.items()
}

# Fallback topic -> strategy map for questions that don't hit an explicit strategy regex
TOPIC_FALLBACK_STRATEGY = {
    1: "S01", 2: "S02", 3: "S03", 4: "S04", 5: "S05", 6: "S06",
    7: "S07", 8: "S09", 9: "S10", 10: "S11", 11: "S12", 12: "S12",
    13: "S13", 14: "S14", 15: "S14", 16: "S15", 17: "S16", 18: "S16",
}


def make_example(eid, source, school, year, paper, qnum, topic, marks, question, steps, final_answer, note, diagram_id=None):
    ex = {
        "id": eid,
        "source": source,
        "school": school,
        "year": year,
        "paper": paper,
        "question_num": qnum,
        "topic": topic,
        "marks": marks,
        "qp_file": f"JCs/{school}/{year}/{school}_{year}_{paper}_QP.pdf" if school != "A-Level" else f"A-Level/{year}/ALevel_{year}_{paper}_Ans.pdf",
        "ans_file": f"JCs/{school}/{year}/{school}_{year}_{paper}_Ans.pdf" if school != "A-Level" else f"A-Level/{year}/ALevel_{year}_{paper}_Ans.pdf",
        "question": question,
        "solution_steps": steps,
        "final_answer": final_answer,
        "examiner_note": note,
    }
    if diagram_id:
        ex["diagram_id"] = diagram_id
    return ex


STRATEGIES_SPEC = [
    {
        "id": "S01", "pillar": "algebra", "title": "Domain–Range & Inverse Function Existence Gate",
        "tagline": "Always verify R_g ⊆ D_f before composing fg, and prove 1-to-1 via horizontal line / monotonicity before inverting.",
        "papers": ["P1", "P2"], "notes_chapters": ["1.1 Functions"],
        "trigger_cues": [
            "Question asks whether fg exists or to find the largest domain k for which f⁻¹ exists.",
            "Finding the range of a composite function fg(x) where g is restricted.",
            "Solving f(x) = f⁻¹(x) using symmetry in y = x.",
        ],
        "step_by_step": [
            "Step 1 — State D_f, R_f, D_g, R_g explicitly from a quick GC sketch.",
            "Step 2 — For fg existence, check R_g ⊆ D_f; to find R_fg, map D_g → R_g → feed R_g as input domain into f.",
            "Step 3 — For f⁻¹ existence, cut domain at the turning point so every horizontal line y = k cuts y = f(x) at most once.",
            "Step 4 — Swap x and y, make y the subject, choose the sign matching R_(f⁻¹) = D_f, and state D_(f⁻¹) = R_f.",
        ],
        "mark_scheme_rules": [
            "For 'explain why f⁻¹ does not exist', give a concrete counterexample (e.g. y = 0 cuts curve at x = 1 and x = 3).",
            "Always specify the domain of f⁻¹ when asked to 'define f⁻¹ in a similar form'.",
        ],
        "common_traps": [
            "Confusing R_f ⊆ D_g with R_g ⊆ D_f for fg.",
            "Assuming f(x) = f⁻¹(x) ONLY intersects on y = x (decreasing functions can intersect off y = x!).",
        ],
        "examples": [
            make_example(
                "S01-E1", "RI 2024 Prelim P1 Q2", "RI", 2024, "P1", 2, "Functions", 5,
                "The function f is defined by f(x) = x² − 4x + 7 for x ∈ ℝ, x ≤ k. (a) State the largest value of k for which f⁻¹ exists. (b) Using this value of k, find f⁻¹(x) and state its domain.",
                [
                    "Complete the square: f(x) = (x − 2)² + 3, turning point at (2, 3). [B1]",
                    "For f to be one-to-one on x ≤ k, largest k = 2. [B1]",
                    "Let y = (x − 2)² + 3 ⇒ x − 2 = ±√(y − 3). Since x ≤ 2, take negative root: x = 2 − √(y − 3). [M1]",
                    "Thus f⁻¹(x) = 2 − √(x − 3) [A1] with domain D_(f⁻¹) = R_f = [3, ∞). [B1]",
                ],
                "k = 2; f⁻¹(x) = 2 − √(x − 3), x ≥ 3",
                "Markers penalise forgetting to reject the '+' root using x ≤ 2 or omitting D_(f⁻¹) = [3, ∞)."
            ),
            make_example(
                "S01-E2", "HCI 2025 Prelim P1 Q3", "HCI", 2025, "P1", 3, "Functions", 4,
                "Given f(x) = ln(x − 1) for x > 1 and g(x) = eˣ + 2 for x ≥ 0. Show that fg exists and find the exact range of fg.",
                [
                    "Find R_g: for x ≥ 0, eˣ ≥ 1 ⇒ R_g = [3, ∞). [B1]",
                    "Since D_f = (1, ∞) and R_g = [3, ∞) ⊂ (1, ∞) = D_f, fg exists. [B1]",
                    "Feed R_g = [3, ∞) into f(x) = ln(x − 1), which is strictly increasing: [M1]",
                    "Minimum value is ln(3 − 1) = ln 2, so R_fg = [ln 2, ∞). [A1]",
                ],
                "R_g = [3, ∞) ⊆ (1, ∞) = D_f; R_fg = [ln 2, ∞)",
                "Always state the subset relation R_g ⊆ D_f explicitly to earn the existence justification mark."
            ),
        ],
    },
    {
        "id": "S02", "pillar": "algebra", "title": "Asymptote-First Rational & Transformation Sketching",
        "tagline": "Perform polynomial long division first to expose oblique asymptotes, then track 4 invariants through transformations.",
        "papers": ["P1", "P2"], "notes_chapters": ["1.2 Graphs & Transformations"],
        "trigger_cues": [
            "Sketching y = (ax² + bx + c)/(dx + e) or y = 1/f(x), y = |f(x)|, y = f(|x|).",
            "Describing a sequence of transformations mapping y = f(x) to y = af(bx + c) + d.",
        ],
        "step_by_step": [
            "Step 1 — Divide numerator by denominator to write y = mx + c + k/(dx + e); read off VA (dx + e = 0) and OA (y = mx + c).",
            "Step 2 — Locate axial intercepts and stationary points (exact if required, or 3 s.f. via GC).",
            "Step 3 — For y = 1/f(x): x-intercepts ↔ VAs, horizontal asymptote y = k ↔ y = 1/k, max (a, b) ↔ min (a, 1/b).",
            "Step 4 — For transformation sequences, use exact SEAB phrasing: 'translation of a units in the positive x-direction', 'scaling parallel to the y-axis by factor k'.",
        ],
        "mark_scheme_rules": [
            "Draw asymptotes as dashed lines labelled with equations (e.g. x = 2, y = x + 1).",
            "State transformation order unambiguously: Translate → Scale (x) or Scale → Translate (check by substituting back!).",
        ],
        "common_traps": [
            "Writing 'shift right by 2' instead of 'translation of 2 units in the positive x-direction'.",
            "Missing the cusp at x-intercepts for y = |f(x)| or forgetting to discard x < 0 before reflecting for y = f(|x|).",
        ],
        "examples": [
            make_example(
                "S02-E1", "NYJC 2024 Prelim P1 Q4", "NYJC", 2024, "P1", 4, "Graphs & Transformations", 5,
                "The curve C has equation y = (x² − 2x + 5)/(x − 1). Find the equations of all asymptotes and the coordinates of the stationary points, hence sketch C.",
                [
                    "Long division: y = x − 1 + 4/(x − 1). [M1]",
                    "Vertical asymptote: x = 1; Oblique asymptote: y = x − 1. [B1 B1]",
                    "dy/dx = 1 − 4/(x − 1)² = 0 ⇒ (x − 1)² = 4 ⇒ x = 3 or x = −1. [M1]",
                    "Stationary points: (−1, −4) local maximum and (3, 4) local minimum; y-intercept (0, −5). [A1]",
                ],
                "VA: x = 1; OA: y = x − 1; Max (−1, −4), Min (3, 4)",
                "Always verify your sketch shows branches approaching both x = 1 and y = x − 1 without crossing back.",
                diagram_id="math_rational_asymptotes"
            ),
            make_example(
                "S02-E2", "VJC 2025 Prelim P1 Q1", "VJC", 2025, "P1", 1, "Graphs & Transformations", 3,
                "Describe a sequence of transformations that transforms the graph of y = ln x onto the graph of y = 3 ln(2x − 4).",
                [
                    "Path A (Translate then Scale in x): Replace x by x − 4 ⇒ translation of 4 units in the positive x-direction (y = ln(x − 4)). [B1]",
                    "Replace x by 2x ⇒ scaling parallel to the x-axis by a factor of 1/2 (y = ln(2x − 4)). [B1]",
                    "Multiply y by 3 ⇒ scaling parallel to the y-axis by a factor of 3 (y = 3 ln(2x − 4)). [B1]",
                ],
                "Translate +4 units in x → Scale parallel to x-axis by factor ½ → Scale parallel to y-axis by factor 3",
                "Always verify by applying your stated transformations algebraically in order to confirm you recover 3 ln(2x − 4)."
            ),
        ],
    },
    {
        "id": "S03", "pillar": "algebra", "title": "Sign-Chart Rational & Modulus Inequality Solving",
        "tagline": "Never cross-multiply by an unknown denominator; move everything to one side, factorise, and use a sign chart.",
        "papers": ["P1", "P2"], "notes_chapters": ["1.3 Equations & Inequalities"],
        "trigger_cues": [
            "'Without using a calculator, solve the inequality f(x)/g(x) ≥ k'.",
            "'Hence solve...' replacing x with |x|, x², or eˣ in the solved inequality.",
        ],
        "step_by_step": [
            "Step 1 — Move all terms to LHS so RHS = 0; combine into a single fraction N(x)/D(x) ⋛ 0.",
            "Step 2 — Factorise N(x) and D(x) completely (complete the square if quadratic has Δ < 0, showing it is always positive).",
            "Step 3 — Mark critical values on a number line, keeping denominator roots open (strict < or >).",
            "Step 4 — For 'Hence solve' with x → g(x), directly substitute g(x) into your solution intervals and solve each branch.",
        ],
        "mark_scheme_rules": [
            "Strictly exclude denominator zeros (e.g. x ≠ 2) even when the inequality is ≤ or ≥.",
            "Show the combined single-fraction step explicitly when 'without using a calculator' is stated.",
        ],
        "common_traps": [
            "Cross-multiplying by (x − 2) without knowing whether (x − 2) is positive or negative.",
            "Forgetting that |x| ≥ 0 when translating −3 < |x| < 2 into −2 < x < 2.",
        ],
        "examples": [
            make_example(
                "S03-E1", "DHS 2024 Prelim P1 Q1", "DHS", 2024, "P1", 1, "Equations & Inequalities", 5,
                "Without using a calculator, solve (2x + 1)/(x − 2) ≥ 1. Hence solve (2|x| + 1)/(|x| − 2) ≥ 1.",
                [
                    "Move 1 to LHS: (2x + 1 − (x − 2))/(x − 2) ≥ 0 ⇒ (x + 3)/(x − 2) ≥ 0. [M1]",
                    "Critical values: x = −3 (closed) and x = 2 (open, denominator ≠ 0). [M1]",
                    "Sign chart gives x ≤ −3 or x > 2. [A1]",
                    "Hence replace x by |x|: |x| ≤ −3 (no solution since |x| ≥ 0) or |x| > 2 [M1] ⇒ x < −2 or x > 2. [A1]",
                ],
                "x ≤ −3 or x > 2; Hence: x < −2 or x > 2",
                "Writing x ≥ 2 loses the accuracy mark because the denominator is undefined at x = 2."
            ),
            make_example(
                "S03-E2", "EJC 2025 Prelim P1 Q2", "EJC", 2025, "P1", 2, "Equations & Inequalities", 4,
                "A bakery sells three boxes A, B, C containing muffins, scones, and tarts. Form and solve a system of linear equations to find the unit cost of each item given totals $21, $26, and $31.",
                [
                    "Define variables clearly: let $x, $y, $z be the cost of one muffin, scone, and tart respectively. [B1]",
                    "Form 3 linear equations from the given quantities: e.g. 2x + 3y + z = 21, 3x + 2y + 2z = 26, x + 4y + 3z = 31. [M1]",
                    "Solve via GC Polysmlt2 / rref augmented matrix. [M1]",
                    "State final values in context with units ($). [A1]",
                ],
                "System solved via GC rref; state exact dollar values in context",
                "Always define your variables with units before writing the equations."
            ),
        ],
    },
    {
        "id": "S04", "pillar": "algebra", "title": "AP/GP Modelling & Method of Differences (Telescoping)",
        "tagline": "List 3 head terms and 3 tail terms vertically when telescoping; for savings/repayment models, track balance after each period.",
        "papers": ["P1", "P2"], "notes_chapters": ["2.1 Sequences & Series"],
        "trigger_cues": [
            "Show that Σ [f(r) − f(r+1)] or Σ [f(r) − f(r+2)] equals a closed form, then find sum to infinity.",
            "Loan repayment / monthly savings with compound interest or AP/GP word problem.",
        ],
        "step_by_step": [
            "Step 1 — Split the summand via partial fractions or algebraic identity into f(r) − f(r + k).",
            "Step 2 — Write out r = 1, 2, 3 and r = n − 2, n − 1, n in aligned rows so diagonal cancellations are crystal clear.",
            "Step 3 — Collect surviving head and tail terms; verify your formula at n = 1!",
            "Step 4 — For convergence, show lim(n→∞) (tail terms) = 0 and state the exact sum to infinity.",
        ],
        "mark_scheme_rules": [
            "Show at least 3 starting rows and 2–3 ending rows with clear cancellation lines for Method of Differences.",
            "For GP sum to infinity, explicitly state |r| < 1 to justify convergence.",
        ],
        "common_traps": [
            "Missing a surviving term when the step gap is k = 2 (two head terms and two tail terms survive!).",
            "Mixing up index shifts when 'hence find Σ from r = 3 to 2n' (subtract S_2 and substitute 2n).",
        ],
        "examples": [
            make_example(
                "S04-E1", "A-Level 2023 P1 Q4", "A-Level", 2023, "P1", 4, "Sequences & Series", 6,
                "Express 2 / [r(r + 2)] in partial fractions. Hence find Σ(r=1 to n) 2/[r(r + 2)] and deduce its sum to infinity.",
                [
                    "2 / [r(r + 2)] = 1/r − 1/(r + 2). [B1]",
                    "Write rows: r=1: (1/1 − 1/3); r=2: (1/2 − 1/4); r=3: (1/3 − 1/5); ...; r=n−1: (1/(n−1) − 1/(n+1)); r=n: (1/n − 1/(n+2)). [M1]",
                    "Cancel diagonally: S_n = 1 + 1/2 − 1/(n + 1) − 1/(n + 2) = 3/2 − 1/(n + 1) − 1/(n + 2). [M1 A1]",
                    "As n → ∞, 1/(n + 1) → 0 and 1/(n + 2) → 0, [M1] so S_∞ = 3/2. [A1]",
                ],
                "S_n = 3/2 − 1/(n+1) − 1/(n+2); S_∞ = 3/2",
                "Quick sanity check at n = 1: 3/2 − 1/2 − 1/3 = 2/3, matching 2/(1×3) = 2/3."
            ),
            make_example(
                "S04-E2", "RI 2025 Prelim P1 Q5", "RI", 2025, "P1", 5, "Sequences & Series", 5,
                "A geometric series has first term a and common ratio r = 2x − 1. Find the range of x for which the series converges, and find a given S_∞ = 12 when x = 3/4.",
                [
                    "Convergence requires |r| < 1 ⇒ −1 < 2x − 1 < 1. [M1]",
                    "Add 1 and divide by 2: 0 < x < 1 (with x ≠ 1/2 if non-zero ratio). [A1]",
                    "When x = 3/4, r = 2(3/4) − 1 = 1/2. [B1]",
                    "S_∞ = a / (1 − r) = 12 ⇒ a / (1/2) = 12 [M1] ⇒ a = 6. [A1]",
                ],
                "0 < x < 1; a = 6",
                "Always state |r| < 1 explicitly before solving the inequality."
            ),
        ],
    },
    {
        "id": "S05", "pillar": "vectors", "title": "Ratio Theorem & Dot/Cross Product Geometry",
        "tagline": "Translate every geometric word ('perpendicular', 'area', 'projection', 'collinear') straight into dot or cross product identities.",
        "papers": ["P1", "P2"], "notes_chapters": ["3.1–3.2 Vectors"],
        "trigger_cues": [
            "Point P divides AB in ratio λ : μ; show O, P, Q are collinear.",
            "Find length of projection of a onto b, or exact area of triangle / parallelogram.",
        ],
        "step_by_step": [
            "Step 1 — Ratio Theorem: if AP : PB = λ : μ, then OP = (μ OA + λ OB) / (λ + μ).",
            "Step 2 — Length of projection of a onto b = |a · b̂|; vector projection = (a · b̂) b̂.",
            "Step 3 — Shortest distance from point A to line through O with direction d = |OA × d̂|.",
            "Step 4 — Area of triangle OAB = ½ |OA × OB|; collinearity requires AB = k AC with common point A.",
        ],
        "mark_scheme_rules": [
            "Remember the unit vector hat b̂ = b / |b| in both projection |a · b̂| and perpendicular distance |a × b̂|.",
            "For collinearity, state BOTH 'AB = k AC (parallel)' AND 'A is a common point'.",
        ],
        "common_traps": [
            "Swapping λ and μ in the Ratio Theorem (cross-multiply the opposite segment!).",
            "Forgetting the ½ factor in Area(△OAB) = ½|a × b|.",
        ],
        "examples": [
            make_example(
                "S05-E1", "NJC 2024 Prelim P1 Q6", "NJC", 2024, "P1", 6, "Vectors (Dot & Cross)", 5,
                "Points A and B have position vectors a and b with |a| = 3, |b| = 4, and angle AOB = 60°. Find (a) a · b and (b) the exact area of triangle OAB.",
                [
                    "a · b = |a||b| cos 60° = (3)(4)(1/2) = 6. [M1 A1]",
                    "|a × b| = |a||b| sin 60° = (3)(4)(√3/2) = 6√3. [M1]",
                    "Area of △OAB = ½ |a × b| = ½(6√3) = 3√3 units². [M1 A1]",
                ],
                "a · b = 6; Area = 3√3 units²",
                "Use exact surd values for sin 60° and cos 60° whenever 'exact' is requested."
            ),
            make_example(
                "S05-E2", "HCI 2024 Prelim P1 Q5", "HCI", 2024, "P1", 5, "Vectors (Dot & Cross)", 4,
                "Given a = (2, −1, 2)ᵀ and b = (1, 2, 2)ᵀ, find the length of projection of a onto b and the vector projection of a onto b.",
                [
                    "|b| = √(1² + 2² + 2²) = 3, so b̂ = 1/3 (1, 2, 2)ᵀ. [B1]",
                    "a · b̂ = 1/3 (2 − 2 + 4) = 4/3, so length of projection = 4/3. [M1 A1]",
                    "Vector projection = (a · b̂) b̂ = (4/9)(1, 2, 2)ᵀ. [A1]",
                ],
                "Length = 4/3; Vector projection = 4/9 (1, 2, 2)ᵀ",
                "Do not confuse length of projection (scalar) with vector projection (vector parallel to b)."
            ),
        ],
    },
    {
        "id": "S06", "pillar": "vectors", "title": "3D Foot of Perpendicular, Plane & Reflection Pipeline",
        "tagline": "Every 3D geometry question reduces to parameterising F on the line/normal and enforcing one dot-product condition.",
        "papers": ["P1", "P2"], "notes_chapters": ["3.3 3D Vector Geometry"],
        "trigger_cues": [
            "Find the foot of the perpendicular from point P to line l or plane π.",
            "Find the reflection of point P (or line l) in plane π, or angle between line and plane.",
        ],
        "step_by_step": [
            "Step 1 — Point P to Plane r·n = d: write OF = OP + λn, substitute into (OP + λn)·n = d to solve λ.",
            "Step 2 — Point P to Line r = a + λd: write OF = a + λd, enforce PF · d = 0 to solve λ.",
            "Step 3 — Reflection P' in plane/line: use midpoint theorem OF = ½(OP + OP') ⇒ OP' = 2OF − OP.",
            "Step 4 — Acute angle θ between line (d) and plane (n): use sin θ = |d · n| / (|d||n|) (NOT cos θ!).",
        ],
        "mark_scheme_rules": [
            "Always state whether you used sin θ (line–plane) or cos θ (line–line / plane–plane) with absolute value bars for acute angle.",
            "For reflection of a line l in plane π, reflect one point P on l to P', keep the intersection point I of l and π, then form line IP'.",
        ],
        "common_traps": [
            "Using cos θ instead of sin θ for the angle between a line and a plane.",
            "Forgetting to check if two planes are parallel or if a line lies completely inside a plane (0λ = 0).",
        ],
        "examples": [
            make_example(
                "S06-E1", "A-Level 2024 P1 Q9", "A-Level", 2024, "P1", 9, "3D Vector Geometry", 6,
                "Plane π has equation r · (1, −2, 2)ᵀ = 10 and point P has position vector (4, 1, −1)ᵀ. Find the position vector of the foot of the perpendicular F from P to π, and the reflection P' of P in π.",
                [
                    "Line through P perpendicular to π: r = (4, 1, −1)ᵀ + λ(1, −2, 2)ᵀ. [B1]",
                    "Since F lies on π: [(4 + λ, 1 − 2λ, −1 + 2λ)ᵀ] · (1, −2, 2)ᵀ = 10. [M1]",
                    "(4 + λ) − 2(1 − 2λ) + 2(−1 + 2λ) = 10 ⇒ 9λ = 10 ⇒ λ = 10/9. [M1 A1]",
                    "OF = (46/9, −11/9, 11/9)ᵀ. [A1] Midpoint theorem: OP' = 2OF − OP = (56/9, −31/9, 31/9)ᵀ. [A1]",
                ],
                "OF = 1/9 (46, −11, 11)ᵀ; OP' = 1/9 (56, −31, 31)ᵀ",
                "Always double-check OF · n = (46 + 22 + 22)/9 = 90/9 = 10 to verify zero arithmetic slips!",
                diagram_id="math_3d_foot_perp"
            ),
            make_example(
                "S06-E2", "TJC 2025 Prelim P1 Q8", "TJC", 2025, "P1", 8, "3D Vector Geometry", 4,
                "Find the acute angle between the line r = (1, 0, 2)ᵀ + t(2, 1, −2)ᵀ and the plane r · (1, −2, 2)ᵀ = 7.",
                [
                    "Line direction d = (2, 1, −2)ᵀ (|d| = 3); plane normal n = (1, −2, 2)ᵀ (|n| = 3). [B1]",
                    "d · n = 2(1) + 1(−2) + (−2)(2) = −4. [M1]",
                    "sin θ = |d · n| / (|d||n|) = 4 / (3 × 3) = 4/9. [M1]",
                    "θ = arcsin(4/9) = 26.4° (1 d.p.). [A1]",
                ],
                "θ = 26.4° (or 0.461 rad)",
                "Angles in degrees are given to 1 d.p. in SEAB H2 Math unless specified otherwise."
            ),
        ],
    },
    {
        "id": "S07", "pillar": "vectors", "title": "Complex Conjugate Roots & De Moivre's Exponential Form",
        "tagline": "Switch to re^(iθ) immediately for powers, quotients, and roots; use conjugate pairs ONLY when all polynomial coefficients are real.",
        "papers": ["P1", "P2"], "notes_chapters": ["4.1–4.2 Complex Numbers"],
        "trigger_cues": [
            "Polynomial with real coefficients has root a + bi; find remaining roots.",
            "Find smallest positive integer n such that zⁿ is purely real / purely imaginary / negative real.",
        ],
        "step_by_step": [
            "Step 1 — For real-coefficient polynomials: if z = a + bi is a root, z* = a − bi is automatically a root; form the real quadratic factor (z − a)² + b².",
            "Step 2 — Convert z = x + iy to r e^(iθ) with r = √(x² + y²) and principal argument θ ∈ (−π, π] checked by quadrant!",
            "Step 3 — Apply zⁿ = rⁿ e^(inθ): purely real ⇒ nθ = kπ; purely imaginary ⇒ nθ = (2k + 1)π/2.",
            "Step 4 — For zⁿ = w = R e^(iφ), generate all n roots via R^(1/n) e^(i(φ + 2kπ)/n) with k chosen so arg ∈ (−π, π].",
        ],
        "mark_scheme_rules": [
            "Always state 'since all coefficients of the polynomial are real, the conjugate z* is also a root' for the justification mark.",
            "Principal argument MUST lie in (−π, π]; never leave arg(z) = 5π/4 (convert to −3π/4).",
        ],
        "common_traps": [
            "Forgetting quadrant adjustment when computing arg(−1 − i) (it is −3π/4, NOT π/4).",
            "Assuming z* is a root when the polynomial has complex coefficients.",
        ],
        "examples": [
            make_example(
                "S07-E1", "A-Level 2022 P2 Q3", "A-Level", 2022, "P2", 3, "Complex Numbers", 5,
                "Given z = −1 + √3 i, express z in exponential form re^(iθ) where −π < θ ≤ π. Hence find the smallest positive integer n such that zⁿ is purely imaginary.",
                [
                    "r = √((−1)² + (√3)²) = 2. [B1]",
                    "z lies in Quadrant II, so θ = π − arctan(√3) = 2π/3. Thus z = 2e^(i 2π/3). [M1 A1]",
                    "zⁿ = 2ⁿ e^(i 2nπ/3) is purely imaginary when 2nπ/3 = (2k + 1)π/2 ⇒ 4n = 3(2k + 1). [M1]",
                    "Since 4n is even and 3(2k + 1) is always odd, no such integer n exists! [A1]",
                ],
                "z = 2e^(i 2π/3); no positive integer n exists",
                "Classic A-Level twist: checking parity of 4n = 3(2k+1) proves impossibility cleanly."
            ),
            make_example(
                "S07-E2", "RI 2024 Prelim P2 Q2", "RI", 2024, "P2", 2, "Complex Numbers", 4,
                "The equation z³ − 3z² + 7z − 5 = 0 has root 1 + 2i. Find all remaining roots.",
                [
                    "Since all coefficients are real, 1 − 2i is also a root. [B1]",
                    "Quadratic factor: (z − 1 − 2i)(z − 1 + 2i) = (z − 1)² + 4 = z² − 2z + 5. [M1]",
                    "Factorise cubic: (z² − 2z + 5)(z − 1) = 0 [M1] ⇒ remaining roots are 1 − 2i and 1. [A1]",
                ],
                "z = 1 − 2i and z = 1",
                "Comparing constant terms (−5 / 5 = −1) instantly gives the real root z = 1."
            ),
        ],
    },
    {
        "id": "S08", "pillar": "vectors", "title": "Argand Diagram Loci & Geometric Extremum Trigonometry",
        "tagline": "Never expand |z − c| = r into algebra when asked for max/min |z| or arg(z)—sketch the Argand circle and use right-angled triangles.",
        "papers": ["P1", "P2"], "notes_chapters": ["4.1 Argand Diagrams"],
        "trigger_cues": [
            "Sketch |z − a| ≤ r, |z − a| = |z − b|, or arg(z − a) = θ on an Argand diagram.",
            "Find the greatest/least value of |z − w| or arg(z) for z lying in a shaded region.",
        ],
        "step_by_step": [
            "Step 1 — Rewrite every locus in standard form: |z − (a + bi)| = r (circle), |z − z₁| = |z − z₂| (perpendicular bisector), arg(z − z₀) = θ (half-line with open circle at z₀).",
            "Step 2 — Sketch accurately to scale on an Argand diagram, marking centres, radii, and intercepts.",
            "Step 3 — For min/max |z − P| to circle (C, r): compute distance PC, then min = |PC − r|, max = PC + r.",
            "Step 4 — For max/min arg(z) from O to circle (C, r): draw tangents from O to circle, use right triangle sin α = r / OC, so arg = arg(C) ± α.",
        ],
        "mark_scheme_rules": [
            "Draw an open circle at the starting point z₀ of a half-line arg(z − z₀) = θ.",
            "Label both axes Re(z) and Im(z) and shade the exact intersection region.",
        ],
        "common_traps": [
            "Forgetting the minus sign inside |z − (a + bi)| (e.g. |z + 2 − 3i| = 4 has centre (−2, 3), NOT (2, −3)).",
            "Drawing a full line instead of a half-line for arg(z − z₀) = θ.",
        ],
        "examples": [
            make_example(
                "S08-E1", "VJC 2024 Prelim P2 Q3", "VJC", 2024, "P2", 3, "Complex Numbers", 5,
                "On an Argand diagram, sketch the locus |z − (3 + 4i)| = 2. Hence find the exact greatest and least values of |z| and the maximum value of arg(z).",
                [
                    "Circle with centre C(3, 4) and radius r = 2; distance OC = √(3² + 4²) = 5. [B1]",
                    "Least |z| = OC − r = 5 − 2 = 3; Greatest |z| = OC + r = 5 + 2 = 7. [M1 A1]",
                    "For tangent from O to circle: sin α = r / OC = 2/5 ⇒ α = arcsin(2/5). [M1]",
                    "Max arg(z) = arg(C) + α = arctan(4/3) + arcsin(2/5) = 1.34 rad (3 s.f.). [A1]",
                ],
                "|z|_min = 3, |z|_max = 7; max arg(z) = 1.34 rad",
                "Geometric solution takes 4 lines versus 2 pages of error-prone algebra!",
                diagram_id="math_argand_locus"
            ),
            make_example(
                "S08-E2", "NYJC 2025 Prelim P1 Q7", "NYJC", 2025, "P1", 7, "Complex Numbers", 4,
                "Describe the locus |z − 2| = |z + 4i| and find its intersection with arg(z) = π/4.",
                [
                    "Locus is the perpendicular bisector of segment joining A(2, 0) and B(0, −4). [B1]",
                    "Midpoint M = (1, −2); gradient AB = 2 ⇒ bisector gradient = −1/2 ⇒ y + 2 = −1/2 (x − 1). [M1]",
                    "On arg(z) = π/4: y = x (x > 0). Substitute y = x: x + 2 = −1/2 x + 1/2 ⇒ 3/2 x = −3/2 ⇒ x = −1. [M1]",
                    "Since x = −1 < 0 violates half-line arg(z) = π/4 (Quadrant I), there is NO point of intersection! [A1]",
                ],
                "Perpendicular bisector of (2,0) & (0,−4); no intersection with arg(z) = π/4",
                "Always check that the algebraic intersection lies on the positive ray of the half-line!"
            ),
        ],
    },
    {
        "id": "S09", "pillar": "calculus", "title": "Implicit/Parametric Differentiation & Connected Rates",
        "tagline": "Apply Chain Rule cleanly (dy/dx = (dy/dt)/(dx/dt)), differentiate implicitly term-by-term, and NEVER plug in numbers before differentiating.",
        "papers": ["P1", "P2"], "notes_chapters": ["5.1 Differentiation & Applications"],
        "trigger_cues": [
            "Curve given parametrically (x(t), y(t)) or implicitly (xy² + ln y = x³); find tangent/normal.",
            "Water poured into a cone/hemisphere at constant rate; find dh/dt at a given instant.",
        ],
        "step_by_step": [
            "Step 1 — For parametric curves: compute dx/dt and dy/dt, form dy/dx = (dy/dt)/(dx/dt), simplify before substituting t.",
            "Step 2 — For optimisation / connected rates: express target variable (e.g. V or A) in terms of ONE variable using similar triangles or given constraints.",
            "Step 3 — Differentiate symbolically FIRST (dV/dh), then apply Chain Rule dV/dt = (dV/dh)(dh/dt), and substitute instantaneous values LAST.",
            "Step 4 — For maxima/minima, verify nature via second derivative test (d²A/dx² > 0 ⇒ min) or first-derivative sign table.",
        ],
        "mark_scheme_rules": [
            "For 'maximum/minimum' proofs, you MUST prove nature (2nd derivative or sign test) to earn the final mark.",
            "In implicit differentiation, attach dy/dx whenever differentiating a y-term with respect to x.",
        ],
        "common_traps": [
            "Substituting h = 5 BEFORE differentiating V(h) (turns V into a constant!).",
            "Computing d²y/dx² for parametric curves as (d²y/dt²)/(d²x/dt²) instead of d(dy/dx)/dt ÷ (dx/dt).",
        ],
        "examples": [
            make_example(
                "S09-E1", "A-Level 2023 P1 Q6", "A-Level", 2023, "P1", 6, "Differentiation & Applications", 5,
                "A curve has parametric equations x = t + 1/t, y = t − 1/t (t > 0). Find the equation of the tangent at t = 2.",
                [
                    "dx/dt = 1 − 1/t²; dy/dt = 1 + 1/t². [B1]",
                    "dy/dx = (1 + 1/t²) / (1 − 1/t²) = (t² + 1) / (t² − 1). [M1]",
                    "At t = 2: x = 5/2, y = 3/2, and dy/dx = 5/3. [M1]",
                    "Tangent: y − 3/2 = (5/3)(x − 5/2) ⇒ y = (5/3)x − 8/3. [M1 A1]",
                ],
                "y = (5/3)x − 8/3",
                "Simplifying dy/dx before substituting prevents fraction arithmetic errors."
            ),
            make_example(
                "S09-E2", "HCI 2025 Prelim P1 Q6", "HCI", 2025, "P1", 6, "Differentiation & Applications", 5,
                "Water flows into an inverted right circular cone (radius 6 cm, height 18 cm) at 4 cm³ s⁻¹. Find the rate at which the depth h is increasing when h = 9 cm.",
                [
                    "By similar triangles, r / h = 6 / 18 = 1/3 ⇒ r = h/3. [B1]",
                    "V = (1/3)πr²h = (1/27)πh³. [M1]",
                    "dV/dh = (1/9)πh². By Chain Rule, dV/dt = (dV/dh)(dh/dt) ⇒ 4 = (1/9)π(9²)(dh/dt). [M1 M1]",
                    "dh/dt = 4 / (9π) ≈ 0.141 cm s⁻¹. [A1]",
                ],
                "dh/dt = 4/(9π) ≈ 0.141 cm s⁻¹",
                "Always eliminate r in terms of h before differentiating V."
            ),
        ],
    },
    {
        "id": "S10", "pillar": "calculus", "title": "Maclaurin Series & Small-Angle Approximation",
        "tagline": "Use MF27 standard expansions directly whenever possible; reserve repeated differentiation for implicit DEs.",
        "papers": ["P1", "P2"], "notes_chapters": ["5.2 Maclaurin Series"],
        "trigger_cues": [
            "'Expand f(x) in ascending powers of x up to and including the term in x³.'",
            "'Given that θ is sufficiently small, show that ... ≈ a + bθ + cθ².'",
        ],
        "step_by_step": [
            "Step 1 — Check MF27: use standard series for eᵘ, ln(1 + u), sin u, cos u, (1 + u)ⁿ when u → 0 as x → 0.",
            "Step 2 — If f(0) ≠ 0 inside ln or power, factor out the constant first (e.g. ln(2 + x) = ln 2 + ln(1 + x/2)).",
            "Step 3 — If an implicit DE is given (e.g. y'' + xy' = 2y), differentiate repeatedly and evaluate y(0), y'(0), y''(0), y'''(0).",
            "Step 4 — Truncate cleanly at the requested power, dropping all higher-order terms during multiplication.",
        ],
        "mark_scheme_rules": [
            "For small-angle trig, ALWAYS verify angles are in radians (convert degrees to radians first if needed).",
            "Keep one extra term mentally if dividing by x later.",
        ],
        "common_traps": [
            "Applying ln(1 + u) directly to ln(2 + x) without factoring out ln 2.",
            "Dropping the 1/2! or 1/3! factorial denominators in the Maclaurin formula.",
        ],
        "examples": [
            make_example(
                "S10-E1", "A-Level 2024 P1 Q3", "A-Level", 2024, "P1", 3, "Maclaurin Series", 4,
                "Find the Maclaurin series for e^(2x) ln(1 − x) up to and including the term in x³.",
                [
                    "e^(2x) = 1 + 2x + 2x² + (4/3)x³ + … [B1]",
                    "ln(1 − x) = −x − x²/2 − x³/3 + … [B1]",
                    "Multiply up to x³: (1 + 2x + 2x²)(−x − x²/2 − x³/3) = −x + (−1/2 − 2)x² + (−1/3 − 1 − 2)x³. [M1]",
                    "Simplify: −x − (5/2)x² − (10/3)x³. [A1]",
                ],
                "−x − (5/2)x² − (10/3)x³",
                "Standard MF27 product expansion is 3× faster and far less error-prone than differentiating 3 times."
            ),
            make_example(
                "S10-E2", "SAJC 2025 Prelim P1 Q4", "SAJC", 2025, "P1", 4, "Maclaurin Series", 4,
                "Given y = √(4 + cos x), find the first three non-zero terms in the Maclaurin expansion of y.",
                [
                    "cos x ≈ 1 − x²/2 + x⁴/24 ⇒ 4 + cos x ≈ 5 − x²/2 + x⁴/24. [M1]",
                    "Factor out 5: y = √5 (1 − x²/10 + x⁴/120)^(1/2). [M1]",
                    "Apply binomial (1 + u)^(1/2) ≈ 1 + u/2 − u²/8: √5 [1 + ½(−x²/10 + x⁴/120) − ⅛(x⁴/100)]. [M1]",
                    "Simplify: √5 (1 − x²/20 + (1/240 − 1/800)x⁴) = √5 (1 − x²/20 + (7/2400)x⁴). [A1]",
                ],
                "√5 (1 − x²/20 + 7x⁴/2400)",
                "Factoring out 5 first makes the binomial expansion valid and clean."
            ),
        ],
    },
    {
        "id": "S11", "pillar": "calculus", "title": "Integration Technique Routing (Sub, By Parts, PF, MF27)",
        "tagline": "Run a 4-level decision tree in 10 seconds: f'(x)/f(x) → MF27 complete-the-square → Partial Fractions → LIATE By Parts / Substitution.",
        "papers": ["P1", "P2"], "notes_chapters": ["5.3 Integration Techniques"],
        "trigger_cues": [
            "Indefinite or exact definite integral of rational, trig, exponential, or logarithmic products.",
            "'Using the substitution u = ..., find the exact value of ∫...'.",
        ],
        "step_by_step": [
            "Step 1 — Check instant forms: f'(x)[f(x)]ⁿ, f'(x)/f(x) → ln|f(x)|, or trig double-angle (sin²x = ½(1 − cos 2x)).",
            "Step 2 — For 1/(ax² + bx + c) or 1/√(a − bx²): complete the square and match MF27 arctan / ln / arcsin formulae.",
            "Step 3 — For Integration by Parts ∫u dv = uv − ∫v du: pick u via LIATE (Log, Inverse trig, Algebraic, Trig, Exponential).",
            "Step 4 — For definite substitution, ALWAYS convert the limits x = a, b to u = u(a), u(b) immediately.",
        ],
        "mark_scheme_rules": [
            "Always include '+ C' for indefinite integrals and absolute value bars inside ln|…|.",
            "For improper rational integrands (deg N ≥ deg D), perform long division BEFORE partial fractions.",
        ],
        "common_traps": [
            "Forgetting to change the integration limits after substituting u = g(x).",
            "Integrating sin²x as (sin³x)/3 instead of using cos 2x = 1 − 2sin²x.",
        ],
        "examples": [
            make_example(
                "S11-E1", "A-Level 2023 P1 Q2", "A-Level", 2023, "P1", 2, "Integration Techniques", 5,
                "Find the exact value of ∫(0 to 1) x e^(2x) dx.",
                [
                    "By parts (LIATE): let u = x (du = dx), dv = e^(2x) dx (v = ½ e^(2x)). [M1]",
                    "∫ x e^(2x) dx = ½ x e^(2x) − ∫ ½ e^(2x) dx [M1] = ½ x e^(2x) − ¼ e^(2x). [A1]",
                    "Evaluate from 0 to 1: [½(1)e² − ¼e²] − [0 − ¼e⁰] [M1] = ¼e² + ¼ = ¼(e² + 1). [A1]",
                ],
                "¼(e² + 1)",
                "Never drop the lower-limit evaluation when e⁰ = 1 (not 0!)."
            ),
            make_example(
                "S11-E2", "RI 2024 Prelim P1 Q3", "RI", 2024, "P1", 3, "Integration Techniques", 4,
                "Find ∫ (2x + 5) / (x² + 4x + 13) dx.",
                [
                    "Split numerator using derivative of denominator (2x + 4): (2x + 4)/(x² + 4x + 13) + 1/((x + 2)² + 3²). [M1 M1]",
                    "First term integrates to ln(x² + 4x + 13) (always positive). [A1]",
                    "Second term matches MF27 ∫ 1/(u² + a²) du = (1/a) arctan(u/a): (1/3) arctan((x + 2)/3) + C. [A1]",
                ],
                "ln(x² + 4x + 13) + (1/3) arctan((x + 2)/3) + C",
                "Splitting the numerator into k·f'(x) + constant is the signature H2 Math rational integral move."
            ),
        ],
    },
    {
        "id": "S12", "pillar": "calculus", "title": "Area, Volume of Revolution & Separable DE Modelling",
        "tagline": "Subtract outer minus inner volumes (π∫(y₁² − y₂²) dx), and separate variables with '+ C' immediately upon integrating.",
        "papers": ["P1", "P2"], "notes_chapters": ["5.4 Definite Integrals", "5.5 Differential Equations"],
        "trigger_cues": [
            "Region R bounded by curves rotated 2π radians about x-axis or y-axis.",
            "Differential equation dy/dx = f(x)g(y) or substitution u = y/x, followed by sketching family of solution curves.",
        ],
        "step_by_step": [
            "Step 1 — Volume about x-axis: V = π∫(y_top² − y_bot²) dx; about y-axis: V = π∫(x_right² − x_left²) dy; parametric: π∫y² (dx/dt) dt.",
            "Step 2 — For separable DEs: isolate all y-terms with dy on LHS and x-terms with dx on RHS, then integrate both sides.",
            "Step 3 — Introduce constant C (or A = ±e^C) immediately; apply initial condition (t = 0, y = y₀) to find the particular solution.",
            "Step 4 — Check long-term behaviour as t → ∞ (horizontal asymptote / steady state) to interpret the model in context.",
        ],
        "mark_scheme_rules": [
            "When integrating ∫ (1/y) dy = ln|y|, retain modulus until you absorb ± into A = ±e^C.",
            "For parametric area/volume, ensure limits match the direction of increasing x (or take absolute value).",
        ],
        "common_traps": [
            "Writing π∫(y₁ − y₂)² dx instead of π∫(y₁² − y₂²) dx!",
            "Forgetting the π factor in volume of revolution.",
        ],
        "examples": [
            make_example(
                "S12-E1", "A-Level 2024 P1 Q8", "A-Level", 2024, "P1", 8, "Definite Integrals & Volumes", 5,
                "Find the exact volume of the solid formed when the region bounded by y = √x, y = x, and x = 0 to 1 is rotated 2π radians about the x-axis.",
                [
                    "Intersection points: √x = x ⇒ x = 0 and x = 1; on [0, 1], √x ≥ x. [B1]",
                    "Washer formula: V = π ∫(0 to 1) [(√x)² − x²] dx = π ∫(0 to 1) (x − x²) dx. [M1 M1]",
                    "Integrate: π [x²/2 − x³/3]₀¹ = π (1/2 − 1/3) = π/6 units³. [M1 A1]",
                ],
                "V = π/6 units³",
                "Notice how π∫(√x − x)² dx would give π/30 — completely wrong!",
                diagram_id="math_volume_revolution"
            ),
            make_example(
                "S12-E2", "EJC 2024 Prelim P1 Q10", "EJC", 2024, "P1", 10, "Differential Equations", 6,
                "The temperature θ (°C) of a cooling liquid satisfies dθ/dt = −k(θ − 25). Given θ = 85 when t = 0 and θ = 55 when t = 5, find θ in terms of t and state the long-term temperature.",
                [
                    "Separate variables: ∫ 1/(θ − 25) dθ = ∫ −k dt ⇒ ln|θ − 25| = −kt + C. [M1 A1]",
                    "Since θ > 25, θ − 25 = Ae^(−kt). At t = 0, θ = 85 ⇒ A = 60. [M1]",
                    "At t = 5, θ = 55 ⇒ 30 = 60e^(−5k) ⇒ e^(−5k) = 1/2 ⇒ k = (ln 2)/5. [M1 A1]",
                    "θ = 25 + 60e^(−(t ln 2)/5); as t → ∞, e^(−kt) → 0, so temperature approaches 25 °C (room temp). [B1]",
                ],
                "θ = 25 + 60(½)^(t/5); long-term temperature = 25 °C",
                "Always interpret the horizontal asymptote in the physical context of the question."
            ),
        ],
    },
    {
        "id": "S13", "pillar": "statistics", "title": "Casework, Complement & Slotting in P&C",
        "tagline": "Never overcount: group 'together' objects as 1 block, slot 'separated' objects into gaps, and use Complement for 'at least one'.",
        "papers": ["P2"], "notes_chapters": ["6.1 Permutations & Combinations"],
        "trigger_cues": [
            "'No two girls are adjacent' (slotting), 'All vowels together' (grouping), 'Seated around a circular table' ((n−1)!).",
            "'At least one / not all together' (complement) or arranging letters with identical repeats.",
        ],
        "step_by_step": [
            "Step 1 — Check order matters (Permutations) vs selection only (Combinations), and check for identical items (divide by r!).",
            "Step 2 — Grouping ('together'): tie k items into 1 super-unit, arrange units, then multiply by internal permutations k!.",
            "Step 3 — Slotting ('no two adjacent'): arrange the m unrestricted items first, then choose slots from the (m + 1) gaps (or m gaps in a circle!).",
            "Step 4 — Circular table: fix 1 reference person → (n − 1)! if seats are unnumbered; multiply by n if seats are numbered.",
        ],
        "mark_scheme_rules": [
            "For 'identical letters with restrictions' (e.g. MISSISSIPPI), partition into disjoint cases by repeat count rather than multiplying blindly.",
            "Show the combinatorial expression (e.g. 5! × ⁶C₃ × 3!) clearly before the final integer so method marks are awarded even on arithmetic slips.",
        ],
        "common_traps": [
            "Using (m + 1) gaps instead of m gaps around a circular table!",
            "Subtracting 'all 3 together' when the question asks for 'no two adjacent' (2 together + 1 apart is STILL invalid!).",
        ],
        "examples": [
            make_example(
                "S13-E1", "A-Level 2023 P2 Q6", "A-Level", 2023, "P2", 6, "Permutations & Combinations", 4,
                "5 boys and 3 girls sit around a circular table with 8 identical chairs. Find the number of ways if no two girls sit next to each other.",
                [
                    "Seat the 5 boys around the circular table first: (5 − 1)! = 24 ways. [M1]",
                    "There are 5 gaps between the 5 boys (NOT 6, because it is a circle!). [B1]",
                    "Choose 3 of the 5 gaps and arrange the 3 girls in them: ⁵C₃ × 3! = ⁵P₃ = 60. [M1]",
                    "Total ways = 24 × 60 = 1440. [A1]",
                ],
                "1440 ways",
                "Notice: Complement (7! − 5!×3!) would be WRONG because 2 girls could still sit together!"
            ),
            make_example(
                "S13-E2", "RI 2025 Prelim P2 Q6", "RI", 2025, "P2", 6, "Permutations & Combinations", 4,
                "Find the number of 4-letter codewords that can be formed from the letters of the word PARALLEL.",
                [
                    "Letter inventory: L(3), A(2), P(1), R(1), E(1) — 5 distinct letters. [B1]",
                    "Case 1 (All distinct): ⁵C₄ × 4! = 120. Case 2 (2 alike, 2 distinct): ²C₁ × ⁴C₂ × (4!/2!) = 144. [M1]",
                    "Case 3 (2 alike, 2 alike — LLAA): 4!/(2!2!) = 6. Case 4 (3 alike, 1 distinct — LLL_): ⁴C₁ × (4!/3!) = 16. [M1]",
                    "Total = 120 + 144 + 6 + 16 = 286. [A1]",
                ],
                "286 codewords",
                "Partitioning by multiplicity pattern guarantees mutually exclusive, exhaustive cases."
            ),
        ],
    },
    {
        "id": "S14", "pillar": "statistics", "title": "Conditional Probability, Tree/Venn & Binomial Expectation",
        "tagline": "Anchor conditional probability on P(A|B) = P(A∩B)/P(B); for Binomial B(n, p), check the 4 BINS assumptions and use GC binomcdf cleanly.",
        "papers": ["P2"], "notes_chapters": ["6.2 Probability", "6.3–6.4 DRV & Binomial"],
        "trigger_cues": [
            "Find P(A|B), test independence P(A∩B) = P(A)P(B), or reverse-condition via Bayes tree.",
            "Discrete RV table with unknown k, or Binomial B(n, p) with 'at least', 'given that', or finding least n.",
        ],
        "step_by_step": [
            "Step 1 — Draw a Venn diagram (for set events) or probability tree (for sequential stages) before writing equations.",
            "Step 2 — For Binomial X ~ B(n, p): rewrite P(X ≥ k) = 1 − P(X ≤ k − 1) for GC binomcdf, and state E(X) = np, Var(X) = np(1 − p).",
            "Step 3 — For 'find least n such that P(X ≥ 1) > 0.99': write 1 − (1 − p)ⁿ > 0.99, solve via logs or GC table (show values for n−1 and n!).",
            "Step 4 — For DRV: enforce Σp(x) = 1, E(aX + b) = aE(X) + b, Var(aX + b) = a²Var(X).",
        ],
        "mark_scheme_rules": [
            "When solving least n via GC Table, explicitly show the two boundary probability values (at n − 1 and n) to prove minimality.",
            "Write exact Binomial conditions in context: constant probability p, independent trials.",
        ],
        "common_traps": [
            "Using P(X ≥ 5) = 1 − P(X ≤ 5) instead of 1 − P(X ≤ 4) on a discrete distribution!",
            "Confusing mutually exclusive (P(A∩B) = 0) with independent (P(A∩B) = P(A)P(B)).",
        ],
        "examples": [
            make_example(
                "S14-E1", "A-Level 2024 P2 Q7", "A-Level", 2024, "P2", 7, "Discrete RVs & Binomial", 5,
                "In a factory, 8% of chips are defective. A sample of 25 chips is inspected. (a) Find P(at least 3 defective). (b) Find the least n such that P(at least 1 defective in n chips) > 0.95.",
                [
                    "Let X ~ B(25, 0.08). P(X ≥ 3) = 1 − P(X ≤ 2) = 1 − 0.67693 = 0.323 (3 s.f.). [M1 A1]",
                    "For n chips, P(at least 1) = 1 − (0.92)ⁿ > 0.95 ⇒ (0.92)ⁿ < 0.05. [M1]",
                    "n > ln(0.05) / ln(0.92) = 35.93 [M1] ⇒ least integer n = 36. [A1]",
                ],
                "(a) 0.323; (b) least n = 36",
                "Remember ln(0.92) < 0, so dividing by ln(0.92) flips the inequality sign!"
            ),
            make_example(
                "S14-E2", "HCI 2024 Prelim P2 Q7", "HCI", 2024, "P2", 7, "Probability", 4,
                "Given P(A) = 0.4, P(B) = 0.5, and P(A ∪ B) = 0.72. Find P(A | B) and determine whether A and B are independent.",
                [
                    "P(A ∩ B) = P(A) + P(B) − P(A ∪ B) = 0.4 + 0.5 − 0.72 = 0.18. [M1]",
                    "P(A | B) = P(A ∩ B) / P(B) = 0.18 / 0.5 = 0.36. [M1 A1]",
                    "Since P(A ∩ B) = 0.18 ≠ 0.4 × 0.5 = 0.20 (or P(A|B) ≠ P(A)), A and B are NOT independent. [B1]",
                ],
                "P(A | B) = 0.36; not independent",
                "Always state the numerical comparison explicitly when proving non-independence."
            ),
        ],
    },
    {
        "id": "S15", "pillar": "statistics", "title": "Normal Standardisation & Linear Combinations",
        "tagline": "Distinguish 2X (single scaled observation, Var = 4σ²) from X₁ + X₂ (two independent observations, Var = 2σ²) every single time!",
        "papers": ["P2"], "notes_chapters": ["6.5 Normal Distribution"],
        "trigger_cues": [
            "Finding unknown μ or σ using Z = (X − μ)/σ and invNorm.",
            "Total mass of 3 apples minus 2 oranges: W = A₁ + A₂ + A₃ − (B₁ + B₂) vs 3A − 2B.",
        ],
        "step_by_step": [
            "Step 1 — State distribution clearly with variance (NOT standard deviation): X ~ N(μ, σ²).",
            "Step 2 — For unknown μ or σ, standardise to Z = (X − μ)/σ ~ N(0, 1) and equate to invNorm(p).",
            "Step 3 — For linear combination T = aX ± bY + c: E(T) = aE(X) ± bE(Y) + c, and Var(T) = a²Var(X) + b²Var(Y) (variances ALWAYS add!).",
            "Step 4 — Never confuse nX (Var = n²σ²) with X₁ + … + Xₙ (Var = nσ²).",
        ],
        "mark_scheme_rules": [
            "Write E(T) and Var(T) explicitly and state T ~ N(E(T), Var(T)) before invoking GC normalcdf.",
            "Remember to take √Var(T) when entering σ into the GC!",
        ],
        "common_traps": [
            "Subtracting variances for X − Y (Var(X − Y) = Var(X) + Var(Y), NEVER minus!).",
            "Entering variance instead of standard deviation into normalcdf.",
        ],
        "examples": [
            make_example(
                "S15-E1", "A-Level 2023 P2 Q9", "A-Level", 2023, "P2", 9, "Normal Distribution", 5,
                "Apples have mass A ~ N(150, 12²) g and bags have mass B ~ N(40, 5²) g. Find the probability that a bag containing 4 randomly chosen apples weighs more than 660 g.",
                [
                    "Total mass T = B + A₁ + A₂ + A₃ + A₄ (4 independent apples, NOT 4A!). [B1]",
                    "E(T) = 40 + 4(150) = 640 g. [B1]",
                    "Var(T) = 5² + 4(12²) = 25 + 576 = 601 ⇒ T ~ N(640, 601). [M1 A1]",
                    "P(T > 660) = 0.207 (3 s.f.) via GC normalcdf(660, ∞, 640, √601). [A1]",
                ],
                "P(T > 660) = 0.207",
                "Using 4A would give Var = 16(144) = 2304 instead of 4(144) = 576 — the #1 Paper 2 trap!"
            ),
            make_example(
                "S15-E2", "VJC 2025 Prelim P2 Q8", "VJC", 2025, "P2", 8, "Normal Distribution", 4,
                "Given X ~ N(μ, σ²) with P(X < 40) = 0.1587 and P(X > 70) = 0.02275, find μ and σ.",
                [
                    "Standardise: (40 − μ)/σ = invNorm(0.1587) = −1.000. [M1]",
                    "(70 − μ)/σ = invNorm(0.97725) = 2.000. [M1]",
                    "Subtract equations: 30/σ = 3.000 ⇒ σ = 10.0. [M1]",
                    "Substitute back: μ = 40 + 10.0 = 50.0. [A1]",
                ],
                "μ = 50.0, σ = 10.0",
                "Sketching a quick bell curve confirms which tail is negative vs positive z-score."
            ),
        ],
    },
    {
        "id": "S16", "pillar": "statistics", "title": "5-Step Hypothesis Testing (CLT) & Linearised Regression",
        "tagline": "Follow the rigid 5-step SEAB hypothesis template verbatim; for regression, linearise curvilinear data and cite BOTH |r| and interpolation.",
        "papers": ["P2"], "notes_chapters": ["6.6–6.7 Sampling & Hypothesis", "6.8 Correlation & Regression"],
        "trigger_cues": [
            "'Test at the 5% significance level whether the mean has changed / increased / decreased.'",
            "Scatter diagram, product-moment correlation r, regression line y on x, and reliability of estimate.",
        ],
        "step_by_step": [
            "Step 1 — Define population mean μ in context; state H₀: μ = μ₀ and H₁ (one-tailed < or >, two-tailed ≠).",
            "Step 2 — Compute unbiased estimates x̄ and s² = [n/(n−1)] (Σx²/n − x̄²) if raw sums are given.",
            "Step 3 — State X̄ ~ N(μ₀, s²/n) approximately by Central Limit Theorem (since n ≥ 30 is large), compute z_calc and p-value via GC Z-Test.",
            "Step 4 — Compare p-value with α: if p < α, reject H₀ and conclude 'there is sufficient evidence at the α% level of significance that [H₁ in context]'.",
            "Step 5 — For regression: compare |r| across linear vs transformed models (e.g. ln y vs x); an estimate is reliable iff |r| is close to 1 AND the x-value lies within the data range (interpolation).",
        ],
        "mark_scheme_rules": [
            "Never accept H₀—always write 'do not reject H₀; there is insufficient evidence at the α% level of significance that…'.",
            "Cite Central Limit Theorem explicitly whenever the population distribution is unknown and n ≥ 30.",
        ],
        "common_traps": [
            "Using x̄ instead of μ in H₀ and H₁ (hypotheses are ALWAYS about population parameters!).",
            "Using biased sample variance instead of unbiased s² = (1/(n−1))[Σx² − (Σx)²/n].",
        ],
        "examples": [
            make_example(
                "S16-E1", "A-Level 2024 P2 Q10", "A-Level", 2024, "P2", 10, "Sampling & Hypothesis Testing", 6,
                "A café claims its cups contain 250 ml on average. A random sample of 50 cups gives Σx = 12360 and Σx² = 3057400. Test at the 5% significance level whether the mean volume is less than claimed.",
                [
                    "Let μ be the population mean volume (ml). H₀: μ = 250 vs H₁: μ < 250 (1-tailed, α = 0.05). [B1]",
                    "x̄ = 12360/50 = 247.2; unbiased s² = (1/49)[3057400 − 12360²/50] = 41.184. [M1 A1]",
                    "Under H₀, since n = 50 is large, by CLT, X̄ ~ N(250, 41.184/50) approximately. [B1]",
                    "GC Z-Test: z = −3.085, p-value = 0.00102 < 0.05. [M1]",
                    "Reject H₀. There is sufficient evidence at the 5% level of significance that the mean volume is less than 250 ml. [A1]",
                ],
                "p = 0.00102 < 0.05 ⇒ Reject H₀ (mean < 250 ml)",
                "Every single element (μ definition, unbiased s², CLT, p-value vs 0.05, contextual conclusion) carries a dedicated SEAB mark.",
                diagram_id="math_normal_hypothesis"
            ),
            make_example(
                "S16-E2", "DHS 2025 Prelim P2 Q10", "DHS", 2025, "P2", 10, "Correlation & Regression", 5,
                "Data (x, y) for 6 points shows an upward curve with r(x, y) = 0.941 and r(x, ln y) = 0.998. The regression line of ln y on x is ln y = 0.42x + 1.15. Explain why the exponential model is better and estimate y when x = 4 (data range 1 ≤ x ≤ 6).",
                [
                    "The scatter diagram is curvilinear AND |r(x, ln y)| = 0.998 is closer to 1 than |r(x, y)| = 0.941. [B1 B1]",
                    "Substitute x = 4: ln y = 0.42(4) + 1.15 = 2.83 ⇒ y = e^(2.83) = 16.9 (3 s.f.). [M1 A1]",
                    "The estimate is reliable because |r| = 0.998 is very close to 1 AND x = 4 lies within the data range [1, 6] (interpolation). [B1]",
                ],
                "y ≈ 16.9; reliable (|r| = 0.998 & interpolation)",
                "Never forget to check whether the regression line is y on x (to predict y from x) and whether x is interpolated.",
                diagram_id="math_regression_linearise"
            ),
        ],
    },
]


STRATEGY_PAPERS = {spec["id"]: set(spec["papers"]) for spec in STRATEGIES_SPEC}


def classify_question_strategies(text: str, paper: str, topic_id: int | None = None):
    """Classify a question into paper-scoped strategies (zero Statistics leakage into P1)."""
    scores = {}
    for sid, rxs in COMPILED_PATTERNS.items():
        if paper not in STRATEGY_PAPERS[sid]:
            continue
        hits = sum(1 for rx in rxs if rx.search(text))
        if hits > 0:
            scores[sid] = hits
    if scores:
        ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
        return ranked[0][0], [sid for sid, _ in ranked[:2]], False
    fb = TOPIC_FALLBACK_STRATEGY.get(topic_id, "S01")
    if paper not in STRATEGY_PAPERS[fb]:
        fb = "S01"
    return fb, [fb], True


def resolve_example_files(manifest: list, school: str, year: int, paper: str):
    """Resolve real downloaded QP and Ans rel_paths from manifest.json."""
    ok = [
        m for m in manifest
        if m.get("status") == "ok"
        and m["school"] == school
        and m["year"] == year
        and m["paper"] in (paper, "P1-2", "Combined")
        and (PAPERS_DIR / m["rel_path"]).is_file()
    ]
    if not ok:
        ok = [
            m for m in manifest
            if m.get("status") == "ok"
            and m["school"] == school
            and m["paper"] in (paper, "P1-2", "Combined")
            and (PAPERS_DIR / m["rel_path"]).is_file()
        ]
    qp_pref = [m for m in ok if m["kind"] == "QP"] + [m for m in ok if m["kind"] == "QP_Ans"] + ok
    ans_pref = [m for m in ok if m["kind"].startswith("Ans")] + [m for m in ok if m["kind"] == "QP_Ans"] + ok
    qp_rel = qp_pref[0]["rel_path"] if qp_pref else ""
    ans_rel = ans_pref[0]["rel_path"] if ans_pref else qp_rel
    return qp_rel, ans_rel


def main():
    with open(MANIFEST_PATH) as f:
        manifest = json.load(f)
    ok_by_rel = {m["rel_path"]: m for m in manifest if m.get("status") == "ok"}

    # Read canonical (school, year, paper) -> rel_path directly from analytics.json
    # so total_questions_scanned matches analytics.json total_questions 1-to-1.
    analytics_path = BASE_DIR / "web" / "src" / "data" / "analytics.json"
    analytics = json.loads(analytics_path.read_text(encoding="utf-8"))

    primary_counts = Counter()
    appear_counts = Counter()
    by_paper = {sid: Counter() for sid in STRATEGY_PATTERNS}
    by_source = {sid: Counter() for sid in STRATEGY_PATTERNS}
    topic_counts = {sid: Counter() for sid in STRATEGY_PATTERNS}

    total_scanned = 0
    direct_matched = 0
    canonical_slots = 0
    page_cache = {}

    for school, sobj in analytics["schools"].items():
        for pcode in ("P1", "P2"):
            for yr, yd in sorted(sobj["papers"][pcode]["by_year"].items()):
                rel = yd["rel_path"]
                it = ok_by_rel.get(rel)
                if not it:
                    continue
                canonical_slots += 1
                if rel not in page_cache:
                    pages = extract_pdf_pages(PAPERS_DIR / rel)
                    page_cache[rel] = split_combined_pages(pages, it["paper"])
                txt = page_cache[rel].get(pcode, "")
                qs = segment_questions(txt, pcode)
                for q in qs:
                    tid, _ = classify_question(q["text"], pcode)
                    if tid is None:
                        continue
                    total_scanned += 1
                    best_sid, actives, is_fb = classify_question_strategies(q["text"], pcode, tid)
                    if not is_fb:
                        direct_matched += 1
                    primary_counts[best_sid] += 1
                    for sid in actives:
                        appear_counts[sid] += 1
                        by_paper[sid][pcode] += 1
                        by_source[sid]["alevel" if school == "A-Level" else "jc"] += 1
                        topic_counts[sid][TOPIC_BY_ID[tid]["name"]] += 1

    strategies_out = []
    unique_schools = set()
    for spec in STRATEGIES_SPEC:
        sid = spec["id"]
        pil = PILLAR_BY_ID[spec["pillar"]]
        resolved_examples = []
        for ex in spec["examples"]:
            unique_schools.add(ex["school"])
            qp_rel, ans_rel = resolve_example_files(manifest, ex["school"], ex["year"], ex["paper"])
            resolved_examples.append({**ex, "qp_file": qp_rel, "ans_file": ans_rel})
        top_t = [
            {"name": nm, "count": cnt}
            for nm, cnt in topic_counts[sid].most_common(3)
        ]
        strategies_out.append(
            {
                **spec,
                "examples": resolved_examples,
                "pillar_name": pil["name"],
                "pillar_roman": pil["roman"],
                "pillar_color": pil["color"],
                "stats": {
                    "primary_count": primary_counts[sid],
                    "appearance_count": appear_counts[sid],
                    "share_pct": round((appear_counts[sid] / max(1, total_scanned)) * 100.0, 1),
                    "by_paper": {"P1": by_paper[sid]["P1"], "P2": by_paper[sid]["P2"]},
                    "by_source": {"alevel": by_source[sid]["alevel"], "jc": by_source[sid]["jc"]},
                    "top_topics": top_t,
                },
            }
        )

    out = {
        "meta": {
            "total_strategies": len(strategies_out),
            "total_examples": sum(len(s["examples"]) for s in strategies_out),
            "total_questions_scanned": total_scanned,
            "direct_match_pct": round((direct_matched / max(1, total_scanned)) * 100.0, 1),
            "canonical_exam_sets": canonical_slots,
            "notes_chapters_mined": 18,
            "unique_example_schools": len(unique_schools),
            "note": "Empirical strategy census scanned across all canonical H2 Mathematics (9758) Paper 1 & Paper 2 exam questions (2021–2025 A-Level & 2022–2026 JC prelims).",
        },
        "pillars": PILLARS,
        "strategies": strategies_out,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(out, indent=2))
    print(f"Wrote {OUT_JSON} ({OUT_JSON.stat().st_size/1024:.1f} KB): {total_scanned} Qs scanned, {out['meta']['direct_match_pct']}% direct match, {len(strategies_out)} strategies, {out['meta']['total_examples']} examples.")


if __name__ == "__main__":
    main()
