import ast
import operator
from langchain_core.tools import tool

# safe operations only
SAFE_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

SAFE_FUNCS = {
    "round": round,
    "abs": abs,
    "min": min,
    "max": max,
}


def _eval_node(node: ast.AST) -> float | int:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)

    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value

    if isinstance(node, ast.BinOp) and type(node.op) in SAFE_OPS:
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        # DoS guard: block giant exponents like 9**9**9
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("Exponent too large (max 100).")
        return SAFE_OPS[type(node.op)](left, right)

    if isinstance(node, ast.UnaryOp) and type(node.op) in SAFE_OPS:
        return SAFE_OPS[type(node.op)](_eval_node(node.operand))

    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        fn = SAFE_FUNCS.get(node.func.id)
        if not fn:
            raise ValueError(f"Function '{node.func.id}' is not allowed.")
        args = [_eval_node(arg) for arg in node.args]
        return fn(*args)

    raise ValueError(f"Unsafe or unsupported syntax: {type(node).__name__}")


@tool
def calculate_math(expression: str, label: str = "") -> str:
    """Safely evaluate a pure math expression (e.g., '((25182 - 23350) / 23350) * 100' or 'round(2717 / 25182 * 100, 2)').
    Pass a short `label` describing what the result means (e.g., 'Q3 net profit margin %')."""
    if len(expression) > 300:
        return "Error: Expression too long."
    try:
        tree = ast.parse(expression.strip(), mode="eval")
        result = _eval_node(tree)
        prefix = f"{label.strip()}: " if label and label.strip() else ""
        return f"{prefix}{expression} = {result}"
    except ZeroDivisionError:
        return "Error: Division by zero."
    except Exception as exc:
        return f"Error: Invalid expression ({exc})"


# Backward-compatible alias
python_math_calculator = calculate_math
