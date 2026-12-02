"""Deterministic AST validator, single-file problem loader, and local-search solver."""

from __future__ import annotations

import ast
from dataclasses import dataclass
import json
from pathlib import Path
import random
from typing import Any, Callable, Dict, Optional, Tuple

from hee.primitives import DOMAINS, DomainSpec, get_domain

ALLOWED_IMPORT_PREFIXES = (
    "__future__", "math", "fractions", "itertools", "functools",
    "collections", "typing", "hee.primitives",
)
BANNED_NAMES = {
    "open", "eval", "exec", "compile", "__import__", "input", "breakpoint",
    "globals", "locals", "vars", "getattr", "setattr", "delattr",
}
MAX_AST_NODES = 200
FLOAT_MARGIN = 1e-9

TYPE_TO_DOMAIN = {
    "PosInt": "integers",
    "IntTuple": "diophantine",
    "Graph": "graphs",
    "IntMatrix": "matrices",
    "IntSet": "sequences",
}


@dataclass
class Problem:
    problem_id: str
    statement: str
    proposer: str
    opened_at: str
    historical: bool
    path: Path
    source: str
    domain_spec: DomainSpec
    domain_fn: Callable[[Any], bool]
    check_fn: Callable[[Any], bool]
    margin_fn: Optional[Callable[[Any], Tuple[float, float, str]]]
    check_expr_str: str


def _infer_domain_from_ast(tree: ast.Module) -> Optional[str]:
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "DOMAIN" and isinstance(node.value, ast.Constant):
                    return str(node.value.value)
        if isinstance(node, ast.FunctionDef) and node.name == "domain" and node.args.args:
            ann = node.args.args[0].annotation
            if isinstance(ann, ast.Name) and ann.id in TYPE_TO_DOMAIN:
                return TYPE_TO_DOMAIN[ann.id]
            if isinstance(ann, ast.Constant) and str(ann.value) in TYPE_TO_DOMAIN:
                return TYPE_TO_DOMAIN[str(ann.value)]
    return None


def _build_margin_extractor(
    tree: ast.Module, filename: str, env: Dict[str, Any]
) -> Tuple[Optional[Callable[[Any], Tuple[float, float, str]]], str]:
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "check" and len(node.args.args) == 1:
            if not node.body:
                break
            last_stmt = node.body[-1]
            if isinstance(last_stmt, ast.Return) and isinstance(last_stmt.value, ast.Compare):
                cmp_node = last_stmt.value
                if len(cmp_node.ops) == 1 and len(cmp_node.comparators) == 1:
                    op_map = {ast.LtE: "<=", ast.Lt: "<", ast.GtE: ">=", ast.Gt: ">", ast.Eq: "==", ast.NotEq: "!="}
                    op_str = op_map.get(type(cmp_node.ops[0]))
                    expr_str = ast.unparse(cmp_node) if hasattr(ast, "unparse") else ""
                    if op_str in ("<=", "<", ">=", ">"):
                        prefix_stmts = node.body[:-1]
                        ret_tuple = ast.Return(
                            value=ast.Tuple(
                                elts=[cmp_node.left, cmp_node.comparators[0], ast.Constant(value=op_str)],
                                ctx=ast.Load(),
                            )
                        )
                        fn_def = ast.FunctionDef(
                            name="_hee_lhs_rhs",
                            args=node.args,
                            body=list(prefix_stmts) + [ret_tuple],
                            decorator_list=[],
                        )
                        mod = ast.Module(body=[fn_def], type_ignores=[])
                        ast.fix_missing_locations(mod)
                        local_ns: Dict[str, Any] = dict(env)
                        exec(compile(mod, filename, "exec"), local_ns)
                        return local_ns["_hee_lhs_rhs"], expr_str
                    return None, expr_str
            expr_str = (
                ast.unparse(last_stmt.value)
                if (isinstance(last_stmt, ast.Return) and last_stmt.value and hasattr(ast, "unparse"))
                else "check(x)"
            )
            return None, expr_str
    return None, "check(x)"


def verify_problem_ast(source: str, filename: str = "<problem.py>") -> ast.Module:
    """Verify deterministic pure-math subset and compact AST size."""
    tree = ast.parse(source, filename=filename)
    node_count = sum(1 for _ in ast.walk(tree))
    if node_count > MAX_AST_NODES:
        raise ValueError(f"Problem AST has {node_count} nodes (max {MAX_AST_NODES}). Keep problems concise.")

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
            raise ValueError(f"{filename} must define `{required}(x) -> bool`.")

    return tree


def load_problem(py_path: Path) -> Problem:
    if not py_path.exists():
        raise FileNotFoundError(f"Problem file not found: {py_path}")
    source = py_path.read_text(encoding="utf-8")
    tree = verify_problem_ast(source, str(py_path))

    statement = (ast.get_docstring(tree) or "").strip()
    if not statement:
        raise ValueError(f"{py_path.name} must begin with a module docstring stating the problem.")

    domain_name = _infer_domain_from_ast(tree)
    if not domain_name or domain_name not in DOMAINS:
        raise ValueError(
            f"{py_path.name}: annotate `domain(x: <PrimitiveType>)` with one of {sorted(TYPE_TO_DOMAIN)} or set DOMAIN."
        )
    domain_spec = get_domain(domain_name)

    env: Dict[str, Any] = {}
    exec(compile(tree, str(py_path), "exec"), env)

    proposer = env.get("PROPOSER")
    opened_at = env.get("OPENED_AT")
    if not isinstance(proposer, str) or not proposer.startswith("@"):
        raise ValueError(f"{py_path.name} must set `PROPOSER = '@handle'`.")
    if not isinstance(opened_at, str) or "T" not in opened_at:
        raise ValueError(f"{py_path.name} must set ISO UTC `OPENED_AT = 'YYYY-MM-DDTHH:MM:SSZ'`.")

    historical = bool(env.get("HISTORICAL", False))
    margin_fn, expr_str = _build_margin_extractor(tree, str(py_path), env)

    return Problem(
        problem_id=py_path.stem,
        statement=statement,
        proposer=proposer,
        opened_at=opened_at,
        historical=historical,
        path=py_path,
        source=source,
        domain_spec=domain_spec,
        domain_fn=env["domain"],
        check_fn=env["check"],
        margin_fn=margin_fn,
        check_expr_str=expr_str,
    )


def evaluate_solution(problem: Problem, solution_data: Dict[str, Any]) -> Dict[str, Any]:
    obj = problem.domain_spec.from_json(solution_data)
    in_domain = bool(problem.domain_fn(obj))
    if not in_domain:
        return {
            "in_domain": False,
            "holds": True,
            "is_valid_solution": False,
            "is_counterexample": False,
            "complexity": obj.witness_complexity(),
            "detail": "Input does not satisfy domain(x).",
        }

    holds = bool(problem.check_fn(obj))
    lhs_val = None
    rhs_val = None
    op_str = None
    violation_gap = 0.0

    if problem.margin_fn is not None:
        lhs_raw, rhs_raw, op_str = problem.margin_fn(obj)
        lhs_val = float(lhs_raw) if isinstance(lhs_raw, (int, float)) else lhs_raw
        rhs_val = float(rhs_raw) if isinstance(rhs_raw, (int, float)) else rhs_raw
        if isinstance(lhs_raw, float) or isinstance(rhs_raw, float):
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
        "is_valid_solution": not holds,
        "is_counterexample": not holds,
        "complexity": obj.witness_complexity(),
        "lhs": lhs_val,
        "rhs": rhs_val,
        "op": op_str,
        "violation_gap": violation_gap,
    }


evaluate_witness = evaluate_solution


def validate_problem(py_path: Path) -> Dict[str, Any]:
    """Check AST rules and verify that the problem passes the multi-family sanity suite."""
    prob = load_problem(py_path)
    samples = prob.domain_spec.house_gate(202612)
    tested = 0
    for fam, obj in samples:
        if prob.domain_fn(obj):
            tested += 1
            res = evaluate_solution(prob, obj.to_json())
            if res["is_valid_solution"]:
                raise ValueError(
                    f"{prob.problem_id} failed sanity pre-check family {fam!r} on small input: {obj.to_json()}"
                )
    if tested < 10:
        raise ValueError(f"{prob.problem_id}: domain(x) matched only {tested} pre-check inputs (need >= 10).")

    return {
        "problem_id": prob.problem_id,
        "domain": prob.domain_spec.name,
        "proposer": prob.proposer,
        "precheck_passed": tested,
    }


def extract_solution_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    if "solution" in data and isinstance(data["solution"], dict):
        return data["solution"]
    if "witness" in data and isinstance(data["witness"], dict):
        return data["witness"]
    if "solver" not in data and "solved_at" not in data and "resolved_at" not in data:
        return data
    raise ValueError("Solution JSON must include a 'solution' object.")


def verify_solution_file(problem: Problem, solution_path: Path) -> Dict[str, Any]:
    data = json.loads(solution_path.read_text(encoding="utf-8"))
    payload = extract_solution_payload(data)
    res = evaluate_solution(problem, payload)
    if not res["is_valid_solution"]:
        raise ValueError(f"Solution in {solution_path} did NOT solve {problem.problem_id}.")
    return res


def search_solution(problem: Problem, steps: int = 3000, seed: int = 7) -> Optional[Dict[str, Any]]:
    rng = random.Random(seed)
    pool = [obj for _, obj in problem.domain_spec.house_gate(seed) if problem.domain_fn(obj)]
    if not pool:
        return None

    cur = rng.choice(pool)
    cur_res = evaluate_solution(problem, cur.to_json())
    if cur_res["is_valid_solution"]:
        return {"solution": cur.to_json(), "witness": cur.to_json(), "eval": cur_res, "step": 0}
    cur_score = float(cur_res.get("violation_gap", -1.0))

    for step in range(1, steps + 1):
        if step % 250 == 0:
            cur = rng.choice(pool)
            cur_res = evaluate_solution(problem, cur.to_json())
            cur_score = float(cur_res.get("violation_gap", -1.0))

        cand = problem.domain_spec.mutate(cur, rng)
        if not problem.domain_fn(cand):
            continue
        res = evaluate_solution(problem, cand.to_json())
        if res["is_valid_solution"]:
            return {"solution": cand.to_json(), "witness": cand.to_json(), "eval": res, "step": step}

        cand_score = float(res.get("violation_gap", -1.0))
        temp = max(0.02, 1.0 - step / float(steps))
        if cand_score >= cur_score or rng.random() < pow(2.71828, (cand_score - cur_score) / temp):
            cur = cand
            cur_score = cand_score

    return None


search_counterexample = search_solution
