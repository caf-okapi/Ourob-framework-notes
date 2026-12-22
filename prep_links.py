import pathlib, re

root = pathlib.Path(".").resolve()

def path_to_id(rel_path: pathlib.Path) -> str:
    # Converts e.g. ol1/index.md -> sec-ol1-index
    slug = "-".join(rel_path.with_suffix("").parts)
    slug = re.sub(r'[^a-zA-Z0-9_-]+', '-', slug).strip("-")
    return f"sec-{slug}"

# 1. Collect all .md and .qmd files and map their exact paths to unique #sec- IDs
files = [
    p for p in root.rglob("*")
    if p.suffix in (".md", ".qmd")
    and not any(part.startswith(".") or part == "_book" for part in p.relative_to(root).parts)
]

id_map = {p: path_to_id(p.relative_to(root)) for p in files}

# Matches Markdown links: [text](relative/path/file.md) or .qmd (skips http/https)
link_re = re.compile(r'\]\((?!https?://)([^)#?]+\.(?:md|qmd))(#[^)]+)?\)')
# Matches the first # or ## heading in a file
heading_re = re.compile(r'^(#{1,2}\s+.+?)(\s*\{([^}]*)\})?\s*$', re.MULTILINE)

for filepath in files:
    text = filepath.read_text(encoding="utf-8")
    sec_id = id_map[filepath]

    # Step A: Inject {#sec-...} into the first heading (preserving .unnumbered .unlisted)
    def add_id(m):
        title, _, attrs = m.group(1), m.group(2), m.group(3) or ""
        if "#sec-" in attrs:
            return m.group(0)
        new_attrs = f"#{sec_id} {attrs}".strip()
        return f"{title} {{{new_attrs}}}"

    text = heading_re.sub(add_id, text, count=1)

    # Step B: Rewrite relative .md/.qmd links to #sec-...
    def replace_link(m):
        rel_target, sub_anchor = m.group(1), m.group(2)
        if sub_anchor:
            return f"]({sub_anchor})"
        target_path = (filepath.parent / rel_target).resolve()
        if target_path in id_map:
            return f"](#{id_map[target_path]})"
        return m.group(0)

    updated = link_re.sub(replace_link, text)
    if updated != text:
        filepath.write_text(updated, encoding="utf-8")
