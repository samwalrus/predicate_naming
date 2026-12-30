"""Build and SWI-Prolog-verify Benchmark A (benchmarks/anonymized_gold/dataset.json)."""

from __future__ import annotations

from pathlib import Path

from predicate_naming.gold_specs_part1 import GOLD_SPECS_PART1
from predicate_naming.gold_specs_part2 import GOLD_SPECS_PART2
from predicate_naming.prolog import (
    alpha_rename_program,
    anonymize_program,
    parse_bias,
    parse_program,
    sample_extensions_from_examples,
    sample_predicate_extensions,
    swap_predicate_args,
    verify_program_examples,
)
from predicate_naming.schema import (
    BenchmarkItem,
    InventedPredicateRecord,
    save_benchmark_items,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = REPO_ROOT / "benchmarks" / "anonymized_gold"
OUT_DATASET = OUT_DIR / "dataset.json"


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


def build_anonymized_gold() -> list[BenchmarkItem]:
    all_specs = GOLD_SPECS_PART1 + GOLD_SPECS_PART2
    items: list[BenchmarkItem] = []

    for spec in all_specs:
        item_id = spec["id"]
        gold_code = spec["gold_program"].strip()
        bk_code = spec["bk"].strip()
        bias_text = spec["bias"].strip()
        pos_exs = spec["pos_exs"]
        neg_exs = spec["neg_exs"]
        helpers = spec["helpers"]

        # 1. Parse gold program
        gold_prog = parse_program(gold_code)
        bias = parse_bias(bias_text)

        # 2. Verify gold program in SWI-Prolog
        gold_check = verify_program_examples(bk_code, gold_prog.format(), pos_exs, neg_exs)
        if gold_check["fn"] != 0 or gold_check["fp"] != 0:
            raise AssertionError(
                f"Gold program {item_id} failed SWI-Prolog check: {gold_check}"
            )

        # 3. Anonymize helper predicates -> inv1, inv2, ... and vars -> A, B, C, ...
        helper_pairs = [(h["name"], int(h["arity"])) for h in helpers]
        anon_res = anonymize_program(
            gold_prog, helper_pairs, style="abc", expand_anonymous=True
        )
        anon_prog = anon_res.program_anon

        # 4. Verify anonymized program is logically identical on all examples
        anon_check = verify_program_examples(bk_code, anon_prog.format(), pos_exs, neg_exs)
        if (
            anon_check["pos_results"] != gold_check["pos_results"]
            or anon_check["neg_results"] != gold_check["neg_results"]
        ):
            raise AssertionError(
                f"Anonymized program {item_id} diverged from gold: gold={gold_check}, anon={anon_check}"
            )

        # 5. Also create V0-style Popper-like raw format
        anon_v0_res = anonymize_program(
            gold_prog, helper_pairs, style="v0", expand_anonymous=True
        )

        # 6. Sample extensions for each helper predicate (when ground BK exists)
        inv_pairs = [(anon_res.pred_map_gold_to_anon[h["name"]], int(h["arity"])) for h in helpers]
        pred_types_with_inv = dict(bias.types)
        for h, (sym, _) in zip(helpers, inv_pairs):
            if h.get("arg_types"):
                pred_types_with_inv[sym] = h["arg_types"]

        extensions = (
            sample_predicate_extensions(
                bk_code=bk_code,
                program_code=anon_prog.format(),
                pred_arities=inv_pairs,
                max_pos=20,
                max_neg=10,
                pred_types=pred_types_with_inv,
            )
            if bk_code
            else {}
        )
        missing_ext = [
            pair for pair in inv_pairs if not extensions.get(f"{pair[0]}/{pair[1]}", {}).get("pos")
        ]
        if missing_ext:
            traced = sample_extensions_from_examples(
                bk_code=bk_code,
                program=anon_prog,
                pred_arities=missing_ext,
                pos_examples=pos_exs,
                max_pos=20,
                max_neg=10,
            )
            extensions.update(traced)

        # 7. Build per-helper InventedPredicateRecord + verify argument-swap variants
        abc_preds = anon_prog.predicates()
        v0_preds = anon_v0_res.program_anon.predicates()
        inv_records: list[InventedPredicateRecord] = []
        swapped_variants: list[dict] = []

        for h in helpers:
            gold_name = h["name"]
            arity = int(h["arity"])
            sym = anon_res.pred_map_gold_to_anon[gold_name]
            is_asym = bool(h.get("is_asymmetric_binary", False))

            clauses_abc = [c.format() for c in abc_preds[(sym, arity)]]
            clauses_raw = [c.format() for c in v0_preds[(sym, arity)]]
            call_sites = [
                c.format()
                for c in anon_prog.clauses
                if c.predicate != sym and (sym, arity) in c.referenced_predicates()
            ]
            clause_var_gold = [
                var_map
                for clause, var_map in zip(anon_prog.clauses, anon_res.clause_var_maps)
                if clause.predicate == sym and clause.arity == arity
            ]
            ext = extensions.get(f"{sym}/{arity}", {"pos": [], "neg": []})

            inv_records.append(
                InventedPredicateRecord(
                    symbol=sym,
                    arity=arity,
                    clauses_raw=clauses_raw,
                    clauses_abc=clauses_abc,
                    call_sites_abc=call_sites,
                    sampled_pos_tuples=ext["pos"],
                    sampled_neg_tuples=ext["neg"],
                    gold_name=gold_name,
                    gold_relational_name=h.get("relational_name"),
                    gold_lexical_name=h.get("lexical_name"),
                    gold_arg_types=h.get("arg_types"),
                    is_asymmetric_binary=is_asym,
                    clause_var_gold=clause_var_gold,
                )
            )

            if is_asym and arity == 2:
                swapped_prog = swap_predicate_args(anon_prog, sym, arity, 0, 1)
                swapped_abc, _ = alpha_rename_program(swapped_prog, style="abc", expand_anonymous=False)
                swap_check = verify_program_examples(
                    bk_code, swapped_abc.format(), pos_exs, neg_exs
                )
                if swap_check["fn"] != 0 or swap_check["fp"] != 0:
                    raise AssertionError(
                        f"Swapped variant for {item_id} ({sym}/2) broke equivalence: {swap_check}"
                    )
                swapped_variants.append(
                    {
                        "swapped_symbol": f"{sym}/{arity}",
                        "gold_original_name": gold_name,
                        "gold_original_relational": h.get("relational_name"),
                        "program_abc": swapped_abc.format(),
                    }
                )

        # Save per-item Prolog files for easy manual inspection
        prog_dir = OUT_DIR / "programs"
        prog_dir.mkdir(parents=True, exist_ok=True)
        (prog_dir / f"{item_id}.pl").write_text(
            f"% {spec['description']}\n% Target: {spec['target_pred']}\n\n{gold_prog.format()}\n",
            encoding="utf-8",
        )

        item = BenchmarkItem(
            id=f"anonymized_gold/{item_id}",
            benchmark="anonymized_gold",
            domain=spec["domain"],
            source="curated_gold",
            target_pred=spec["target_pred"],
            program_raw=anon_v0_res.program_anon.format(),
            program_abc=anon_prog.format(),
            program_gold=gold_prog.format(),
            bias_pl=bias_text,
            types=bias.types,
            directions=bias.directions,
            body_preds=[f"{p}/{a}" for p, a in bias.body_preds],
            bk_path=None,
            bk_sample_facts=_sample_bk_facts(bk_code),
            invented_predicates=inv_records,
            clause_var_gold_all=anon_res.clause_var_maps,
            swapped_variants=swapped_variants,
            popper_stats=None,
            description=spec["description"],
        )
        items.append(item)
        print(
            f"  [OK] {item_id:34s} domain={spec['domain']:15s} helpers={len(inv_records)} "
            f"swaps={len(swapped_variants)} pos_ext={[len(r.sampled_pos_tuples) for r in inv_records]}"
        )

    save_benchmark_items(items, OUT_DATASET)
    print(
        f"\nBuilt Anonymized Gold benchmark: {len(items)} programs, "
        f"{sum(len(i.invented_predicates) for i in items)} helper predicates, "
        f"{sum(len(i.swapped_variants) for i in items)} verified argument-swap variants."
    )
    print(f"Saved to {OUT_DATASET}")
    return items


if __name__ == "__main__":
    build_anonymized_gold()
