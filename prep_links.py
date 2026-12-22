import pathlib
import re

root = pathlib.Path(".").resolve()
quarto_yml = (root / "_quarto.yml").read_text(encoding="utf-8")

# Find all .md and .qmd paths referenced inside _quarto.yml
listed_paths = set()
for match in re.findall(r'[\w./-]+\.(?:md|qmd)', quarto_yml):
    target = (root / match).resolve()
    if target.exists():
        listed_paths.add(target)

def path_to_id(rel_path: pathlib.Path) -> str:
    slug = "-".join(rel_path.with_suffix("").parts)
    slug = re.sub(r'[^a-zA-Z0-9_-]+', '-', slug).strip("-")
    return f"sec-{slug}"

heading_re = re.compile(r'^(#{1,3}\s+.+?)(\s*\{([^}]*)\})?\s*$', re.MULTILINE)
id_map = {}

# Pass 1: Only process files that are actually listed in _quarto.yml
for filepath in listed_paths:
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

# Pass 2: Only rewrite links pointing to registered files in _quarto.yml
link_re = re.compile(r'\]\((?!https?://)([^)#?]+\.(?:md|qmd))(#[^)]+)?\)')

for filepath in listed_paths:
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
