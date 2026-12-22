import pathlib
import re

root = pathlib.Path(".").resolve()

def path_to_id(rel_path: pathlib.Path) -> str:
    slug = "-".join(rel_path.with_suffix("").parts)
    slug = re.sub(r'[^a-zA-Z0-9_-]+', '-', slug).strip("-")
    return f"sec-{slug}"

files = [
    p for p in root.rglob("*")
    if p.suffix in (".md", ".qmd")
    and not any(part.startswith(".") or part == "_book" for part in p.relative_to(root).parts)
]

# Matches the first #, ##, or ### heading in a file
heading_re = re.compile(r'^(#{1,3}\s+.+?)(\s*\{([^}]*)\})?\s*$', re.MULTILINE)
id_map = {}

# Pass 1: Only register IDs for files where a heading actually receives {#sec-...}
for filepath in files:
    text = filepath.read_text(encoding="utf-8")
    sec_id = path_to_id(filepath.relative_to(root))

    def add_id(m):
        title, _, attrs = m.group(1), m.group(2), m.group(3) or ""
        if "#sec-" in attrs:
            return m.group(0)
        new_attrs = f"#{sec_id} {attrs}".strip()
        return f"{title} {{{new_attrs}}}"

    new_text, count = heading_re.subn(add_id, text, count=1)
    if count > 0:
        filepath.write_text(new_text, encoding="utf-8")
        id_map[filepath] = sec_id

# Pass 2: Only rewrite links whose target file has a registered #sec- label
link_re = re.compile(r'\]\((?!https?://)([^)#?]+\.(?:md|qmd))(#[^)]+)?\)')

for filepath in files:
    text = filepath.read_text(encoding="utf-8")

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
