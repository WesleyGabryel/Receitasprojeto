"""Smoke checks for tracked static-site files; does not launch a browser."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
import json
import subprocess
import sys
ROOT = Path(__file__).resolve().parents[1]
class References(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.page = page
        self.errors = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        attr = "href" if tag == "link" else "src"
        if tag not in ("script", "link", "img", "source", "video", "audio"):
            return
        raw = attrs.get(attr)
        if not raw or raw.startswith("#"):
            return
        ref = urlsplit(raw)
        if ref.scheme or ref.netloc or not ref.path:
            return
        path = unquote(ref.path)
        target = ROOT / path.lstrip("/") if path.startswith("/") else self.page.parent / path
        if not target.is_file():
            self.errors.append(f"{self.page.relative_to(ROOT)}: missing {raw}")
def main():
    assert (ROOT / "index.html").is_file()
    assert (ROOT / "README.md").is_file()
    tracked = subprocess.check_output(["git","ls-files","-z"], cwd=ROOT).decode().split("\0")
    errors = []
    for name in filter(None, tracked):
        p = ROOT / name
        if p.suffix == ".html":
            parser = References(p)
            parser.feed(p.read_text(encoding="utf-8-sig"))
            errors.extend(parser.errors)
        if p.suffix in (".js", ".mjs"):
            if subprocess.run(["node", "--check", str(p)], cwd=ROOT).returncode:
                errors.append(f"JavaScript syntax: {name}")
        if p.suffix == ".json":
            try:
                json.loads(p.read_text(encoding="utf-8-sig"))
            except (ValueError, UnicodeError) as e:
                errors.append(f"JSON inválido: {name}: {e}")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        raise SystemExit(1)
    print("HTML references, JavaScript syntax and JSON: OK")
if __name__ == "__main__":
    main()
