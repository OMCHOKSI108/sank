"""Safe, zero-eval AST arithmetic tool for exact RAG math evaluation."""

from __future__ import annotations

import ast
import math
import operator
import re
from collections.abc import Callable
from typing import Any

_CALC_MARKER_RE = re.compile(r"\[\[CALC:\s*([^\]]{1,200})\]\]")
_MAX_EXPR_LEN = 200
_MAX_AST_DEPTH = 16
_MAX_EXPONENT = 12

_BIN_OPS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPS: dict[type[ast.unaryop], Callable[[float], float]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}
_SAFE_FUNCS: dict[str, Callable[..., float]] = {
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,
}


def _eval_node(node: ast.AST, depth: int = 0) -> float:
    if depth > _MAX_AST_DEPTH:
        raise ValueError("Expression nesting exceeds limit.")
    if isinstance(node, ast.Expression):
        return _eval_node(node.body, depth + 1)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise ValueError("Only numeric constants are allowed.")
        return node.value
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return float(_UNARY_OPS[type(node.op)](_eval_node(node.operand, depth + 1)))
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        left = _eval_node(node.left, depth + 1)
        right = _eval_node(node.right, depth + 1)
        if isinstance(node.op, ast.Pow) and abs(right) > _MAX_EXPONENT:
            raise ValueError("Exponent exceeds safety limit.")
        if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) and right == 0:
            raise ZeroDivisionError("Division by zero.")
        result = float(_BIN_OPS[type(node.op)](left, right))
        if not math.isfinite(result):
            raise ValueError("Non-finite result.")
        return result
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        fn = _SAFE_FUNCS.get(node.func.id)
        if fn is None or node.keywords:
            raise ValueError("Unsupported function call.")
        args = [_eval_node(arg, depth + 1) for arg in node.args]
        if node.func.id == "round" and len(args) == 2 and isinstance(args[1], float) and args[1].is_integer():
            args[1] = int(args[1])
        result = float(fn(*args))
        if not math.isfinite(result):
            raise ValueError("Non-finite result.")
        return result
    raise ValueError(f"Disallowed expression node: {type(node).__name__}")


def safe_eval_math(expression: str) -> float:
    """Safely evaluate a pure arithmetic expression using a strict AST whitelist."""
    cleaned = re.sub(r"(?<=\d),(?=\d{3}\b)", "", expression.strip())
    cleaned = cleaned.replace("$", "").replace("−", "-")
    if not cleaned or len(cleaned) > _MAX_EXPR_LEN:
        raise ValueError("Expression is empty or too long.")
    tree = ast.parse(cleaned, mode="eval")
    return _eval_node(tree)


def format_math_value(value: float) -> str:
    """Format numeric results cleanly (integers without .0, floats trimmed to <= 4 decimals)."""
    if not math.isfinite(value):
        raise ValueError("Non-finite value.")
    if abs(value - round(value)) < 1e-9:
        return str(int(round(value)))
    return f"{value:.4f}".rstrip("0").rstrip(".")


def evaluate_calc_markers(text: str) -> str:
    """Replace every `[[CALC: expr]]` marker in `text` with its safely computed value.

    Invalid or unsafe expressions are stripped back to their raw expression text without executing.
    """
    def _replace(match: re.Match[str]) -> str:
        raw_expr = match.group(1).strip()
        try:
            return format_math_value(safe_eval_math(raw_expr))
        except Exception:  # noqa: BLE001
            return raw_expr

    return _CALC_MARKER_RE.sub(_replace, text)


def extract_calc_results(text: str) -> list[dict[str, Any]]:
    """Return structured audit entries for all `[[CALC: expr]]` markers found in `text`."""
    entries: list[dict[str, Any]] = []
    for match in _CALC_MARKER_RE.finditer(text):
        raw_expr = match.group(1).strip()
        try:
            val = safe_eval_math(raw_expr)
            entries.append({"expression": raw_expr, "result": format_math_value(val), "ok": True})
        except Exception as exc:  # noqa: BLE001
            entries.append({"expression": raw_expr, "result": None, "ok": False, "error": type(exc).__name__})
    return entries
