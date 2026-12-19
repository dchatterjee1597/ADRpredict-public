"""Build a portable offline presentation using only Python's standard library."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def bundle():
    source = ROOT / "showcase"
    html = (source / "index.html").read_text(encoding="utf8")
    css = (source / "style.css").read_text(encoding="utf8")
    style = '<link rel="stylesheet" href="style.css" />'
    if html.count(style) != 1:
        raise ValueError("Check the stylesheet tag in index.html")
    html = html.replace(style, f"<style>\n{css}\n</style>")
    for name in ("data.js", "deck.js"):
        tag = f'<script defer src="{name}"></script>'
        code = (source / name).read_text(encoding="utf8")
        if html.count(tag) != 1 or "</script" in code.lower():
            raise ValueError(f"Cannot safely inline {name}")
        html = html.replace(tag, "").replace(
            "</body>", f"<script>\n{code}\n</script>\n</body>"
        )
    destination = ROOT / "build/ADRpredict.html"
    destination.parent.mkdir(exist_ok=True)
    destination.write_text(html, encoding="utf8", newline="\n")
    print(destination)


if __name__ == "__main__":
    bundle()
