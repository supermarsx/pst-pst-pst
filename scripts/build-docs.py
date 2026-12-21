"""Build the static GitHub Pages guide. Requires Python 3 and pandoc."""

import argparse
import json
from html.parser import HTMLParser
from html import escape
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
PAGES = {
    "index": ("Overview", DOCS / "index.md"),
    "install": ("Install", DOCS / "install.md"),
    "usage": ("Command guide", DOCS / "usage.md"),
    "cheat-sheet": ("Cheat sheet", DOCS / "cheat-sheet.md"),
    "simulator": ("CLI simulator", DOCS / "simulator.md"),
    "development": ("Development", DOCS / "development.md"),
    "roadmap": ("Roadmap", DOCS / "roadmap.md"),
    "specification": ("Design specification", ROOT / "spec.md"),
    "implementation-checklist": ("Implementation checklist", DOCS / "implementation-checklist.md"),
    "execution-log": ("Engineering log", DOCS / "execution-log.md"),
    "adr/adr-no-ffi": ("Rust without FFI", DOCS / "adr/adr-no-ffi.md"),
    "adr/adr-search-modes": ("Search design", DOCS / "adr/adr-search-modes.md"),
}


class Sections(HTMLParser):
    """Use Pandoc's actual anchors, not a second slug algorithm."""
    def __init__(self, title, route):
        super().__init__()
        self.title, self.route = title, route
        self.rows = [[title, route + ".html", ""]]
        self.heading = False

    def handle_starttag(self, tag, attrs):
        if re.fullmatch("h[1-6]", tag):
            anchor = dict(attrs).get("id")
            self.rows.append(["", self.route + ".html" + ("#" + anchor if anchor else ""), ""])
            self.heading = True

    def handle_endtag(self, tag):
        if re.fullmatch("h[1-6]", tag):
            self.heading = False
        self.rows[-1][2] += " "

    def handle_data(self, data):
        if self.heading:
            self.rows[-1][0] += data
        self.rows[-1][2] += data


def render(output):
    output.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(DOCS / "site/style.css", output / "style.css")
    shutil.copyfile(ROOT / "assets/pst-pst-pst.svg", output / "icon.svg")
    shutil.copytree(DOCS / "site/images", output / "site/images", dirs_exist_ok=True)
    index = []
    shutil.copyfile(DOCS / "site/guide.js", output / "guide.js")
    for route, (title, source) in PAGES.items():
        relative = "../" * route.count("/")
        body = subprocess.run(
            ["pandoc", "-f", "gfm-raw_html", "-t", "html5", "--wrap=none", str(source)],
            check=True, capture_output=True, text=True,
        ).stdout

        def link(match):
            target = match[1]
            path, separator, fragment = target.partition("#")
            if re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:|//", path):
                return match[0]
            filename = (source.parent / path).resolve()
            for page, (_, doc) in PAGES.items():
                if filename == doc:
                    return f'href="{relative}{page}.html{separator}{fragment}"'
            if path and not path.startswith("/") and filename.is_relative_to(ROOT):
                repository_path = filename.relative_to(ROOT).as_posix()
                if filename.exists():
                    kind = "tree" if filename.is_dir() else "blob"
                    return f'href="https://github.com/supermarsx/pst-pst-pst/{kind}/main/{escape(repository_path)}{separator}{fragment}"'
            return match[0]

        body = re.sub(r'href="([^"]+)"', link, body)
        if route in {"roadmap", "specification", "implementation-checklist", "execution-log"} or route.startswith("adr/"):
            body = ('<p class="note"><strong>Design notes.</strong> This page may describe '
                    'planned features. Use the <a href="' + relative + 'usage.html">'
                    'command guide</a> for what works now.</p>' + body)
        if route == "development":
            body += ('<h2 id="preview-the-docs">Preview the docs</h2>'
                     '<p>Install Python 3 and Pandoc, then run these commands from the '
                     'repository root:</p>'
                     '<pre><code>python3 scripts/build-docs.py _site\n'
                     'python3 -m http.server 8000 --directory _site</code></pre>'
                     '<p>Open <a href="http://localhost:8000/">localhost:8000</a>. '
                     'Do not commit the generated site.</p>')
        sections = Sections(title, route)
        sections.feed(body)
        for label, url, content in sections.rows:
            if content.strip():
                index.append([title, label.strip(), url, " ".join(content.split())])
        if route == "simulator":
            body += (DOCS / "site/simulator.html").read_text(encoding="utf-8")
        nav = "\n".join(
            f'<li><a href="{relative}{page}.html"'
            f'{" aria-current=page" if route == page else ""}>{escape(label)}</a></li>'
            for page, (label, _) in PAGES.items()
        )
        page = output / f"{route}.html"
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text(f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <script defer src="{relative}search-index.js"></script>
  <script defer src="{relative}guide.js"></script>
  <title>{escape(title)} · pst-pst-pst</title>
  <link rel="icon" href="{relative}icon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="{relative}style.css">
</head>
<body>
  <a class="skip" href="#content">Skip to content</a>
  <header>
    <a class="brand" href="{relative}index.html"><img src="{relative}icon.svg" width="36" height="36" alt="">pst-pst-pst</a>
    <a href="https://github.com/supermarsx/pst-pst-pst">GitHub</a>
  </header>
  <div class="layout">
    <nav aria-label="Documentation" data-root="{relative}"><div id="searchbox" hidden>
      <label for="query">Search the docs</label><input id="query" type="search" autocomplete="off">
      <small id="status" role="status"></small><ul id="results"></ul></div><ul>{nav}</ul></nav>
    <main id="content">{body}</main>
  </div>
</body>
</html>
""", encoding="utf-8")


    (output / "search-index.js").write_text("window.docSections=" + json.dumps(index) + ";", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    render(parser.parse_args().output)
