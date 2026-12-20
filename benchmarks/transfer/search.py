"""Single-site syntactic search. No benchmark names, objectives or test data."""
import ast
import itertools


def alternatives(tree):
    names = sorted({x.id for x in ast.walk(tree) if isinstance(x, ast.Name)
                    and isinstance(x.ctx, ast.Store)} | {
                        x.arg for x in ast.walk(tree) if isinstance(x, ast.arg)
                    })
    for item in ast.walk(tree):
        if not hasattr(item, "lineno") or item.lineno != item.end_lineno:
            continue
        if isinstance(item, ast.Compare) and len(item.ops) == 1:
            for cmp in [ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Eq, ast.NotEq]:
                yield item, ast.Compare(item.left, [cmp()], item.comparators)
        if isinstance(item, ast.BoolOp):
            yield item, ast.BoolOp(ast.Or() if isinstance(item.op, ast.And) else ast.And(),
                                   item.values)
            for value in item.values:
                yield item, value
        if isinstance(item, ast.BinOp):
            yield item, item.left
            yield item, item.right
            for op in [ast.Add, ast.Sub, ast.Mult, ast.FloorDiv, ast.Mod, ast.BitAnd, ast.BitOr]:
                yield item, ast.BinOp(item.left, op(), item.right)
        if isinstance(item, ast.Constant) and type(item.value) in (int, bool):
            for v in (0, 1, -1, True, False, None):
                yield item, ast.Constant(v)
        if isinstance(item, ast.Return):
            for name in names:
                yield item, ast.Return(ast.Name(id=name, ctx=ast.Load()))
        if isinstance(item, ast.If | ast.While) and item.test.lineno == item.test.end_lineno:
            yield item.test, ast.UnaryOp(ast.Not(), item.test)
        if isinstance(item, ast.Name) and isinstance(item.ctx, ast.Load) and item.id in names:
            for name in names:
                yield item, ast.Name(id=name, ctx=ast.Load())
        if isinstance(item, ast.Call):
            for i, j in itertools.combinations(range(len(item.args)), 2):
                args = list(item.args)
                args[i], args[j] = args[j], args[i]
                yield item, ast.Call(item.func, args, item.keywords)
        if isinstance(item, ast.Subscript | ast.BinOp | ast.Name) and isinstance(
            getattr(item, "ctx", ast.Load()), ast.Load
        ):
            for delta in (ast.Add, ast.Sub):
                yield item, ast.BinOp(item, delta(), ast.Constant(1))


def proposals(source, limit=200):
    lines = source.splitlines(keepends=True)
    tree = ast.parse(source)
    seen = {ast.dump(tree)}
    for old, new in alternatives(tree):
        k = old.lineno - 1
        line = lines[k].encode()
        value = ast.unparse(new)
        if isinstance(new, ast.expr):
            value = f"({value})"
        new_line = (line[:old.col_offset] + value.encode() + line[old.end_col_offset:]).decode()
        text = "".join([*lines[:k], new_line, *lines[k+1:]])
        try:
            key = ast.dump(ast.parse(text))
        except SyntaxError:
            continue
        if key not in seen:
            seen.add(key)
            yield text, old.lineno, new_line.rstrip()
            if len(seen) > limit:
                return
