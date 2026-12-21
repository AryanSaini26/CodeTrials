"""Second-pass expression and statement alternatives for empty shortlists."""
import ast
import io
import tokenize

GROUPS = (
    ("+", "-", "*", "//", "/", "%", "**"),
    ("+=", "-=", "*=", "//=", "/=", "%="),
    ("min", "max", "sum", "len", "abs", "int", "round", "float"),
    ("any", "all"), ("set", "sorted", "list", "tuple", "reversed"),
    ("lower", "upper", "swapcase", "capitalize", "title", "strip"),
    ("append", "extend", "add"), ("split", "rsplit"),
    ("isupper", "islower", "isalpha", "isdigit", "isalnum"),
    ("startswith", "endswith"), ("continue", "break"),
    ("in", "not in"), ("is", "is not"),
)


def token_edits(source):
    lines = source.splitlines(keepends=True)
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        n, lo = token.start
        end, hi = token.end
        if n != end or token.type not in {tokenize.OP, tokenize.NAME, tokenize.NUMBER}:
            continue
        values = [x for group in GROUPS if token.string in group for x in group]
        if token.string.isdecimal() and len(token.string) <= 5:
            v = int(token.string)
            values.extend(str(i) for i in (v-1, v+1, 0, 1, 2, 10))
        if token.string == "not":
            values.append("")
        for value in values:
            if value == token.string:
                continue
            line = lines[n-1]
            yield n, line[:lo] + value + line[hi:]


def statements(source, tree):
    lines = source.splitlines(keepends=True)
    for node in ast.walk(tree):
        n = getattr(node, "lineno", None)
        if not n or n != node.end_lineno:
            continue
        raw = lines[n-1].encode()
        start, end = raw[:node.col_offset], raw[node.end_col_offset:]
        current = raw[node.col_offset:node.end_col_offset].decode()
        candidates = []
        if isinstance(node, (ast.Assign, ast.AugAssign, ast.Expr, ast.Return, ast.Break,
                             ast.Continue)):
            candidates.append("pass")
        if isinstance(node, ast.UnaryOp):
            candidates.append(ast.unparse(node.operand))
        if isinstance(node, ast.Call):
            candidates.extend(ast.unparse(arg) for arg in node.args)
            if isinstance(node.func, ast.Attribute):
                candidates.append(ast.unparse(node.func.value))
        if isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Load):
            candidates.append(ast.unparse(node.value))
        if isinstance(node, (ast.Compare, ast.BoolOp, ast.Call)):
            candidates.append("not (" + current + ")")
        if isinstance(node, ast.BinOp):
            candidates.append(ast.unparse(ast.BinOp(node.right, node.op, node.left)))
        for value in candidates:
            yield n, (start + b"(" + value.encode() + b")" + end).decode() if (
                value != "pass") else (start + b"pass" + end).decode()


def fallback(source, limit=200):
    lines = source.splitlines(keepends=True)
    tree = ast.parse(source)
    seen = {ast.dump(tree)}
    for stream in (token_edits(source), statements(source, tree)):
        for n, replacement in stream:
            text = "".join([*lines[:n-1], replacement, *lines[n:]])
            try:
                key = ast.dump(ast.parse(text))
            except (SyntaxError, ValueError):
                continue
            if key not in seen:
                seen.add(key)
                yield text, n, replacement.rstrip()
                if len(seen) > limit:
                    return
