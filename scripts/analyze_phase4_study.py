"""Analyze Phase 4 human behavioral study responses (`study/responses/*.json`).

Zero third-party dependencies (pure Python stdlib): computes Latin-square balance,
per-condition accuracy, median/mean reaction times, Logical English gloss usage,
BFO artifact triage rates, blind preference shares, novice-vs-expert splits, and
exact paired non-parametric tests (exact two-sided McNemar binomial test & paired sign test).
"""

from __future__ import annotations

import argparse
import collections
import csv
import json
import math
import statistics
from pathlib import Path
from typing import Any

CONDITIONS = ["raw_ilp", "predicate_only", "neuro_symbolic", "neuro_symbolic_le"]


def exact_mcnemar_pvalue(b: int, c: int) -> float:
    """Two-sided exact binomial McNemar p-value for discordant counts (b, c)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2**n)
    return min(1.0, round(2.0 * tail, 6))


def exact_paired_sign_pvalue(diffs: list[float]) -> float:
    """Two-sided exact sign-test p-value on non-zero paired differences."""
    pos = sum(1 for d in diffs if d > 0)
    neg = sum(1 for d in diffs if d < 0)
    return exact_mcnemar_pvalue(pos, neg)


def is_expert(participant: dict[str, Any]) -> bool:
    level = (participant.get("background") or {}).get("experience_level", "")
    return level in {"expert", "researcher"}


def _summarize_task(
    participants: list[dict[str, Any]],
    task_key: str,
) -> dict[str, Any]:
    by_cond: dict[str, list[dict[str, Any]]] = {c: [] for c in CONDITIONS}
    for p in participants:
        for row in p.get(task_key, []):
            c = row.get("condition")
            if c in by_cond:
                by_cond[c].append(row)

    summary: dict[str, Any] = {}
    for c in CONDITIONS:
        rows = by_cond[c]
        n = len(rows)
        if n == 0:
            summary[c] = {"n": 0, "accuracy": 0.0, "median_rt_sec": 0.0, "mean_rt_sec": 0.0}
            continue
        acc = sum(1 for r in rows if r.get("is_correct")) / n
        rts = [float(r.get("reaction_time_ms", 0)) / 1000.0 for r in rows]
        confs = [float(r["confidence"]) for r in rows if r.get("confidence") is not None]
        gloss_opens = [int(r.get("gloss_open_count", 0)) for r in rows if r.get("gloss_available")]
        summary[c] = {
            "n": n,
            "accuracy": round(acc, 4),
            "median_rt_sec": round(statistics.median(rts), 2),
            "mean_rt_sec": round(statistics.mean(rts), 2),
            "mean_confidence": round(statistics.mean(confs), 2) if confs else None,
            "gloss_open_rate": round(
                sum(1 for g in gloss_opens if g > 0) / len(gloss_opens), 4
            )
            if gloss_opens
            else None,
        }

    # Within-subjects paired comparisons vs. raw_ilp and predicate_only
    paired_tests: dict[str, Any] = {}
    for ref, cand in [
        ("raw_ilp", "neuro_symbolic"),
        ("raw_ilp", "neuro_symbolic_le"),
        ("predicate_only", "neuro_symbolic"),
        ("predicate_only", "neuro_symbolic_le"),
        ("neuro_symbolic", "neuro_symbolic_le"),
    ]:
        b = 0  # ref wrong, cand right
        c_cnt = 0  # ref right, cand wrong
        rt_diffs: list[float] = []
        for p in participants:
            rmap = {r["condition"]: r for r in p.get(task_key, []) if "condition" in r}
            if ref in rmap and cand in rmap:
                r_ok = bool(rmap[ref].get("is_correct"))
                c_ok = bool(rmap[cand].get("is_correct"))
                if not r_ok and c_ok:
                    b += 1
                elif r_ok and not c_ok:
                    c_cnt += 1
                rt_diffs.append(
                    float(rmap[ref].get("reaction_time_ms", 0))
                    - float(rmap[cand].get("reaction_time_ms", 0))
                )
        paired_tests[f"{cand}_vs_{ref}"] = {
            "n_pairs": len(rt_diffs),
            "cand_wins_acc": b,
            "ref_wins_acc": c_cnt,
            "mcnemar_p": exact_mcnemar_pvalue(b, c_cnt),
            "median_rt_saved_sec": round(statistics.median(rt_diffs) / 1000.0, 2)
            if rt_diffs
            else 0.0,
            "rt_sign_p": exact_paired_sign_pvalue(rt_diffs),
        }

    return {"by_condition": summary, "paired_tests": paired_tests}


def _summarize_artifact_triage(participants: list[dict[str, Any]]) -> dict[str, Any]:
    buckets: dict[tuple[str, str], list[dict[str, Any]]] = collections.defaultdict(list)
    for p in participants:
        for r in p.get("artifact_triage", []):
            kind = "true_artifact" if r.get("gold_verdict") == "reject" else "coherent_control"
            arm = str(r.get("arm", "unknown"))
            buckets[(kind, arm)].append(r)

    out: dict[str, Any] = {}
    for (kind, arm), rows in sorted(buckets.items()):
        n = len(rows)
        out[f"{kind}__{arm}"] = {
            "n": n,
            "correct_rate": round(sum(1 for r in rows if r.get("is_correct")) / n, 4) if n else 0.0,
            "approve_rate": round(sum(1 for r in rows if r.get("verdict") == "approve") / n, 4)
            if n
            else 0.0,
            "reject_rate": round(sum(1 for r in rows if r.get("verdict") == "reject") / n, 4)
            if n
            else 0.0,
            "unsure_rate": round(sum(1 for r in rows if r.get("verdict") == "unsure") / n, 4)
            if n
            else 0.0,
        }
    return out


def _summarize_preferences(participants: list[dict[str, Any]]) -> dict[str, Any]:
    readable_counts: collections.Counter[str] = collections.Counter()
    safe_counts: collections.Counter[str] = collections.Counter()
    total = 0
    for p in participants:
        for r in p.get("style_preference", []):
            total += 1
            readable_counts[str(r.get("most_readable_system", ""))] += 1
            safe_counts[str(r.get("most_safe_system", ""))] += 1
    return {
        "total_votes": total,
        "most_readable_share": {
            k: round(v / total, 4) for k, v in readable_counts.most_common()
        }
        if total
        else {},
        "most_safe_share": {k: round(v / total, 4) for k, v in safe_counts.most_common()}
        if total
        else {},
    }


def analyze_responses(participants: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute complete Phase 4 behavioral statistics for a list of participant payloads."""
    group_counts = collections.Counter(p.get("latin_group") for p in participants)
    level_counts = collections.Counter(
        (p.get("background") or {}).get("experience_level", "unknown") for p in participants
    )
    source_counts = collections.Counter(
        (p.get("background") or {}).get("recruitment_source", "unknown") for p in participants
    )

    novices = [p for p in participants if not is_expert(p)]
    experts = [p for p in participants if is_expert(p)]

    return {
        "n_participants": len(participants),
        "latin_group_counts": dict(sorted((str(k), v) for k, v in group_counts.items())),
        "experience_counts": dict(level_counts),
        "recruitment_source_counts": dict(source_counts),
        "overall": {
            "query_prediction": _summarize_task(participants, "query_prediction"),
            "bug_spotting": _summarize_task(participants, "bug_spotting"),
            "artifact_triage": _summarize_artifact_triage(participants),
            "style_preference": _summarize_preferences(participants),
        },
        "by_expertise": {
            "novice_or_intermediate": {
                "n": len(novices),
                "query_prediction": _summarize_task(novices, "query_prediction")["by_condition"],
                "bug_spotting": _summarize_task(novices, "bug_spotting")["by_condition"],
                "artifact_triage": _summarize_artifact_triage(novices),
            },
            "expert_or_researcher": {
                "n": len(experts),
                "query_prediction": _summarize_task(experts, "query_prediction")["by_condition"],
                "bug_spotting": _summarize_task(experts, "bug_spotting")["by_condition"],
                "artifact_triage": _summarize_artifact_triage(experts),
            },
        },
    }


def load_responses_from_sheets_csv(csv_path: Path) -> list[dict[str, Any]]:
    """Load participant JSON payloads from a Google Sheets CSV export (`payload_json` column)."""
    participants: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            raw_json = (row.get("payload_json") or "").strip()
            if not raw_json:
                # Fallback: find any cell that parses as a participant JSON dict
                for val in row.values():
                    s = (val or "").strip()
                    if s.startswith("{") and '"participant_id"' in s:
                        raw_json = s
                        break
            if not raw_json:
                continue
            payload = json.loads(raw_json)
            if not isinstance(payload, dict):
                continue
            pid = str(payload.get("participant_id", ""))
            if pid and pid in seen_ids:
                continue
            if pid:
                seen_ids.add(pid)
            participants.append(payload)
    return participants


def load_response_source(source: Path) -> list[dict[str, Any]]:
    """Load responses from a directory of `.json` files, a single `.json`, or a Google Sheets `.csv`."""
    if source.is_file():
        if source.suffix.lower() == ".csv":
            return load_responses_from_sheets_csv(source)
        payload = json.loads(source.read_text(encoding="utf-8"))
        return payload if isinstance(payload, list) else [payload]
    participants: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for path in sorted(source.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        batch = payload if isinstance(payload, list) else [payload]
        for item in batch:
            if not isinstance(item, dict):
                continue
            pid = str(item.get("participant_id", ""))
            if pid and pid in seen_ids:
                continue
            if pid:
                seen_ids.add(pid)
            participants.append(item)
    return participants


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Analyze Phase 4 study responses (JSON directory or Google Sheets CSV export)."
    )
    parser.add_argument(
        "--input",
        "--responses-dir",
        dest="source",
        type=Path,
        default=Path("study/responses"),
        help="Path to a directory of participant .json files OR a Google Sheets .csv export",
    )
    parser.add_argument("--out", type=Path, default=None, help="Optional JSON report output path")
    args = parser.parse_args()

    if not args.source.exists():
        raise SystemExit(f"Responses source not found: {args.source}")

    participants = load_response_source(args.source)
    if not participants:
        raise SystemExit(f"No participant responses found in {args.source}")

    report = analyze_responses(participants)
    print(json.dumps(report, indent=2))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"\nSaved Phase 4 analysis report to {args.out}")


if __name__ == "__main__":
    main()
