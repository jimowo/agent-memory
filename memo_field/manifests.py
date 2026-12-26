"""Local structured tool outputs. Never evaluate commands or generated source."""


def changes(records):
    """Render a name-status manifest from unioned before/after file identities."""
    paths = set()
    result = []
    for path, before, after in records:
        if (
            not path
            or path in paths
            or any(c in path for c in "\r\n\t")
            or (before is None and after is None)
        ):
            raise ValueError("invalid path record")
        paths.add(path)
        if before == after:
            continue
        code = "A" if before is None else "D" if after is None else "M"
        result.append(code + "\t" + path)
    return sorted(result, key=lambda x: x.split("\t", 1)[1])


def selectors(records):
    """Collect standard unittest IDs from (module, TestCase class, method) rows."""
    result = set()
    for module, cls, method in records:
        if not all(part.isidentifier() for part in [*module.split("."), cls, method]):
            raise ValueError("invalid test identifier")
        if method.startswith("test"):
            result.add(f"{module}.{cls}.{method}")
    return sorted(result)
