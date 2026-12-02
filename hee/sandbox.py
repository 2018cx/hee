"""Zero-trust AST verifier, claim loader, HouseGate checker, and local-search hunter."""

from __future__ import annotations

import ast
from dataclasses import dataclass
import json
from pathlib import Path
import random
from typing import Any, Callable, Dict, List, Optional, Tuple

from hee.primitives import DomainSpec, get_domain

ALLOWED_IMPORT_PREFIXES = ("math", "fractions", "itertools", "functools", "collections", "typing", "hee.primitives")
BANNED_NAMES = {
    "open", "eval", "exec", "compile", "__import__", "input", "breakpoint",
    "globals", "locals", "vars", "getattr", "setattr", "delattr",
}
MAX_AST_NODES = 180
FLOAT_MARGIN = 1e-9


@dataclass
class LoadedClaim:
    claim_id: str
    meta: Dict[str, Any]
    path: Path
    source: str
    domain_spec: DomainSpec
    domain_fn: Callable[[Any], bool]
    check_fn: Callable[[Any], bool]
    margin_fn: Optional[Callable[[Any], Tuple[float, float, str]]]
    check_expr_str: str


def _build_margin_extractor(tree: ast.Module, filename: str, env: Dict[str, Any]) -> Tuple[Optional[Callable[[Any], Tuple[float, float, str]]], str]:
    """If `check(x)` ends with `return LHS <= RHS` (or <, >=, >, ==), extract (LHS, RHS, op) evaluator."""
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "check" and len(node.args.args) == 1:
            arg_name = node.args.args[0].arg
            if not node.body:
                break
            last_stmt = node.body[-1]
            if isinstance(last_stmt, ast.Return) and isinstance(last_stmt.value, ast.Compare):
                cmp_node = last_stmt.value
                if len(cmp_node.ops) == 1 and len(cmp_node.comparators) == 1:
                    op = cmp_node.ops[0]
                    op_map = {
                        ast.LtE: "<=",
                        ast.Lt: "<",
                        ast.GtE: ">=",
                        ast.Gt: ">",
                        ast.Eq: "==",
                    }
                    op_str = op_map.get(type(op))
                    if op_str is not None:
                        prefix_stmts = node.body[:-1]
                        expr_str = ast.unparse(cmp_node) if hasattr(ast, "unparse") else ""
                        ret_tuple = ast.Return(
                            value=ast.Tuple(
                                elts=[cmp_node.left, cmp_node.comparators[0], ast.Constant(value=op_str)],
                                ctx=ast.Load(),
                            )
                        )
                        fn_def = ast.FunctionDef(
                            name="_lcb_lhs_rhs",
                            args=node.args,
                            body=list(prefix_stmts) + [ret_tuple],
                            decorator_list=[],
                        )
                        mod = ast.Module(body=[fn_def], type_ignores=[])
                        ast.fix_missing_locations(mod)
                        local_ns: Dict[str, Any] = dict(env)
                        exec(compile(mod, filename, "exec"), local_ns)
                        return local_ns["_lcb_lhs_rhs"], expr_str
            expr_str = ast.unparse(last_stmt.value) if (isinstance(last_stmt, ast.Return) and last_stmt.value and hasattr(ast, "unparse")) else ""
            return None, expr_str
    return None, ""


def verify_claim_ast(source: str, filename: str = "<claim.py>") -> ast.Module:
    """Enforce deterministic, pure-math Python subset and compact AST budget."""
    tree = ast.parse(source, filename=filename)
    node_count = sum(1 for _ in ast.walk(tree))
    if node_count > MAX_AST_NODES:
        raise ValueError(f"Claim AST has {node_count} nodes, exceeding maximum {MAX_AST_NODES} (keep claims concise!).")

    defined_funcs = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if not alias.name.startswith(ALLOWED_IMPORT_PREFIXES):
                    raise ValueError(f"Disallowed import: {alias.name!r}.")
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if not mod.startswith(ALLOWED_IMPORT_PREFIXES):
                raise ValueError(f"Disallowed import from: {mod!r}.")
        elif isinstance(node, ast.Name) and node.id in BANNED_NAMES:
            raise ValueError(f"Disallowed builtin identifier: {node.id!r}.")
        elif isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            raise ValueError(f"Dunder attribute access is forbidden: {node.attr!r}.")
        elif isinstance(node, ast.FunctionDef):
            defined_funcs.add(node.name)

    for required in ("domain", "check"):
        if required not in defined_funcs:
            raise ValueError(f"claim.py must define `{required}(x) -> bool`.")

    return tree


def load_claim(claim_dir: Path) -> LoadedClaim:
    meta_path = claim_dir / "claim.json"
    code_path = claim_dir / "claim.py"
    if not meta_path.exists() or not code_path.exists():
        raise FileNotFoundError(f"Claim directory {claim_dir} must contain both claim.json and claim.py.")

    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    source = code_path.read_text(encoding="utf-8")
    tree = verify_claim_ast(source, str(code_path))

    domain_spec = get_domain(meta["domain"])
    env: Dict[str, Any] = {}
    exec(compile(tree, str(code_path), "exec"), env)

    margin_fn, expr_str = _build_margin_extractor(tree, str(code_path), env)
    if not expr_str:
        expr_str = meta.get("statement_code", "check(x)")

    return LoadedClaim(
        claim_id=meta["id"],
        meta=meta,
        path=claim_dir,
        source=source,
        domain_spec=domain_spec,
        domain_fn=env["domain"],
        check_fn=env["check"],
        margin_fn=margin_fn,
        check_expr_str=expr_str,
    )


def evaluate_witness(claim: LoadedClaim, witness_data: Dict[str, Any]) -> Dict[str, Any]:
    """Deterministically evaluate one witness against `claim`."""
    obj = claim.domain_spec.from_json(witness_data)
    in_domain = bool(claim.domain_fn(obj))
    if not in_domain:
        return {
            "in_domain": False,
            "holds": True,
            "is_counterexample": False,
            "complexity": obj.witness_complexity(),
            "detail": "Witness does not satisfy domain(x).",
        }

    holds = bool(claim.check_fn(obj))
    lhs_val = None
    rhs_val = None
    op_str = None
    violation_gap = 0.0

    if claim.margin_fn is not None:
        lhs_raw, rhs_raw, op_str = claim.margin_fn(obj)
        lhs_val = float(lhs_raw) if isinstance(lhs_raw, (int, float)) else lhs_raw
        rhs_val = float(rhs_raw) if isinstance(rhs_raw, (int, float)) else rhs_raw
        if isinstance(lhs_raw, float) or isinstance(rhs_raw, float):
            # Guard against tiny floating-point noise masquerading as a false break
            if op_str in ("<=", "<"):
                violation_gap = float(lhs_raw) - float(rhs_raw)
                if not holds and violation_gap <= FLOAT_MARGIN:
                    holds = True
            elif op_str in (">=", ">"):
                violation_gap = float(rhs_raw) - float(lhs_raw)
                if not holds and violation_gap <= FLOAT_MARGIN:
                    holds = True
        else:
            if op_str in ("<=", "<"):
                violation_gap = float(lhs_raw - rhs_raw)
            elif op_str in (">=", ">"):
                violation_gap = float(rhs_raw - lhs_raw)

    return {
        "in_domain": True,
        "holds": holds,
        "is_counterexample": not holds,
        "complexity": obj.witness_complexity(),
        "lhs": lhs_val,
        "rhs": rhs_val,
        "op": op_str,
        "violation_gap": violation_gap,
    }


def validate_claim_package(claim_dir: Path, claims_root: Optional[Path] = None) -> Dict[str, Any]:
    """Run full admission referee on a Claim package:
    1. AST safety & metadata completeness
    2. Sharpness witness verification (equality / near-equality in domain)
    3. Parent counterexample regression check (if this is a patched twin v2)
    4. Multi-family HouseGate suite check
    """
    claim = load_claim(claim_dir)
    meta = claim.meta
    for field in ("id", "title", "domain", "proposer", "proposed_at"):
        if field not in meta:
            raise ValueError(f"Missing required field {field!r} in claim.json.")

    # Check sharpness witness if provided
    sharp_info = meta.get("sharpness_witness")
    sharp_verified = False
    if sharp_info and "example" in sharp_info:
        res = evaluate_witness(claim, sharp_info["example"])
        if not res["in_domain"] or not res["holds"]:
            raise ValueError(f"Sharpness witness failed domain/check: {res}")
        if res["lhs"] is not None and res["rhs"] is not None:
            if abs(float(res["lhs"]) - float(res["rhs"])) > 1e-6:
                raise ValueError(
                    f"Sharpness witness does not achieve tightness: LHS={res['lhs']} vs RHS={res['rhs']}"
                )
        sharp_verified = True

    # If patched twin, verify it defeats parent's counterexample (either excludes or satisfies it)
    parent_id = meta.get("parent_claim_id")
    parent_checked = False
    if parent_id and claims_root is not None:
        for sub in ("broken", "active"):
            for cand in (claims_root / sub).glob(f"{parent_id}*"):
                brk = cand / "break.json"
                if brk.exists():
                    brk_data = json.loads(brk.read_text(encoding="utf-8"))
                    pres = evaluate_witness(claim, brk_data["witness"])
                    if pres["is_counterexample"]:
                        raise ValueError(
                            f"Patched claim {claim.claim_id} STILL fails parent {parent_id}'s counterexample!"
                        )
                    parent_checked = True

    # Run multi-family HouseGate
    samples = claim.domain_spec.house_gate(202612)
    family_counts: Dict[str, int] = {}
    tested_in_domain = 0
    for fam, obj in samples:
        if claim.domain_fn(obj):
            tested_in_domain += 1
            family_counts[fam] = family_counts.get(fam, 0) + 1
            res = evaluate_witness(claim, obj.to_json())
            if res["is_counterexample"]:
                raise ValueError(
                    f"Claim {claim.claim_id} rejected by HouseGate family {fam!r} on small witness: {obj.to_json()}"
                )

    if tested_in_domain < 10:
        raise ValueError(f"Domain too restrictive: only {tested_in_domain} HouseGate samples matched domain(x).")

    return {
        "claim_id": claim.claim_id,
        "tested_in_domain": tested_in_domain,
        "family_coverage": family_counts,
        "sharpness_verified": sharp_verified,
        "parent_regression_checked": parent_checked,
    }


def hunt_counterexample(claim: LoadedClaim, steps: int = 2500, seed: int = 42) -> Optional[Dict[str, Any]]:
    """Built-in baseline Simulated Annealing / Evolutionary counterexample hunter."""
    rng = random.Random(seed)
    gate_pool = [obj for _, obj in claim.domain_spec.house_gate(seed) if claim.domain_fn(obj)]
    if not gate_pool:
        return None

    cur = rng.choice(gate_pool)
    cur_res = evaluate_witness(claim, cur.to_json())
    if cur_res["is_counterexample"]:
        return {"witness": cur.to_json(), "eval": cur_res, "step": 0}
    cur_score = float(cur_res.get("violation_gap", -1.0))

    for step in range(1, steps + 1):
        if step % 250 == 0:
            cur = rng.choice(gate_pool)
            cur_res = evaluate_witness(claim, cur.to_json())
            cur_score = float(cur_res.get("violation_gap", -1.0))

        cand = claim.domain_spec.mutate(cur, rng)
        if not claim.domain_fn(cand):
            continue
        res = evaluate_witness(claim, cand.to_json())
        if res["is_counterexample"]:
            return {"witness": cand.to_json(), "eval": res, "step": step}

        cand_score = float(res.get("violation_gap", -1.0))
        temp = max(0.02, 1.0 - step / float(steps))
        if cand_score >= cur_score or rng.random() < pow(2.71828, (cand_score - cur_score) / temp):
            cur = cand
            cur_score = cand_score

    return None
