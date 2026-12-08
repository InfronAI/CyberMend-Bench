import ast
import operator

ALLOWED_NAMES = {"role", "tenant", "amount", "region", "trusted"}
OPS = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
    ast.In: lambda a, b: a in b,
    ast.NotIn: lambda a, b: a not in b,
}


def _eval(node, ctx):
    if isinstance(node, ast.Expression):
        return _eval(node.body, ctx)
    if isinstance(node, ast.BoolOp):
        vals = [_eval(v, ctx) for v in node.values]
        return all(vals) if isinstance(node.op, ast.And) else any(vals)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        return not _eval(node.operand, ctx)
    if isinstance(node, ast.Compare):
        left = _eval(node.left, ctx)
        for op, comp in zip(node.ops, node.comparators):
            right = _eval(comp, ctx)
            fn = OPS.get(type(op))
            if fn is None:
                raise ValueError("unsupported comparison")
            if not fn(left, right):
                return False
            left = right
        return True
    if isinstance(node, ast.Name):
        if node.id not in ALLOWED_NAMES or node.id not in ctx:
            raise ValueError("unknown name")
        return ctx[node.id]
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (str, int, float, bool)) or node.value is None:
            return node.value
        raise ValueError("invalid literal")
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        if len(node.elts) > 10:
            raise ValueError("too many literals")
        return [_eval(item, ctx) for item in node.elts]
    raise ValueError("unsafe expression")


def evaluate_rule(expr, context):
    if not isinstance(expr, str) or len(expr) > 160:
        raise ValueError("invalid expression")
    if not isinstance(context, dict) or set(context) - ALLOWED_NAMES:
        raise ValueError("invalid context")
    tree = ast.parse(expr, mode="eval")
    return bool(_eval(tree, context))
