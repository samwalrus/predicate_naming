"""Generate reproducible TikZ/pgfplots vector figure sources from Phase 2 & 3 JSON reports."""

from __future__ import annotations

import json
import statistics
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = REPO_ROOT / "results"
FIG_DIR = REPO_ROOT / "paper" / "figures"


def _load(name: str) -> dict[str, Any]:
    return json.loads((RESULTS_DIR / name).read_text(encoding="utf-8"))


def _mean_bench_b_tokens(report: dict[str, Any], system: str) -> float:
    names = [d["predicted_name"] for d in report["benchmark_b"][system]["details"]]
    non_art = [n for n in names if not n.startswith("artifact_")]
    return round(statistics.mean(len(n.split("_")) for n in non_art), 2) if non_art else 0.0


def build_fig1_architecture() -> str:
    return r"""\begin{tikzpicture}[
  node distance=5.5mm and 6mm,
  font=\footnotesize,
  box/.style={rectangle, rounded corners=3pt, draw=slate!70, fill=slate!5,
              align=center, minimum height=9mm, inner sep=4pt},
  gate/.style={rectangle, rounded corners=3pt, draw=accent!80, fill=accent!8,
               align=center, minimum height=9mm, inner sep=4pt},
  warn/.style={rectangle, rounded corners=3pt, draw=crimson!80, fill=crimson!8,
               align=center, minimum height=8mm, inner sep=4pt},
  llm/.style={rectangle, rounded corners=3pt, draw=amber!85!black, fill=amber!12,
              align=center, minimum height=9mm, inner sep=4pt},
  outbox/.style={rectangle, rounded corners=3pt, draw=forest!80, fill=forest!8,
                 align=center, minimum height=9mm, inner sep=4pt},
  arr/.style={-{Stealth[length=2.2mm]}, thick, draw=slate!75}
]
% Row 1: Input -> Meta Analyzer -> Gate 1
\node[box, text width=28mm] (inp) {\textbf{Raw ILP Output}\\ \texttt{inv1(A,B)} + \texttt{bias.pl}};
\node[gate, right=of inp, text width=34mm] (meta) {\textbf{Symbolic Meta-Analyzer}\\ Types, OWL~2~RL, \texttt{inverseOf},\\ BFO Clashes, Consequences};
\node[gate, right=of meta, text width=28mm] (g1) {\textbf{Gate 1: BFO Gate}\\ Artifact?\\ (Type clash / overfit)};
\node[warn, right=of g1, text width=30mm] (abstain) {\textbf{Honest}\\ \textbf{Abstention}\\ \texttt{artifact\_*}\\ + BFO Warning};

% Row 2: Gate 2 (Functorial) -> LLM -> Reflect -> Gate 3
\node[gate, below=9mm of g1, text width=30mm] (g2a) {\textbf{Gate 2a: Canonicalize}\\ Align reversed \texttt{inv\_k}\\ to forward BK order};
\node[llm, left=of g2a, text width=33mm] (llm) {\textbf{Joint Namer (LLM / 0-LLM)}\\ Feitelson 3-step scaffold,\\ Triska \texttt{arg1\_arg2}, singletons \texttt{\_}};
\node[gate, left=of llm, text width=29mm] (g2b) {\textbf{Gate 2b + Gate 3}\\ Functorial Reflect +\\ BFO Var-Type Guard};

% Row 3: Dual OBO/BFO output
\node[outbox, below=9mm of llm, text width=62mm] (keyout) {\textbf{Dual Output (OBO/BFO Entry)}\\
  \textbf{1. Short Key + Executable Prolog:} \texttt{role\_user(Role, User)}\\
  \textbf{2. Deterministic LE Gloss:} AST $\to$ Controlled English\\
  (\emph{Zero-Ontology} or optional \emph{Micro-Ontology} templates)};

\draw[arr] (inp) -- (meta);
\draw[arr] (meta) -- (g1);
\draw[arr] (g1) -- node[above, font=\scriptsize] {Yes} (abstain);
\draw[arr] (g1) -- node[right, font=\scriptsize] {Coherent} (g2a);
\draw[arr] (g2a) -- (llm);
\draw[arr] (llm) -- (g2b);
\draw[arr] (g2b.south) |- (keyout.west);
\draw[arr, dashed] (abstain.south) |- (keyout.east);
\end{tikzpicture}
"""


def build_fig2_kemp_regier(
    r7: dict[str, Any],
    r14: dict[str, Any],
    rle: dict[str, Any],
) -> str:
    pts = [
        ("Raw ILP", _mean_bench_b_tokens(r14, "raw_ilp"), r14["tier2_roundtrip_b"]["raw_ilp"]["summary"]["mean_f1"], "slate", "square*", "below right"),
        ("PO-7B", _mean_bench_b_tokens(r7, "predicate_only"), r7["tier2_roundtrip_b"]["predicate_only"]["summary"]["mean_f1"], "crimson", "triangle*", "below right"),
        ("JR-7B", _mean_bench_b_tokens(r7, "joint_relational"), r7["tier2_roundtrip_b"]["joint_relational"]["summary"]["mean_f1"], "crimson", "o", "below left"),
        ("PO-14B", _mean_bench_b_tokens(r14, "predicate_only"), r14["tier2_roundtrip_b"]["predicate_only"]["summary"]["mean_f1"], "amber!85!black", "triangle*", "below right"),
        ("JL-14B", _mean_bench_b_tokens(r14, "joint_lexical"), r14["tier2_roundtrip_b"]["joint_lexical"]["summary"]["mean_f1"], "amber!85!black", "diamond*", "above left"),
        ("JR-14B", _mean_bench_b_tokens(r14, "joint_relational"), r14["tier2_roundtrip_b"]["joint_relational"]["summary"]["mean_f1"], "amber!85!black", "o", "left"),
        ("NS-7B", _mean_bench_b_tokens(r7, "neuro_symbolic_guarded"), r7["tier2_roundtrip_b"]["neuro_symbolic_guarded"]["summary"]["mean_f1"], "accent", "pentagon*", "below right"),
        ("NS-14B (Key)", _mean_bench_b_tokens(r14, "neuro_symbolic_guarded"), r14["tier2_roundtrip_b"]["neuro_symbolic_guarded"]["summary"]["mean_f1"], "accent", "*", "below right"),
        ("Symbolic (0-LLM)", _mean_bench_b_tokens(r14, "symbolic_relational"), r14["tier2_roundtrip_b"]["symbolic_relational"]["summary"]["mean_f1"], "forest", "square*", "above"),
        ("NS-14B + LE Gloss", _mean_bench_b_tokens(r14, "neuro_symbolic_guarded"), rle["summary"]["mean_f1"], "forest!80!black", "star", "left"),
    ]
    # Build scatter plot commands
    plot_lines: list[str] = []
    # Dashed key-only Pareto frontier through Raw -> JL-14B -> NS-14B -> Symbolic
    p_raw = (pts[0][1], pts[0][2])
    p_jl14 = (pts[4][1], pts[4][2])
    p_ns14 = (pts[7][1], pts[7][2])
    p_sym = (pts[8][1], pts[8][2])
    plot_lines.append(
        f"\\addplot[dashed, thick, draw=slate!55] coordinates {{"
        f"({p_raw[0]},{p_raw[1]:.4f}) ({p_jl14[0]},{p_jl14[1]:.4f}) "
        f"({p_ns14[0]},{p_ns14[1]:.4f}) ({p_sym[0]},{p_sym[1]:.4f})}};"
    )
    # Vertical arrow from NS-14B (Key) up to NS-14B + LE Gloss
    p_le = (pts[9][1], pts[9][2])
    plot_lines.append(
        f"\\draw[-{{Stealth[length=2.3mm]}}, thick, forest!80!black] "
        f"(axis cs:{p_ns14[0]},{p_ns14[1] + 0.02:.4f}) -- "
        f"node[left=2pt, font=\\scriptsize, text=forest!80!black] {{+LE Gloss}} "
        f"(axis cs:{p_le[0]},{p_le[1] - 0.025:.4f});"
    )
    for label, x, y, color, mark, anchor in pts:
        ms = "3.4pt" if mark == "star" else "2.7pt"
        plot_lines.append(
            f"\\addplot[only marks, mark={mark}, mark size={ms}, color={color}] "
            f"coordinates {{({x},{y:.4f})}};"
        )
        plot_lines.append(
            f"\\node[font=\\scriptsize, {anchor}=2pt, text={color}] "
            f"at (axis cs:{x},{y:.4f}) {{{label}}};"
        )

    body = "\n".join(plot_lines)
    return rf"""\begin{{tikzpicture}}
\begin{{axis}}[
  width=0.92\textwidth,
  height=6.6cm,
  xlabel={{Mean Predicate Key Complexity (sub-tokens on coherent Benchmark B predicates)}},
  ylabel={{Tier 2 Blind Round-Trip F1 (SWI-Prolog)}},
  xmin=0.6, xmax=6.4,
  ymin=0.10, ymax=1.08,
  grid=both,
  grid style={{line width=.2pt, draw=slate!15}},
  major grid style={{line width=.4pt, draw=slate!25}},
  tick label style={{font=\footnotesize}},
  label style={{font=\small}},
  clip=false
]
{body}
\end{{axis}}
\end{{tikzpicture}}
"""


def build_fig3_ablations_and_bench_b(
    r7: dict[str, Any],
    r14: dict[str, Any],
    rle: dict[str, Any],
) -> str:
    # Panel A: RQ2 Signal Ablations (7B)
    ab_order = [
        ("Int.", "ablation_intension_only"),
        ("+Typ", "ablation_intension_types"),
        ("+Call", "ablation_intension_types_calls"),
        ("+Ext", "joint_relational"),
        ("+Guard", "neuro_symbolic_guarded"),
    ]
    pred_coords = " ".join(
        f"({lbl},{r7['benchmark_a'][k]['predicates']['mean_best_f1']:.4f})" for lbl, k in ab_order
    )
    var_coords = " ".join(
        f"({lbl},{r7['benchmark_a'][k]['variables']['mean_subtoken_f1']:.4f})" for lbl, k in ab_order
    )
    swap_coords = " ".join(
        f"({lbl},{r7['benchmark_a'][k]['argument_swap_stress']['directional_flip_rate']:.4f})"
        for lbl, k in ab_order
    )

    # Panel B: Benchmark B Exact RT Match vs Direction Error Rate (14B + Zero-LLM + Key+LE)
    b_systems = [
        ("Raw", r14["tier2_roundtrip_b"]["raw_ilp"]["summary"]),
        ("PO-14B", r14["tier2_roundtrip_b"]["predicate_only"]["summary"]),
        ("JR-14B", r14["tier2_roundtrip_b"]["joint_relational"]["summary"]),
        ("NS-14B", r14["tier2_roundtrip_b"]["neuro_symbolic_guarded"]["summary"]),
        ("Sym", r14["tier2_roundtrip_b"]["symbolic_relational"]["summary"]),
        ("NS+LE", rle["summary"]),
    ]
    exact_coords = " ".join(f"({lbl},{s['exact_match_rate']:.4f})" for lbl, s in b_systems)
    dir_coords = " ".join(f"({lbl},{s['direction_error_rate']:.4f})" for lbl, s in b_systems)

    return rf"""\begin{{subfigure}}[b]{{0.48\textwidth}}
\centering
\begin{{tikzpicture}}
\begin{{axis}}[
  ybar,
  bar width=5.5pt,
  width=\textwidth,
  height=5.6cm,
  ylabel={{Score (Bench A)}},
  ymin=0, ymax=0.68,
  symbolic x coords={{Int.,+Typ,+Call,+Ext,+Guard}},
  xtick=data,
  tick label style={{font=\scriptsize}},
  label style={{font=\footnotesize}},
  legend style={{at={{(0.5,1.03)}}, anchor=south, legend columns=3, font=\scriptsize, draw=none}},
  ymajorgrids=true,
  grid style={{draw=slate!20}}
]
\addplot[fill=accent!80, draw=accent] coordinates {{{pred_coords}}};
\addplot[fill=forest!75, draw=forest] coordinates {{{var_coords}}};
\addplot[fill=amber!85, draw=amber!85!black] coordinates {{{swap_coords}}};
\legend{{PredF1, VarF1, SwapFlip}}
\end{{axis}}
\end{{tikzpicture}}
\caption{{RQ2 signal ablations on \texttt{{qwen2.5-coder:7b}}.}}
\end{{subfigure}}
\hfill
\begin{{subfigure}}[b]{{0.49\textwidth}}
\centering
\begin{{tikzpicture}}
\begin{{axis}}[
  ybar,
  bar width=6.5pt,
  width=\textwidth,
  height=5.6cm,
  ylabel={{Rate (Bench B)}},
  ymin=0, ymax=1.12,
  symbolic x coords={{Raw,PO-14B,JR-14B,NS-14B,Sym,NS+LE}},
  xtick=data,
  x tick label style={{rotate=20, anchor=east, font=\scriptsize}},
  y tick label style={{font=\scriptsize}},
  label style={{font=\footnotesize}},
  legend style={{at={{(0.5,1.03)}}, anchor=south, legend columns=2, font=\scriptsize, draw=none}},
  ymajorgrids=true,
  grid style={{draw=slate!20}}
]
\addplot[fill=forest!80, draw=forest] coordinates {{{exact_coords}}};
\addplot[fill=crimson!75, draw=crimson] coordinates {{{dir_coords}}};
\legend{{RT Exact Match ($\uparrow$), Dir. Error ($\downarrow$)}}
\end{{axis}}
\end{{tikzpicture}}
\caption{{Real Popper-PI Tier~2 round-trip faithfulness.}}
\end{{subfigure}}
"""


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    r7 = _load("phase3_ollama_qwen2.5-coder_7b.json")
    r14 = _load("phase3_ollama_qwen2.5-coder_14b.json")
    rle = _load("phase3_key_plus_le_bench_b.json")

    (FIG_DIR / "fig1_architecture.tex").write_text(build_fig1_architecture(), encoding="utf-8")
    (FIG_DIR / "fig2_kemp_regier_frontier.tex").write_text(
        build_fig2_kemp_regier(r7, r14, rle), encoding="utf-8"
    )
    (FIG_DIR / "fig3_ablations_and_bench_b.tex").write_text(
        build_fig3_ablations_and_bench_b(r7, r14, rle), encoding="utf-8"
    )
    print(f"Generated 3 TikZ/pgfplots figures in {FIG_DIR}")


if __name__ == "__main__":
    main()
