import pathlib, re

book_dir = pathlib.Path("_book")
pattern = re.compile(r'(["\'])(?:\.\./|\./|/)*ol1/ol2/([^"\'#?]+)\.(?:md|qmd|html)\1')

for html_file in book_dir.rglob("*.html"):
    text = html_file.read_text(encoding="utf-8")
    updated = pattern.sub(r'\1/extra/ol1/ol2/\2.html\1', text)
    if updated != text:
        html_file.write_text(updated, encoding="utf-8")
