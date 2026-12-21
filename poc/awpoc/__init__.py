"""USK Academic Writer — Proof of Concept: structured JSON -> LaTeX -> PDF.

Semua nilai format pada fixture adalah DUMMY, bukan aturan resmi USK.
"""

from pathlib import Path

POC_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = POC_DIR.parent
SCHEMA_DIR = REPO_ROOT / "packages" / "schemas"
LAYOUT_PACK_DIR = POC_DIR / "layout_packs"  # salinan beku layout pack (commit e25655d, saat snapshot PoC terakhir diperbarui)
FIXTURE_DIR = REPO_ROOT / "fixtures" / "dummy"
