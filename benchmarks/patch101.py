"""Bounded offline evaluator for the eight reviewed pure-function contracts."""

import ast
import builtins
import json
import math
import re
import sys
from collections import Counter, defaultdict

NAMES = [
    "sorted",
    "len",
    "min",
    "max",
    "abs",
    "range",
    "sum",
    "zip",
    "enumerate",
    "list",
    "tuple",
    "dict",
    "set",
    "str",
    "int",
    "float",
    "bool",
    "all",
    "any",
    "isinstance",
    "reversed",
    "ValueError",
    "round",
]
ATTRS = {
    "add",
    "append",
    "extend",
    "update",
    "items",
    "values",
    "get",
    "keys",
    "split",
    "join",
    "lower",
    "casefold",
    "startswith",
    "endswith",
    "isidentifier",
    "strip",
    "replace",
    "sort",
    "count",
    "index",
    "setdefault",
    "sub",
    "search",
    "match",
    "fullmatch",
    "IGNORECASE",
    "I",
    "sqrt",
}


def checked(source, name):
    tree = ast.parse(source)
    if len(tree.body) != 1 or not isinstance(tree.body[0], ast.FunctionDef):
        raise ValueError("one function required")
    fn = tree.body[0]
    if fn.name != name or fn.decorator_list:
        raise ValueError("invalid function name")
    for node in ast.walk(tree):
        if isinstance(
            node,
            (
                ast.Import,
                ast.ImportFrom,
                ast.Global,
                ast.Nonlocal,
                ast.ClassDef,
                ast.While,
                ast.With,
                ast.AsyncFunctionDef,
                ast.Yield,
                ast.NamedExpr,
            ),
        ):
            raise TypeError("unsupported syntax")
        if isinstance(node, ast.Attribute) and node.attr not in ATTRS:
            raise ValueError("unsupported attribute " + node.attr)
        if isinstance(node, ast.Name) and ("__" in node.id or node.id == name):
            raise ValueError("unsafe name")
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id not in NAMES + [
                "Counter",
                "defaultdict",
            ]:
                raise ValueError("unsupported call " + node.func.id)
            if not isinstance(node.func, (ast.Name, ast.Attribute)):
                raise TypeError("indirect call")
    return tree


def main():
    name, source, cases = json.load(sys.stdin)
    try:
        tree = checked(source, name)
    except (ValueError, TypeError, SyntaxError) as exc:
        print(json.dumps({"error": str(exc)[:120]}))
        return
    env = {
        "__builtins__": {k: getattr(builtins, k) for k in NAMES},
        "math": math,
        "re": re,
        "Counter": Counter,
        "defaultdict": defaultdict,
    }
    exec(compile(tree, "patch", "exec"), env)  # noqa: S102 - restricted pure function, separate interpreter
    out = []
    for args, kwargs in cases:
        try:
            out.append(["ok", env[name](*args, **kwargs)])
        except (
            ArithmeticError,
            TypeError,
            ValueError,
            LookupError,
            AttributeError,
            NameError,
        ) as exc:
            out.append([type(exc).__name__])
    print(json.dumps({"results": out}, allow_nan=False))


if __name__ == "__main__":
    main()
