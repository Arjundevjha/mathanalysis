"use client";

import React from "react";
import type { StrategyDiagramId } from "@/types/strategies";

interface StrategyDiagramProps {
  id: StrategyDiagramId;
}

export function StrategyDiagram({ id }: StrategyDiagramProps) {
  switch (id) {
    case "math_rational_asymptotes":
      return (
        <figure data-diagram-id={id} className="my-3 rounded-lg border border-[var(--line)] bg-[#fcfbf8] p-3">
          <svg viewBox="0 0 460 190" className="mx-auto w-full max-w-[460px]" role="img" aria-label="Rational function with vertical and oblique asymptotes">
            {/* Axes */}
            <line x1="30" y1="100" x2="430" y2="100" stroke="#16130d" strokeWidth="1.2" />
            <line x1="210" y1="16" x2="210" y2="176" stroke="#16130d" strokeWidth="1.2" />
            <text x="424" y="94" fontSize="10" fontFamily="monospace" fill="#16130d">x</text>
            <text x="216" y="24" fontSize="10" fontFamily="monospace" fill="#16130d">y</text>

            {/* Vertical asymptote x = a */}
            <line x1="260" y1="16" x2="260" y2="176" stroke="#1F7A9E" strokeWidth="1.4" strokeDasharray="4 3" />
            <text x="266" y="28" fontSize="9.5" fontFamily="monospace" fill="#1F7A9E" fontWeight="700">x = a (VA)</text>

            {/* Oblique asymptote y = mx + c */}
            <line x1="60" y1="170" x2="410" y2="26" stroke="#5C8534" strokeWidth="1.4" strokeDasharray="4 3" />
            <text x="348" y="34" fontSize="9.5" fontFamily="monospace" fill="#5C8534" fontWeight="700">y = mx + c (OA)</text>

            {/* Left branch */}
            <path d="M 62 162 Q 190 114, 224 128 Q 248 140, 255 174" fill="none" stroke="#8c1d2f" strokeWidth="2.2" />
            {/* Right branch */}
            <path d="M 266 18 Q 274 52, 298 62 Q 332 72, 412 32" fill="none" stroke="#8c1d2f" strokeWidth="2.2" />

            {/* Turning points */}
            <circle cx="216" cy="126" r="3.5" fill="#8c1d2f" />
            <circle cx="304" cy="64" r="3.5" fill="#8c1d2f" />
            <text x="165" y="142" fontSize="9" fontFamily="monospace" fill="#8c1d2f">Local Max</text>
            <text x="312" y="76" fontSize="9" fontFamily="monospace" fill="#8c1d2f">Local Min</text>
          </svg>
          <figcaption className="mt-1 text-center font-mono text-[10px] text-[var(--ink-3)]">
            Long-divide improper rationals first: y = mx + c + k/(x−a). Label all asymptotes, axial intercepts, and stationary points.
          </figcaption>
        </figure>
      );

    case "math_3d_foot_perp":
      return (
        <figure data-diagram-id={id} className="my-3 rounded-lg border border-[var(--line)] bg-[#fcfbf8] p-3">
          <svg viewBox="0 0 460 190" className="mx-auto w-full max-w-[460px]" role="img" aria-label="3D Foot of Perpendicular and Reflection in a Plane">
            {/* Plane parallelogram */}
            <polygon points="60,115 170,70 400,70 290,115" fill="#f4f1ea" stroke="#16130d" strokeWidth="1.3" />
            <text x="355" y="84" fontSize="10" fontFamily="monospace" fill="#5e574d" fontWeight="700">Plane π: r·n = d</text>

            {/* Point P above plane */}
            <circle cx="220" cy="24" r="4" fill="#8c1d2f" />
            <text x="230" y="27" fontSize="10.5" fontFamily="monospace" fill="#8c1d2f" fontWeight="700">P (p)</text>

            {/* Foot F on plane */}
            <circle cx="220" cy="94" r="4" fill="#1F7A9E" />
            <text x="230" y="99" fontSize="10.5" fontFamily="monospace" fill="#1F7A9E" fontWeight="700">F = p + λn</text>

            {/* Reflection P' below plane */}
            <circle cx="220" cy="164" r="4" fill="#5C8534" />
            <text x="230" y="168" fontSize="10.5" fontFamily="monospace" fill="#5C8534" fontWeight="700">P&apos; = 2OF − OP</text>

            {/* Normal line P -> F -> P' */}
            <line x1="220" y1="24" x2="220" y2="94" stroke="#8c1d2f" strokeWidth="1.8" />
            <line x1="220" y1="94" x2="220" y2="164" stroke="#5C8534" strokeWidth="1.6" strokeDasharray="4 3" />

            {/* Right angle mark */}
            <polyline points="220,82 232,82 232,94" fill="none" stroke="#16130d" strokeWidth="1.1" />
          </svg>
          <figcaption className="mt-1 text-center font-mono text-[10px] text-[var(--ink-3)]">
            Parameterise OF = p + λn, substitute into r·n = d to solve λ, then use midpoint theorem OP&apos; = 2OF − OP.
          </figcaption>
        </figure>
      );

    case "math_argand_locus":
      return (
        <figure data-diagram-id={id} className="my-3 rounded-lg border border-[var(--line)] bg-[#fcfbf8] p-3">
          <svg viewBox="0 0 460 190" className="mx-auto w-full max-w-[460px]" role="img" aria-label="Argand Diagram Circle and Half-line Locus">
            {/* Axes */}
            <line x1="40" y1="145" x2="420" y2="145" stroke="#16130d" strokeWidth="1.2" />
            <line x1="120" y1="16" x2="120" y2="174" stroke="#16130d" strokeWidth="1.2" />
            <text x="414" y="139" fontSize="10" fontFamily="monospace" fill="#16130d">Re(z)</text>
            <text x="126" y="24" fontSize="10" fontFamily="monospace" fill="#16130d">Im(z)</text>

            {/* Circle |z - c| = r */}
            <circle cx="275" cy="82" r="46" fill="#8c1d2f" fillOpacity="0.09" stroke="#8c1d2f" strokeWidth="2" />
            <circle cx="275" cy="82" r="3" fill="#8c1d2f" />
            <text x="282" y="80" fontSize="9.5" fontFamily="monospace" fill="#8c1d2f" fontWeight="700">C(a, b), r</text>

            {/* Half-line arg(z - z0) = θ */}
            <circle cx="120" cy="145" r="3.5" fill="#ffffff" stroke="#1F7A9E" strokeWidth="1.8" />
            <line x1="123" y1="143" x2="365" y2="28" stroke="#1F7A9E" strokeWidth="2" />
            <text x="330" y="24" fontSize="9.5" fontFamily="monospace" fill="#1F7A9E" fontWeight="700">arg(z) = θ</text>

            {/* Tangent from origin to circle for min/max arg */}
            <line x1="120" y1="145" x2="255" y2="41" stroke="#5C8534" strokeWidth="1.3" strokeDasharray="4 3" />
            <text x="180" y="74" fontSize="9.5" fontFamily="monospace" fill="#5C8534" fontWeight="600">max arg(z)</text>
          </svg>
          <figcaption className="mt-1 text-center font-mono text-[10px] text-[var(--ink-3)]">
            Use right-angled trigonometry from the origin to circle centre C: |z|_min = OC − r, |z|_max = OC + r, sin α = r / OC.
          </figcaption>
        </figure>
      );

    case "math_volume_revolution":
      return (
        <figure data-diagram-id={id} className="my-3 rounded-lg border border-[var(--line)] bg-[#fcfbf8] p-3">
          <svg viewBox="0 0 460 185" className="mx-auto w-full max-w-[460px]" role="img" aria-label="Volume of revolution washer method">
            <line x1="40" y1="145" x2="420" y2="145" stroke="#16130d" strokeWidth="1.3" />
            <line x1="64" y1="16" x2="64" y2="170" stroke="#16130d" strokeWidth="1.3" />
            {/* Shaded region between upper and lower curve */}
            <path d="M 120 110 Q 220 35, 340 46 L 340 102 Q 230 92, 120 110 Z" fill="#1F7A9E" fillOpacity="0.18" stroke="#1F7A9E" strokeWidth="1.8" />
            {/* Vertical slice dx */}
            <rect x="226" y="54" width="12" height="44" fill="#8c1d2f" fillOpacity="0.28" stroke="#8c1d2f" strokeWidth="1.2" />
            <line x1="120" y1="110" x2="120" y2="145" stroke="#5e574d" strokeDasharray="3 3" />
            <line x1="340" y1="46" x2="340" y2="145" stroke="#5e574d" strokeDasharray="3 3" />
            <text x="120" y="160" textAnchor="middle" fontSize="10" fontFamily="monospace" fill="#16130d">a</text>
            <text x="340" y="160" textAnchor="middle" fontSize="10" fontFamily="monospace" fill="#16130d">b</text>
            <text x="232" y="34" textAnchor="middle" fontSize="10" fontFamily="monospace" fill="#8c1d2f" fontWeight="700">
              V = π ∫ₐᵇ (y_top² − y_bot²) dx
            </text>
          </svg>
          <figcaption className="mt-1 text-center font-mono text-[10px] text-[var(--ink-3)]">
            Never square the difference! Always subtract outer volume minus inner volume: π∫(y₁² − y₂²) dx (or π∫x² dy about y-axis).
          </figcaption>
        </figure>
      );

    case "math_normal_hypothesis":
      return (
        <figure data-diagram-id={id} className="my-3 rounded-lg border border-[var(--line)] bg-[#fcfbf8] p-3">
          <svg viewBox="0 0 460 185" className="mx-auto w-full max-w-[460px]" role="img" aria-label="Normal distribution hypothesis test rejection region">
            <line x1="36" y1="146" x2="424" y2="146" stroke="#16130d" strokeWidth="1.3" />
            {/* Bell curve */}
            <path
              d="M 44 145 C 100 144, 145 128, 175 78 C 198 40, 214 26, 230 26 C 246 26, 262 40, 285 78 C 315 128, 360 144, 416 145"
              fill="none"
              stroke="#16130d"
              strokeWidth="2"
            />
            {/* Right tail rejection region */}
            <path
              d="M 326 146 L 326 124 C 350 138, 380 144, 416 145 L 416 146 Z"
              fill="#8c1d2f"
              fillOpacity="0.32"
            />
            <line x1="230" y1="26" x2="230" y2="146" stroke="#5e574d" strokeDasharray="3 3" />
            <line x1="326" y1="62" x2="326" y2="146" stroke="#8c1d2f" strokeWidth="1.5" strokeDasharray="4 2" />
            <text x="230" y="162" textAnchor="middle" fontSize="10" fontFamily="monospace" fill="#16130d">μ₀ (under H₀)</text>
            <text x="326" y="162" textAnchor="middle" fontSize="10" fontFamily="monospace" fill="#8c1d2f" fontWeight="700">z_crit</text>
            <text x="366" y="114" textAnchor="middle" fontSize="9.5" fontFamily="monospace" fill="#8c1d2f" fontWeight="700">α (Reject H₀)</text>
          </svg>
          <figcaption className="mt-1 text-center font-mono text-[10px] text-[var(--ink-3)]">
            5-step SEAB template: Define μ → State H₀, H₁ → Test stat Z ~ N(0,1) (cite CLT if n ≥ 30) → p-value vs α → Conclude in context.
          </figcaption>
        </figure>
      );

    case "math_regression_linearise":
      return (
        <figure data-diagram-id={id} className="my-3 rounded-lg border border-[var(--line)] bg-[#fcfbf8] p-3">
          <svg viewBox="0 0 460 185" className="mx-auto w-full max-w-[460px]" role="img" aria-label="Curvilinear scatter vs linearised regression">
            {/* Left panel: curvilinear */}
            <line x1="34" y1="150" x2="205" y2="150" stroke="#16130d" strokeWidth="1.2" />
            <line x1="34" y1="150" x2="34" y2="28" stroke="#16130d" strokeWidth="1.2" />
            <path d="M 48 138 Q 115 128, 192 42" fill="none" stroke="#B08A2E" strokeWidth="1.8" strokeDasharray="4 3" />
            {[[54,136],[82,126],[112,110],[142,88],[172,60],[190,44]].map(([cx,cy],i) => (
              <circle key={i} cx={cx} cy={cy} r="3" fill="#1F7A9E" />
            ))}
            <text x="120" y="168" textAnchor="middle" fontSize="9.5" fontFamily="monospace" fill="#16130d">y vs x (curvilinear)</text>

            {/* Arrow */}
            <text x="230" y="95" textAnchor="middle" fontSize="12" fontFamily="monospace" fill="#8c1d2f" fontWeight="700">ln y →</text>

            {/* Right panel: linearised */}
            <line x1="258" y1="150" x2="430" y2="150" stroke="#16130d" strokeWidth="1.2" />
            <line x1="258" y1="150" x2="258" y2="28" stroke="#16130d" strokeWidth="1.2" />
            <line x1="272" y1="138" x2="418" y2="40" stroke="#8c1d2f" strokeWidth="2" />
            {[[278,134],[306,115],[334,96],[362,78],[390,59],[412,44]].map(([cx,cy],i) => (
              <circle key={i} cx={cx} cy={cy} r="3" fill="#8c1d2f" />
            ))}
            <text x="344" y="168" textAnchor="middle" fontSize="9.5" fontFamily="monospace" fill="#8c1d2f" fontWeight="700">ln y vs x (|r| ≈ 0.998)</text>
          </svg>
          <figcaption className="mt-1 text-center font-mono text-[10px] text-[var(--ink-3)]">
            Compare |r| closer to 1 for transformed model; state interpolation (within data range) + strong |r| for reliability.
          </figcaption>
        </figure>
      );
  }
}
