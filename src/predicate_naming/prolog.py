"""Prolog parsing, formatting, bias extraction, anonymization, and SWI-Prolog helpers."""

from __future__ import annotations

import dataclasses
import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

SWIPL_CANDIDATES = (
    "swipl",
    "/Applications/SWI-Prolog.app/Contents/MacOS/swipl",
    "/opt/homebrew/bin/swipl",
    "/usr/local/bin/swipl",
)


def find_swipl() -> str:
    """Locate the SWI-Prolog binary."""
    import shutil

    for candidate in SWIPL_CANDIDATES:
        resolved = shutil.which(candidate)
        if resolved:
            return resolved
        if Path(candidate).exists():
            return candidate
    raise FileNotFoundError("Could not locate swipl binary")


# ---------------------------------------------------------------------------
# Tokenizer
# ---------------------------------------------------------------------------

TOKEN_SPEC = [
    ("BLOCK_COMMENT", r"/\*[\s\S]*?\*/"),
    ("LINE_COMMENT", r"%[^\n]*"),
    ("WHITESPACE", r"\s+"),
    ("QUOTED_ATOM", r"'(?:\\.|''|[^'\\])*'"),
    ("STRING", r'"(?:\\.|""|[^"\\])*"'),
    ("NUMBER", r"-?\d+(?:\.\d+)?"),
    ("OP", r"-->|:-|\\\+|\\==|==|=:=|=\\=|=<|>=|#\\=|#=<|#>=|#=|#<|#\>|\\=|//|>>|[=<>+\-*/|]"),
    ("VAR", r"[A-Z_][A-Za-z0-9_]*"),
    ("ATOM", r"[a-z][A-Za-z0-9_]*"),
    ("PUNCT", r"[()\[\]{},.;]"),
]
TOKEN_RE = re.compile("|".join(f"(?P<{name}>{pattern})" for name, pattern in TOKEN_SPEC))


@dataclasses.dataclass(frozen=True)
class Token:
    kind: str
    value: str
    pos: int


def tokenize_prolog(text: str) -> list[Token]:
    """Tokenize Prolog source code, stripping comments and whitespace."""
    tokens: list[Token] = []
    pos = 0
    n = len(text)
    while pos < n:
        match = TOKEN_RE.match(text, pos)
        if not match:
            snippet = text[pos : pos + 20]
            raise ValueError(f"Unexpected character in Prolog at offset {pos}: {snippet!r}")
        kind = match.lastgroup
        value = match.group()
        # Disambiguate unary minus vs binary minus: keep '-' as OP when preceded by an operand.
        if kind == "NUMBER" and value.startswith("-") and tokens:
            prev = tokens[-1]
            if prev.kind in {"VAR", "ATOM", "QUOTED_ATOM", "NUMBER"} or prev.value in {")", "]"}:
                tokens.append(Token("OP", "-", pos))
                tokens.append(Token("NUMBER", value[1:], pos + 1))
                pos = match.end()
                continue
        if kind not in {"WHITESPACE", "LINE_COMMENT", "BLOCK_COMMENT"}:
            tokens.append(Token(kind, value, pos))
        pos = match.end()
    return tokens


# ---------------------------------------------------------------------------
# AST
# ---------------------------------------------------------------------------


class Term:
    """Base class for Prolog AST terms."""

    def format(self) -> str:
        raise NotImplementedError

    def collect_vars(self, out: list[str]) -> None:
        raise NotImplementedError

    def rename_vars(self, mapping: dict[str, str], anon_iter: Any) -> Term:
        raise NotImplementedError

    def transform_calls(
        self,
        pred_rename: dict[tuple[str, int], str],
        arg_swaps: dict[tuple[str, int], tuple[int, int]],
    ) -> Term:
        raise NotImplementedError


@dataclasses.dataclass(frozen=True)
class Var(Term):
    name: str

    def format(self) -> str:
        return self.name

    def collect_vars(self, out: list[str]) -> None:
        out.append(self.name)

    def rename_vars(self, mapping: dict[str, str], anon_iter: Any) -> Term:
        if self.name == "_":
            return Var(next(anon_iter))
        return Var(mapping.get(self.name, self.name))

    def transform_calls(
        self,
        pred_rename: dict[tuple[str, int], str],
        arg_swaps: dict[tuple[str, int], tuple[int, int]],
    ) -> Term:
        return self


@dataclasses.dataclass(frozen=True)
class Atom(Term):
    name: str

    def format(self) -> str:
        return self.name

    def collect_vars(self, out: list[str]) -> None:
        return

    def rename_vars(self, mapping: dict[str, str], anon_iter: Any) -> Term:
        return self

    def transform_calls(
        self,
        pred_rename: dict[tuple[str, int], str],
        arg_swaps: dict[tuple[str, int], tuple[int, int]],
    ) -> Term:
        return self


@dataclasses.dataclass(frozen=True)
class Number(Term):
    value: str

    def format(self) -> str:
        return self.value

    def collect_vars(self, out: list[str]) -> None:
        return

    def rename_vars(self, mapping: dict[str, str], anon_iter: Any) -> Term:
        return self

    def transform_calls(
        self,
        pred_rename: dict[tuple[str, int], str],
        arg_swaps: dict[tuple[str, int], tuple[int, int]],
    ) -> Term:
        return self


@dataclasses.dataclass(frozen=True)
class ListTerm(Term):
    elements: tuple[Term, ...]
    tail: Term | None = None

    def format(self) -> str:
        if not self.elements and self.tail is None:
            return "[]"
        elems = ", ".join(e.format() for e in self.elements)
        if self.tail is not None:
            return f"[{elems}|{self.tail.format()}]"
        return f"[{elems}]"

    def collect_vars(self, out: list[str]) -> None:
        for elem in self.elements:
            elem.collect_vars(out)
        if self.tail is not None:
            self.tail.collect_vars(out)

    def rename_vars(self, mapping: dict[str, str], anon_iter: Any) -> Term:
        return ListTerm(
            tuple(e.rename_vars(mapping, anon_iter) for e in self.elements),
            self.tail.rename_vars(mapping, anon_iter) if self.tail is not None else None,
        )

    def transform_calls(
        self,
        pred_rename: dict[tuple[str, int], str],
        arg_swaps: dict[tuple[str, int], tuple[int, int]],
    ) -> Term:
        return ListTerm(
            tuple(e.transform_calls(pred_rename, arg_swaps) for e in self.elements),
            self.tail.transform_calls(pred_rename, arg_swaps) if self.tail is not None else None,
        )


@dataclasses.dataclass(frozen=True)
class Compound(Term):
    functor: str
    args: tuple[Term, ...]

    @property
    def arity(self) -> int:
        return len(self.args)

    def format(self) -> str:
        return f"{self.functor}({', '.join(a.format() for a in self.args)})"

    def collect_vars(self, out: list[str]) -> None:
        for arg in self.args:
            arg.collect_vars(out)

    def rename_vars(self, mapping: dict[str, str], anon_iter: Any) -> Term:
        return Compound(
            self.functor,
            tuple(a.rename_vars(mapping, anon_iter) for a in self.args),
        )

    def transform_calls(
        self,
        pred_rename: dict[tuple[str, int], str],
        arg_swaps: dict[tuple[str, int], tuple[int, int]],
    ) -> Term:
        new_args = [a.transform_calls(pred_rename, arg_swaps) for a in self.args]
        key = (self.functor, self.arity)
        if key in arg_swaps:
            i, j = arg_swaps[key]
            new_args[i], new_args[j] = new_args[j], new_args[i]
        new_functor = pred_rename.get(key, self.functor)
        return Compound(new_functor, tuple(new_args))


@dataclasses.dataclass(frozen=True)
class PrefixOp(Term):
    op: str
    operand: Term

    def format(self) -> str:
        if self.op == "\\+":
            return f"\\+ {self.operand.format()}"
        return f"{self.op}{self.operand.format()}"

    def collect_vars(self, out: list[str]) -> None:
        self.operand.collect_vars(out)

    def rename_vars(self, mapping: dict[str, str], anon_iter: Any) -> Term:
        return PrefixOp(self.op, self.operand.rename_vars(mapping, anon_iter))

    def transform_calls(
        self,
        pred_rename: dict[tuple[str, int], str],
        arg_swaps: dict[tuple[str, int], tuple[int, int]],
    ) -> Term:
        return PrefixOp(self.op, self.operand.transform_calls(pred_rename, arg_swaps))


@dataclasses.dataclass(frozen=True)
class InfixOp(Term):
    op: str
    left: Term
    right: Term

    def format(self) -> str:
        return f"{self.left.format()} {self.op} {self.right.format()}"

    def collect_vars(self, out: list[str]) -> None:
        self.left.collect_vars(out)
        self.right.collect_vars(out)

    def rename_vars(self, mapping: dict[str, str], anon_iter: Any) -> Term:
        return InfixOp(
            self.op,
            self.left.rename_vars(mapping, anon_iter),
            self.right.rename_vars(mapping, anon_iter),
        )

    def transform_calls(
        self,
        pred_rename: dict[tuple[str, int], str],
        arg_swaps: dict[tuple[str, int], tuple[int, int]],
    ) -> Term:
        return InfixOp(
            self.op,
            self.left.transform_calls(pred_rename, arg_swaps),
            self.right.transform_calls(pred_rename, arg_swaps),
        )


@dataclasses.dataclass(frozen=True)
class Clause:
    head: Compound | Atom
    body: tuple[Term, ...]

    @property
    def predicate(self) -> str:
        if isinstance(self.head, Compound):
            return self.head.functor
        return self.head.name

    @property
    def arity(self) -> int:
        if isinstance(self.head, Compound):
            return self.head.arity
        return 0

    def format(self, indent_body: bool = False) -> str:
        if not self.body:
            return f"{self.head.format()}."
        if indent_body:
            body_str = ",\n    ".join(lit.format() for lit in self.body)
            return f"{self.head.format()} :-\n    {body_str}."
        body_str = ", ".join(lit.format() for lit in self.body)
        return f"{self.head.format()} :- {body_str}."

    def all_var_occurrences(self) -> list[str]:
        out: list[str] = []
        self.head.collect_vars(out)
        for lit in self.body:
            lit.collect_vars(out)
        return out

    def referenced_predicates(self) -> list[tuple[str, int]]:
        preds: list[tuple[str, int]] = []
        for lit in self.body:
            _collect_goal_preds(lit, preds)
        return preds


def _collect_goal_preds(term: Term, out: list[tuple[str, int]]) -> None:
    if isinstance(term, Compound):
        out.append((term.functor, term.arity))
    elif isinstance(term, PrefixOp):
        _collect_goal_preds(term.operand, out)
    elif isinstance(term, InfixOp):
        out.append((term.op, 2))


@dataclasses.dataclass(frozen=True)
class Program:
    clauses: tuple[Clause, ...]

    def format(self, indent_body: bool = False) -> str:
        return "\n".join(c.format(indent_body=indent_body) for c in self.clauses)

    def predicates(self) -> dict[tuple[str, int], list[Clause]]:
        grouped: dict[tuple[str, int], list[Clause]] = {}
        for clause in self.clauses:
            key = (clause.predicate, clause.arity)
            grouped.setdefault(key, []).append(clause)
        return grouped


# ---------------------------------------------------------------------------
# Recursive-descent parser
# ---------------------------------------------------------------------------

INFIX_COMP_OPS = {
    "=",
    "\\=",
    "==",
    "\\==",
    "<",
    ">",
    "=<",
    ">=",
    "=:=",
    "=\\=",
    "is",
    "#=",
    "#\\=",
    "#<",
    "#>",
    "#=<",
    "#>=",
}
INFIX_ADD_OPS = {"+", "-"}
INFIX_MUL_OPS = {"*", "/", "//", "mod", "rem"}


class _Parser:
    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self.pos = 0

    def peek(self, offset: int = 0) -> Token | None:
        idx = self.pos + offset
        if 0 <= idx < len(self.tokens):
            return self.tokens[idx]
        return None

    def consume(self, expected_value: str | None = None) -> Token:
        tok = self.peek()
        if tok is None:
            raise ValueError(f"Unexpected EOF (expected {expected_value!r})")
        if expected_value is not None and tok.value != expected_value:
            raise ValueError(f"Expected {expected_value!r}, got {tok.value!r} at offset {tok.pos}")
        self.pos += 1
        return tok

    def parse_program(self) -> Program:
        clauses: list[Clause] = []
        while self.peek() is not None:
            # Skip directive clauses like :- use_module(...).
            if self.peek().value == ":-":
                self.consume(":-")
                self._skip_until_period()
                continue
            clauses.append(self.parse_clause())
        return Program(tuple(clauses))

    def _skip_until_period(self) -> None:
        while self.peek() is not None:
            tok = self.consume()
            if tok.value == ".":
                return

    def parse_clause(self) -> Clause:
        head = self.parse_term()
        if not isinstance(head, (Compound, Atom)):
            raise TypeError(f"Clause head must be atom or compound, got {head!r}")
        tok = self.peek()
        if tok is not None and tok.value == ":-":
            self.consume(":-")
            body = self.parse_goal_list()
        else:
            body = ()
        self.consume(".")
        return Clause(head=head, body=body)

    def parse_goal_list(self) -> tuple[Term, ...]:
        goals: list[Term] = [self.parse_goal()]
        while self.peek() is not None and self.peek().value == ",":
            self.consume(",")
            goals.append(self.parse_goal())
        return tuple(goals)

    def parse_goal(self) -> Term:
        tok = self.peek()
        if tok is not None and tok.value == "\\+":
            self.consume("\\+")
            return PrefixOp("\\+", self.parse_goal())
        return self.parse_comparison()

    def parse_term(self) -> Term:
        return self.parse_comparison()

    def parse_comparison(self) -> Term:
        left = self.parse_additive()
        tok = self.peek()
        if tok is not None and (
            tok.value in INFIX_COMP_OPS or (tok.kind == "ATOM" and tok.value == "is")
        ):
            op = self.consume().value
            right = self.parse_additive()
            return InfixOp(op, left, right)
        return left

    def parse_additive(self) -> Term:
        node = self.parse_multiplicative()
        while self.peek() is not None and self.peek().value in INFIX_ADD_OPS:
            op = self.consume().value
            right = self.parse_multiplicative()
            node = InfixOp(op, node, right)
        return node

    def parse_multiplicative(self) -> Term:
        node = self.parse_primary()
        while self.peek() is not None and (
            self.peek().value in INFIX_MUL_OPS
            or (self.peek().kind == "ATOM" and self.peek().value in {"mod", "rem"})
        ):
            op = self.consume().value
            right = self.parse_primary()
            node = InfixOp(op, node, right)
        return node

    def parse_primary(self) -> Term:
        tok = self.peek()
        if tok is None:
            raise ValueError("Unexpected EOF while parsing term")
        if tok.value == "(":
            self.consume("(")
            inner = self.parse_term()
            self.consume(")")
            return inner
        if tok.value == "[":
            return self.parse_list()
        if tok.kind == "VAR":
            self.consume()
            return Var(tok.value)
        if tok.kind == "NUMBER":
            self.consume()
            return Number(tok.value)
        if tok.kind in {"ATOM", "QUOTED_ATOM", "STRING"}:
            self.consume()
            if self.peek() is not None and self.peek().value == "(":
                self.consume("(")
                args = [self.parse_term()]
                while self.peek() is not None and self.peek().value == ",":
                    self.consume(",")
                    args.append(self.parse_term())
                self.consume(")")
                return Compound(tok.value, tuple(args))
            return Atom(tok.value)
        if tok.value == "-":
            self.consume("-")
            return PrefixOp("-", self.parse_primary())
        raise ValueError(f"Unexpected token {tok!r}")

    def parse_list(self) -> ListTerm:
        self.consume("[")
        if self.peek() is not None and self.peek().value == "]":
            self.consume("]")
            return ListTerm((), None)
        elements: list[Term] = [self.parse_term()]
        tail: Term | None = None
        while self.peek() is not None and self.peek().value == ",":
            self.consume(",")
            elements.append(self.parse_term())
        if self.peek() is not None and self.peek().value == "|":
            self.consume("|")
            tail = self.parse_term()
        self.consume("]")
        return ListTerm(tuple(elements), tail)


def parse_program(text: str) -> Program:
    """Parse a Prolog program into a structured AST."""
    tokens = tokenize_prolog(text)
    return _Parser(tokens).parse_program()


# ---------------------------------------------------------------------------
# Variable naming & anonymization
# ---------------------------------------------------------------------------


def _make_var_name(index: int, style: str = "abc") -> str:
    if style == "v0":
        return f"V{index}"
    if style == "abc":
        letter = chr(ord("A") + (index % 26))
        suffix = "" if index < 26 else str(index // 26)
        return f"{letter}{suffix}"
    raise ValueError(f"Unknown var style: {style!r}")


def alpha_rename_clause(
    clause: Clause,
    style: str = "abc",
    expand_anonymous: bool = True,
) -> tuple[Clause, dict[str, str]]:
    """Alpha-rename clause variables deterministically by order of first appearance.

    Returns (renamed_clause, anon_to_original_map).
    If expand_anonymous is True, each '_' occurrence gets a fresh positional variable
    and is mapped back to '_' in anon_to_original_map.
    """
    occurrences = clause.all_var_occurrences()
    orig_to_anon: dict[str, str] = {}
    anon_to_orig: dict[str, str] = {}
    anon_names: list[str] = []
    idx = 0
    for name in occurrences:
        if name == "_":
            if expand_anonymous:
                new_name = _make_var_name(idx, style)
                idx += 1
                anon_names.append(new_name)
                anon_to_orig[new_name] = "_"
            else:
                anon_names.append("_")
        elif name not in orig_to_anon:
            new_name = _make_var_name(idx, style)
            idx += 1
            orig_to_anon[name] = new_name
            anon_to_orig[new_name] = name

    anon_iter = iter(anon_names)
    new_head = clause.head.rename_vars(orig_to_anon, anon_iter)
    new_body = tuple(lit.rename_vars(orig_to_anon, anon_iter) for lit in clause.body)
    assert isinstance(new_head, (Compound, Atom))
    return Clause(head=new_head, body=new_body), anon_to_orig


def alpha_rename_program(
    program: Program,
    style: str = "abc",
    expand_anonymous: bool = True,
) -> tuple[Program, list[dict[str, str]]]:
    """Alpha-rename every clause in a program."""
    renamed_clauses: list[Clause] = []
    maps: list[dict[str, str]] = []
    for clause in program.clauses:
        c, m = alpha_rename_clause(clause, style=style, expand_anonymous=expand_anonymous)
        renamed_clauses.append(c)
        maps.append(m)
    return Program(tuple(renamed_clauses)), maps


@dataclasses.dataclass
class AnonymizationResult:
    program_anon: Program
    pred_map_anon_to_gold: dict[str, str]
    pred_map_gold_to_anon: dict[str, str]
    clause_var_maps: list[dict[str, str]]


def anonymize_program(
    program: Program,
    helper_predicates: list[tuple[str, int]],
    style: str = "abc",
    expand_anonymous: bool = True,
) -> AnonymizationResult:
    """Replace helper predicates with inv1, inv2, ... and alpha-rename clause variables."""
    pred_rename: dict[tuple[str, int], str] = {}
    anon_to_gold: dict[str, str] = {}
    gold_to_anon: dict[str, str] = {}
    for i, (pred_name, arity) in enumerate(helper_predicates, start=1):
        sym = f"inv{i}"
        pred_rename[(pred_name, arity)] = sym
        anon_to_gold[sym] = pred_name
        gold_to_anon[pred_name] = sym

    transformed_clauses: list[Clause] = []
    for clause in program.clauses:
        new_head = clause.head.transform_calls(pred_rename, {})
        new_body = tuple(lit.transform_calls(pred_rename, {}) for lit in clause.body)
        assert isinstance(new_head, (Compound, Atom))
        transformed_clauses.append(Clause(head=new_head, body=new_body))

    prog_renamed_preds = Program(tuple(transformed_clauses))
    prog_anon, var_maps = alpha_rename_program(
        prog_renamed_preds, style=style, expand_anonymous=expand_anonymous
    )
    return AnonymizationResult(
        program_anon=prog_anon,
        pred_map_anon_to_gold=anon_to_gold,
        pred_map_gold_to_anon=gold_to_anon,
        clause_var_maps=var_maps,
    )


def swap_predicate_args(
    program: Program,
    pred_name: str,
    arity: int,
    pos_a: int = 0,
    pos_b: int = 1,
) -> Program:
    """Swap two argument positions of pred_name/arity across all heads and call sites."""
    swaps = {(pred_name, arity): (pos_a, pos_b)}
    new_clauses: list[Clause] = []
    for clause in program.clauses:
        new_head = clause.head.transform_calls({}, swaps)
        new_body = tuple(lit.transform_calls({}, swaps) for lit in clause.body)
        assert isinstance(new_head, (Compound, Atom))
        new_clauses.append(Clause(head=new_head, body=new_body))
    return Program(tuple(new_clauses))


# ---------------------------------------------------------------------------
# Popper bias.pl parser
# ---------------------------------------------------------------------------


@dataclasses.dataclass
class BiasSpec:
    head_pred: tuple[str, int] | None = None
    body_preds: list[tuple[str, int]] = dataclasses.field(default_factory=list)
    types: dict[str, list[str]] = dataclasses.field(default_factory=dict)
    directions: dict[str, list[str]] = dataclasses.field(default_factory=dict)
    enable_pi: bool = False
    enable_recursion: bool = False
    max_vars: int | None = None
    max_body: int | None = None
    max_clauses: int | None = None
    unique_types: list[str] = dataclasses.field(default_factory=list)


def parse_bias(bias_text: str) -> BiasSpec:
    """Parse declarations from a Popper bias.pl file."""
    # Strip line comments
    cleaned = re.sub(r"%[^\n]*", "", bias_text)
    spec = BiasSpec()

    m = re.search(r"\bhead_pred\(\s*([a-z][A-Za-z0-9_]*)\s*,\s*(\d+)\s*\)\s*\.", cleaned)
    if m:
        spec.head_pred = (m.group(1), int(m.group(2)))

    for m in re.finditer(r"\bbody_pred\(\s*([a-z][A-Za-z0-9_]*)\s*,\s*(\d+)\s*\)\s*\.", cleaned):
        pair = (m.group(1), int(m.group(2)))
        if pair not in spec.body_preds:
            spec.body_preds.append(pair)

    for m in re.finditer(r"\btype\(\s*([a-z][A-Za-z0-9_]*)\s*,\s*\(([^)]*)\)\s*\)\s*\.", cleaned):
        pred = m.group(1)
        items = [t.strip() for t in m.group(2).split(",") if t.strip()]
        spec.types[pred] = items

    for m in re.finditer(
        r"\bdirection\(\s*([a-z][A-Za-z0-9_]*)\s*,\s*\(([^)]*)\)\s*\)\s*\.", cleaned
    ):
        pred = m.group(1)
        items = [d.strip() for d in m.group(2).split(",") if d.strip()]
        spec.directions[pred] = items

    spec.enable_pi = bool(re.search(r"\benable_pi\s*\.", cleaned))
    spec.enable_recursion = bool(re.search(r"\benable_recursion\s*\.", cleaned))

    for attr in ("max_vars", "max_body", "max_clauses"):
        m = re.search(rf"\b{attr}\(\s*(\d+)\s*\)\s*\.", cleaned)
        if m:
            setattr(spec, attr, int(m.group(1)))

    for m in re.finditer(r"\bunique_type\(\s*([a-z][A-Za-z0-9_]*)\s*\)\s*\.", cleaned):
        spec.unique_types.append(m.group(1))

    return spec


# ---------------------------------------------------------------------------
# Isolated SWI-Prolog verification & extension sampling
# ---------------------------------------------------------------------------


def _run_swipl_script(prolog_code: str, timeout_sec: float = 15.0) -> str:
    """Execute a self-contained SWI-Prolog script in an isolated subprocess."""
    swipl = find_swipl()
    with tempfile.NamedTemporaryFile("w", suffix=".pl", delete=False) as tf:
        tf.write(prolog_code)
        tmp_path = tf.name
    try:
        proc = subprocess.run(
            [swipl, "-q", "-f", "none", "-s", tmp_path, "-g", "main", "-t", "halt"],
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"SWI-Prolog exited with {proc.returncode}:\nSTDERR:\n{proc.stderr}\nSTDOUT:\n{proc.stdout}"
            )
        return proc.stdout
    finally:
        Path(tmp_path).unlink(missing_ok=True)


def verify_program_examples(
    bk_code: str,
    program_code: str,
    pos_examples: list[str],
    neg_examples: list[str],
    timeout_sec: float = 15.0,
) -> dict[str, Any]:
    """Check positive/negative example goals against BK + program in isolated SWI-Prolog."""
    def _escape_goal(goal: str) -> str:
        return goal.strip().rstrip(".")

    pos_list = ", ".join(_escape_goal(g) for g in pos_examples)
    neg_list = ", ".join(_escape_goal(g) for g in neg_examples)

    driver = f"""
:- style_check(-singleton).
:- style_check(-discontiguous).
:- use_module(library(http/json)).

{bk_code}

{program_code}

eval_goal(G, true) :-
    catch(call_with_inference_limit((once(G)), 50000, R), _, fail),
    R \\== inference_limit_exceeded, !.
eval_goal(_, false).

main :-
    Pos = [{pos_list}],
    Neg = [{neg_list}],
    maplist(eval_goal, Pos, PosRes),
    maplist(eval_goal, Neg, NegRes),
    json_write_dict(current_output, _{{pos: PosRes, neg: NegRes}}),
    nl.
"""
    raw = _run_swipl_script(driver, timeout_sec=timeout_sec).strip()
    data = json.loads(raw)
    pos_res = [bool(x) for x in data["pos"]]
    neg_res = [bool(x) for x in data["neg"]]
    tp = sum(pos_res)
    fn = len(pos_res) - tp
    fp = sum(neg_res)
    tn = len(neg_res) - fp
    return {
        "tp": tp,
        "fn": fn,
        "tn": tn,
        "fp": fp,
        "pos_results": pos_res,
        "neg_results": neg_res,
    }


def sample_predicate_extensions(
    bk_code: str,
    program_code: str,
    pred_arities: list[tuple[str, int]],
    max_pos: int = 20,
    max_neg: int = 10,
    domain_terms: dict[str, list[str]] | None = None,
    pred_types: dict[str, list[str]] | None = None,
    timeout_sec: float = 15.0,
) -> dict[str, dict[str, list[list[str]]]]:
    """Sample ground positive (and contrastive negative) tuples for predicates in SWI-Prolog."""
    if not pred_arities:
        return {}

    query_clauses: list[str] = []
    for pred, arity in pred_arities:
        vars_str = ", ".join(f"X{i}" for i in range(arity))
        key = f"{pred}/{arity}"
        query_clauses.append(
            f"""
    sample_pred('{key}', {pred}({vars_str}), [{vars_str}], {max_pos}, Tuples_{pred}_{arity})"""
        )

    dict_entries = ", ".join(
        f"'{pred}/{arity}': Tuples_{pred}_{arity}" for pred, arity in pred_arities
    )

    driver = f"""
:- style_check(-singleton).
:- style_check(-discontiguous).
:- use_module(library(http/json)).

{bk_code}

{program_code}

term_to_str(T, S) :-
    term_string(T, S).

sample_pred(_Key, Goal, VarList, Limit, StrTuples) :-
    catch(
        call_with_inference_limit(
            findnsols(Limit, VarList, (Goal, ground(VarList)), RawTuples),
            200000,
            _
        ),
        _,
        RawTuples = []
    ),
    sort(RawTuples, UniqueTuples),
    maplist(maplist(term_to_str), UniqueTuples, StrTuples).

main :-
    {','.join(query_clauses)},
    json_write_dict(current_output, _{{{dict_entries}}}),
    nl.
"""
    raw = _run_swipl_script(driver, timeout_sec=timeout_sec).strip()
    pos_map: dict[str, list[list[str]]] = json.loads(raw)

    # Generate contrastive negative tuples from observed domain constants when possible
    # Collect constants per predicate position or per type
    type_pools: dict[str, list[str]] = {}
    if domain_terms:
        for k, vals in domain_terms.items():
            type_pools[k] = list(dict.fromkeys(vals))

    # Also harvest ground constants from BK facts
    bk_atoms_by_pos: dict[tuple[str, int], set[str]] = {}
    all_bk_consts: list[str] = []
    for line in bk_code.splitlines():
        line_clean = line.split("%", 1)[0].strip()
        if not line_clean or ":-" in line_clean or not line_clean.endswith("."):
            continue
        m = re.match(r"^([a-z][A-Za-z0-9_]*)\(([^)]+)\)\.$", line_clean)
        if m:
            p = m.group(1)
            args = [a.strip() for a in m.group(2).split(",")]
            for idx, arg in enumerate(args):
                if re.match(r"^[a-z0-9_]+$", arg):
                    bk_atoms_by_pos.setdefault((p, idx), set()).add(arg)
                    all_bk_consts.append(arg)
    unique_bk_consts = list(dict.fromkeys(all_bk_consts))[:40]

    # Populate type_pools from pred_types + bk_atoms_by_pos
    if pred_types:
        for p, types in pred_types.items():
            for idx, t in enumerate(types):
                if (p, idx) in bk_atoms_by_pos:
                    pool = type_pools.setdefault(t, [])
                    for val in sorted(bk_atoms_by_pos[(p, idx)]):
                        if val not in pool:
                            pool.append(val)

    results: dict[str, dict[str, list[list[str]]]] = {}
    for pred, arity in pred_arities:
        key = f"{pred}/{arity}"
        pos_tuples = pos_map.get(key, [])[:max_pos]
        pos_set = {tuple(t) for t in pos_tuples}
        neg_candidates: list[list[str]] = []

        # Build candidate pools per argument slot
        slot_pools: list[list[str]] = []
        ptypes = (pred_types or {}).get(pred)
        for i in range(arity):
            pool: list[str] = []
            if ptypes and i < len(ptypes) and ptypes[i] in type_pools:
                pool = type_pools[ptypes[i]][:15]
            else:
                # Fall back to constants seen in positive tuples of this predicate + BK constants
                seen = list(dict.fromkeys(t[i] for t in pos_tuples if i < len(t)))
                pool = (seen + [c for c in unique_bk_consts if c not in seen])[:15]
            slot_pools.append(pool)

        # First prefer reversed pairs for binary predicates (high contrastive value!)
        if arity == 2:
            for a, b in pos_tuples:
                if a != b and (b, a) not in pos_set and [b, a] not in neg_candidates:
                    neg_candidates.append([b, a])
                    if len(neg_candidates) >= max_neg:
                        break

        # Fill remaining negatives from Cartesian product of slot pools
        if len(neg_candidates) < max_neg and all(slot_pools):
            import itertools

            for comb in itertools.islice(itertools.product(*slot_pools), 200):
                if comb not in pos_set and list(comb) not in neg_candidates:
                    neg_candidates.append(list(comb))
                    if len(neg_candidates) >= max_neg:
                        break

        # Verify negative candidates actually fail in SWI-Prolog (in case pos_tuples was capped)
        verified_negs: list[list[str]] = []
        if neg_candidates:
            neg_goals = [f"{pred}({', '.join(c)})" for c in neg_candidates]
            try:
                check = verify_program_examples(
                    bk_code=bk_code,
                    program_code=program_code,
                    pos_examples=[],
                    neg_examples=neg_goals,
                    timeout_sec=timeout_sec,
                )
                for cand, holds in zip(neg_candidates, check["neg_results"]):
                    if not holds:
                        verified_negs.append(cand)
                        if len(verified_negs) >= max_neg:
                            break
            except (RuntimeError, subprocess.TimeoutExpired, ValueError):
                verified_negs = []

        results[key] = {
            "pos": pos_tuples,
            "neg": verified_negs,
        }
    return results


def sample_extensions_from_examples(
    bk_code: str,
    program: Program,
    pred_arities: list[tuple[str, int]],
    pos_examples: list[str],
    max_pos: int = 20,
    max_neg: int = 10,
    timeout_sec: float = 15.0,
) -> dict[str, dict[str, list[list[str]]]]:
    """Capture ground positive tuples of helper predicates invoked while proving pos_examples."""
    if not pred_arities or not pos_examples:
        return {}

    # Rename head definitions of target pred_arities -> <pred>__orig and wrap with logger
    rename_head_only: dict[tuple[str, int], str] = {
        (p, a): f"{p}__orig" for (p, a) in pred_arities
    }
    wrapped_clauses: list[str] = []
    for clause in program.clauses:
        key = (clause.predicate, clause.arity)
        if key in rename_head_only:
            orig_name = rename_head_only[key]
            if isinstance(clause.head, Compound):
                new_head = Compound(orig_name, clause.head.args)
            else:
                new_head = Atom(orig_name)
            wrapped_clauses.append(Clause(head=new_head, body=clause.body).format())
        else:
            wrapped_clauses.append(clause.format())

    for pred, arity in pred_arities:
        args = ", ".join(f"X{i}" for i in range(arity))
        key_str = f"{pred}/{arity}"
        wrapped_clauses.append(
            f"{pred}({args}) :- {pred}__orig({args}), "
            f"(ground([{args}]) -> (seen_ext('{key_str}', [{args}]) -> true ; assertz(seen_ext('{key_str}', [{args}]))) ; true)."
        )

    pos_list = ", ".join(g.strip().rstrip(".") for g in pos_examples)
    collect_entries = ", ".join(
        f"'{p}/{a}': Tuples_{p}_{a}" for (p, a) in pred_arities
    )
    collect_goals = ",\n    ".join(
        f"findall(T, seen_ext('{p}/{a}', T), Raw_{p}_{a}), "
        f"sort(Raw_{p}_{a}, Uniq_{p}_{a}), "
        f"maplist(maplist(term_to_str), Uniq_{p}_{a}, Tuples_{p}_{a})"
        for (p, a) in pred_arities
    )

    driver = f"""
:- style_check(-singleton).
:- style_check(-discontiguous).
:- dynamic seen_ext/2.
:- use_module(library(http/json)).

{bk_code}

{chr(10).join(wrapped_clauses)}

term_to_str(T, S) :- term_string(T, S).

run_one(G) :-
    catch(call_with_inference_limit(once(G), 50000, _), _, true), !.
run_one(_).

main :-
    maplist(run_one, [{pos_list}]),
    {collect_goals},
    json_write_dict(current_output, _{{{collect_entries}}}),
    nl.
"""
    raw = _run_swipl_script(driver, timeout_sec=timeout_sec).strip()
    pos_map: dict[str, list[list[str]]] = json.loads(raw)

    results: dict[str, dict[str, list[list[str]]]] = {}
    program_code = program.format()
    for pred, arity in pred_arities:
        key = f"{pred}/{arity}"
        pos_tuples = pos_map.get(key, [])[:max_pos]
        pos_set = {tuple(t) for t in pos_tuples}
        neg_candidates: list[list[str]] = []
        if arity == 2:
            for a, b in pos_tuples:
                if a != b and (b, a) not in pos_set and [b, a] not in neg_candidates:
                    neg_candidates.append([b, a])
                    if len(neg_candidates) >= max_neg:
                        break
        elif arity == 3:
            for a, b, c in pos_tuples:
                if a != c and (c, b, a) not in pos_set and [c, b, a] not in neg_candidates:
                    neg_candidates.append([c, b, a])
                    if len(neg_candidates) >= max_neg:
                        break

        verified_negs: list[list[str]] = []
        if neg_candidates:
            neg_goals = [f"{pred}({', '.join(c)})" for c in neg_candidates]
            try:
                check = verify_program_examples(
                    bk_code=bk_code,
                    program_code=program_code,
                    pos_examples=[],
                    neg_examples=neg_goals,
                    timeout_sec=timeout_sec,
                )
                for cand, holds in zip(neg_candidates, check["neg_results"]):
                    if not holds:
                        verified_negs.append(cand)
            except (RuntimeError, subprocess.TimeoutExpired, ValueError):
                verified_negs = []

        results[key] = {"pos": pos_tuples, "neg": verified_negs}
    return results

