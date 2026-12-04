"""CLI PoC.

Contoh:
  python -m awpoc render --template ../fixtures/dummy/template-a.json --out build/a.pdf
  python -m awpoc validate --template ../fixtures/dummy/template-b.json
  python -m awpoc check-publish --template ../fixtures/dummy/template-a.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import FIXTURE_DIR
from .compiler import ALLOWED_ENGINES, RenderError, compile_pdf
from .generator import generate
from .publish import publish_blockers
from .validate import ValidationFailed, validate_document, validate_template


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="awpoc")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p):
        p.add_argument("--document", type=Path, default=FIXTURE_DIR / "document.json")
        p.add_argument("--template", type=Path, required=True)
        p.add_argument("--references", type=Path, default=FIXTURE_DIR / "references.json")
        p.add_argument("--assets", type=Path, default=FIXTURE_DIR / "assets")

    r = sub.add_parser("render", help="JSON -> LaTeX -> PDF")
    common(r)
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--engine", choices=ALLOWED_ENGINES, default="lualatex")
    r.add_argument("--keep-build", type=Path, help="salin direktori build (.tex, .log) ke sini")

    v = sub.add_parser("validate", help="validasi dokumen & template")
    common(v)

    c = sub.add_parser("check-publish", help="apakah template boleh dipublikasikan?")
    c.add_argument("--template", type=Path, required=True)
    c.add_argument("--environment", default="production")

    args = ap.parse_args(argv)

    if args.cmd == "check-publish":
        problems = publish_blockers(_load(args.template), args.environment)
        if problems:
            print(f"TIDAK DAPAT DIPUBLIKASIKAN ({len(problems)} masalah):")
            for p in problems:
                print(f"  - {p}")
            return 1
        print("Template memenuhi syarat publikasi.")
        return 0

    doc, tpl, refs = _load(args.document), _load(args.template), _load(args.references)

    if args.cmd == "validate":
        errors = validate_template(tpl).errors or validate_document(doc, tpl, refs, args.assets).errors
        for e in errors:
            print(f"  - {e}")
        print("VALID" if not errors else f"TIDAK VALID ({len(errors)} error)")
        return 0 if not errors else 1

    try:
        src = generate(doc, tpl, refs, args.assets)
        res = compile_pdf(src, args.out, engine=args.engine, keep_dir=args.keep_build)
    except ValidationFailed as exc:
        print("Validasi gagal:")
        for e in exc.errors:
            print(f"  - {e}")
        return 1
    except RenderError as exc:
        print(f"[{exc.code}] {exc.user_message}" + (f" (node: {exc.node_id})" if exc.node_id else ""))
        return 2
    print(f"OK {res.pdf_path} — {res.page_count} halaman, {res.engine}, {res.seconds}s {res.steps}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
