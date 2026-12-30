"""Run Popper across all tasks in benchmarks/popper_pi/tasks/ and build dataset.json."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from predicate_naming.popper_runner import run_popper_task
from predicate_naming.prolog import (
    alpha_rename_program,
    parse_bias,
    parse_program,
    sample_extensions_from_examples,
    sample_predicate_extensions,
    swap_predicate_args,
)
from predicate_naming.schema import (
    BenchmarkItem,
    InventedPredicateRecord,
    load_benchmark_items,
    save_benchmark_items,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
TASKS_ROOT = REPO_ROOT / "benchmarks" / "popper_pi" / "tasks"
OUT_DATASET = REPO_ROOT / "benchmarks" / "popper_pi" / "dataset.json"
OUT_RUN_LOG = REPO_ROOT / "benchmarks" / "popper_pi" / "run_summary.json"


def _sample_bk_facts(bk_text: str, limit: int = 12) -> list[str]:
    facts: list[str] = []
    for line in bk_text.splitlines():
        s = line.strip()
        if not s or s.startswith("%") or ":-" in s:
            continue
        facts.append(s)
        if len(facts) >= limit:
            break
    return facts


def _extract_pos_examples(exs_text: str) -> list[str]:
    out: list[str] = []
    for line in exs_text.splitlines():
        s = line.strip()
        m = re.match(r"^pos\((.+)\)\.$", s)
        if m:
            out.append(m.group(1).strip())
    return out


def collect_all(task_filter: set[str] | None = None, merge: bool = False) -> None:
    task_dirs = sorted(p for p in TASKS_ROOT.iterdir() if p.is_dir() and (p / "meta.json").exists())
    if task_filter:
        task_dirs = [d for d in task_dirs if d.name in task_filter]

    existing_items: dict[str, BenchmarkItem] = {}
    existing_logs: dict[str, dict] = {}
    if merge and OUT_DATASET.exists():
        for it in load_benchmark_items(OUT_DATASET):
            existing_items[it.id] = it
    if merge and OUT_RUN_LOG.exists():
        for entry in json.loads(OUT_RUN_LOG.read_text(encoding="utf-8")):
            existing_logs[entry["task_id"]] = entry

    items: list[BenchmarkItem] = []
    run_log: list[dict] = []

    for task_dir in task_dirs:
        meta = json.loads((task_dir / "meta.json").read_text(encoding="utf-8"))
        task_id = meta["task_id"]
        timeout_sec = float(meta.get("timeout_sec", 45.0))
        print(f"[{task_id}] Running Popper (timeout={timeout_sec}s)...", flush=True)

        res = run_popper_task(task_dir, timeout_sec=timeout_sec, python_exe=sys.executable)
        status_str = (
            f"solved={res.solved} pi={res.has_invention} time={res.runtime_sec:.2f}s"
            + (f" score={res.score}" if res.score else "")
            + (f" err={res.error}" if res.error else "")
        )
        print(f"  -> {status_str}", flush=True)

        log_entry = {
            "task_id": task_id,
            "domain": meta["domain"],
            "source": meta["source"],
            "solved": res.solved,
            "has_invention": res.has_invention,
            "timed_out": res.timed_out,
            "runtime_sec": res.runtime_sec,
            "score": res.score,
            "program_raw": res.program_raw,
            "error": res.error,
        }
        run_log.append(log_entry)

        if not (res.solved and res.has_invention and res.program_raw):
            existing_items.pop(f"popper_pi/{task_id}", None)
            continue

        # Only include complete solutions (P=1.0, R=1.0) in the clean benchmark dataset
        if res.score and (res.score["precision"] < 1.0 or res.score["recall"] < 1.0):
            existing_items.pop(f"popper_pi/{task_id}", None)
            continue

        bias_text = (task_dir / "bias.pl").read_text(encoding="utf-8")
        bk_text = (task_dir / "bk.pl").read_text(encoding="utf-8")
        exs_text = (task_dir / "exs.pl").read_text(encoding="utf-8")
        bias = parse_bias(bias_text)

        prog_raw = parse_program(res.program_raw)
        prog_abc, _ = alpha_rename_program(prog_raw, style="abc", expand_anonymous=False)

        raw_preds = prog_raw.predicates()
        abc_preds = prog_abc.predicates()
        inv_keys = sorted(
            (pred, arity)
            for (pred, arity) in abc_preds
            if pred.startswith("inv")
        )

        # Keep only invented predicates that are actually called by another predicate
        active_inv_keys = [
            (pred, arity)
            for (pred, arity) in inv_keys
            if any(
                c.predicate != pred and (pred, arity) in c.referenced_predicates()
                for c in prog_abc.clauses
            )
        ]
        if not active_inv_keys:
            print(f"  -> Skipping {task_id} from clean dataset: dead/uncalled inv predicate(s)")
            existing_items.pop(f"popper_pi/{task_id}", None)
            continue

        # Sample extensions from SWI-Prolog for all active invented predicates
        extensions = sample_predicate_extensions(
            bk_code=bk_text,
            program_code=prog_abc.format(),
            pred_arities=active_inv_keys,
            max_pos=20,
            max_neg=10,
            pred_types=bias.types,
        )
        missing_ext = [
            pair
            for pair in active_inv_keys
            if not extensions.get(f"{pair[0]}/{pair[1]}", {}).get("pos")
        ]
        if missing_ext:
            traced = sample_extensions_from_examples(
                bk_code=bk_text,
                program=prog_abc,
                pred_arities=missing_ext,
                pos_examples=_extract_pos_examples(exs_text),
                max_pos=20,
                max_neg=10,
            )
            extensions.update(traced)

        inv_records: list[InventedPredicateRecord] = []
        swapped_variants: list[dict] = []
        for pred, arity in active_inv_keys:
            clauses_raw_str = [c.format() for c in raw_preds.get((pred, arity), [])]
            clauses_abc_str = [c.format() for c in abc_preds.get((pred, arity), [])]
            call_sites = [
                c.format()
                for c in prog_abc.clauses
                if c.predicate != pred and (pred, arity) in c.referenced_predicates()
            ]
            ext = extensions.get(f"{pred}/{arity}", {"pos": [], "neg": []})

            # Detect asymmetry empirically from sampled ground tuples when binary
            pos_pairs = {tuple(t) for t in ext["pos"] if len(t) == 2}
            is_asym = (
                arity == 2
                and len(pos_pairs) > 0
                and any((b, a) not in pos_pairs for (a, b) in pos_pairs)
            )
            inv_records.append(
                InventedPredicateRecord(
                    symbol=pred,
                    arity=arity,
                    clauses_raw=clauses_raw_str,
                    clauses_abc=clauses_abc_str,
                    call_sites_abc=call_sites,
                    sampled_pos_tuples=ext["pos"],
                    sampled_neg_tuples=ext["neg"],
                    is_asymmetric_binary=is_asym,
                )
            )

            if is_asym:
                swapped_prog = swap_predicate_args(prog_abc, pred, arity, 0, 1)
                swapped_abc, _ = alpha_rename_program(swapped_prog, style="abc", expand_anonymous=False)
                swapped_variants.append(
                    {
                        "swapped_symbol": f"{pred}/{arity}",
                        "program_abc": swapped_abc.format(),
                    }
                )

        target_pred = (
            f"{bias.head_pred[0]}/{bias.head_pred[1]}"
            if bias.head_pred
            else f"{prog_abc.clauses[-1].predicate}/{prog_abc.clauses[-1].arity}"
        )

        item = BenchmarkItem(
            id=f"popper_pi/{task_id}",
            benchmark="popper_pi",
            domain=meta["domain"],
            source=meta["source"],
            target_pred=target_pred,
            program_raw=res.program_raw,
            program_abc=prog_abc.format(),
            program_gold=None,
            bias_pl=bias_text,
            types=bias.types,
            directions=bias.directions,
            body_preds=[f"{p}/{a}" for p, a in bias.body_preds],
            bk_path=str(task_dir.relative_to(REPO_ROOT) / "bk.pl"),
            bk_sample_facts=_sample_bk_facts(bk_text),
            invented_predicates=inv_records,
            swapped_variants=swapped_variants,
            popper_stats={
                "runtime_sec": res.runtime_sec,
                "score": res.score,
                "expected_pattern": meta.get("expected_pattern", ""),
            },
            description=meta.get("description", ""),
        )
        items.append(item)
        existing_items[item.id] = item

    if merge:
        for entry in run_log:
            existing_logs[entry["task_id"]] = entry
        final_items = sorted(existing_items.values(), key=lambda x: x.id)
        final_logs = sorted(existing_logs.values(), key=lambda x: x["task_id"])
    else:
        final_items = items
        final_logs = run_log

    save_benchmark_items(final_items, OUT_DATASET)
    OUT_RUN_LOG.write_text(json.dumps(final_logs, indent=2) + "\n", encoding="utf-8")

    n_total = len(final_logs)
    n_solved = sum(1 for r in final_logs if r["solved"])
    n_pi = len(final_items)
    n_invs = sum(len(it.invented_predicates) for it in final_items)
    print(
        f"\nDone! Total tasks={n_total}, Solved={n_solved}, Active clean PI={n_pi}, "
        f"Total invented predicates={n_invs}"
    )
    print(f"Saved dataset to {OUT_DATASET}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", nargs="*", default=None, help="Optional subset of task IDs")
    parser.add_argument("--merge", action="store_true", help="Merge subset results into existing dataset")
    args = parser.parse_args()
    collect_all(set(args.tasks) if args.tasks else None, merge=args.merge)
