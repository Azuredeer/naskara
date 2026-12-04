"""Smoke test render end-to-end terhadap stack yang sedang berjalan (docker compose).

Melewati semua komponen nyata: API -> Redis -> worker Celery (TeX Live, jaringan internal) -> MinIO -> API.

    python scripts/smoke_render.py --base http://localhost:8000 --admin admin@example.ac.id --password ...

Prasyarat: migrasi, seed-org, seed-fmipa, seed-assets, dan super admin sudah dibuat.
Sitasi pada fixture dihapus karena pustaka referensi (CRUD) baru tersedia di M6.
"""

import argparse
import json
import secrets
import sys
import time
from pathlib import Path

import httpx

REPO = Path(__file__).resolve().parents[3]
FIX = REPO / "fixtures" / "dummy"


def session(base: str, email: str, password: str) -> httpx.Client:
    c = httpx.Client(base_url=base, headers={"Origin": "http://localhost:3000"}, timeout=60)
    r = c.post("/api/v1/auth/login", json={"email": email, "password": password})
    r.raise_for_status()
    c.headers["X-CSRF-Token"] = c.cookies["usk_csrf"]
    return c


def ok(r: httpx.Response) -> dict | list:
    if r.status_code >= 400:
        sys.exit(f"GAGAL {r.request.method} {r.request.url}: {r.status_code} {r.text[:500]}")
    return r.json() if r.content else {}


def strip_citations(node):
    if isinstance(node, dict):
        if isinstance(node.get("content"), list):
            node["content"] = [strip_citations(c) for c in node["content"] if c.get("type") != "citation"]
            if node.get("type") == "paragraph" and not node["content"]:
                node.pop("content")
    return node


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8000")
    ap.add_argument("--admin", default="admin@example.ac.id")
    ap.add_argument("--password", required=True)
    args = ap.parse_args()

    admin = session(args.base, args.admin, args.password)
    published = ok(admin.get("/api/v1/templates/published"))
    if not published:
        print("menerbitkan template FMIPA …")
        [g] = ok(admin.get("/api/v1/admin/guidelines"))
        for r in ok(admin.get(f"/api/v1/admin/guidelines/{g['id']}/rules")):
            if r["status"] != "approved":
                ok(admin.post(f"/api/v1/admin/guideline-rules/{r['id']}/decision", json={"action": "approve"}))
        [t] = ok(admin.get("/api/v1/admin/templates"))
        vid = next(v["id"] for v in t["versions"] if v["status"] == "draft")
        ok(admin.post(f"/api/v1/admin/template-versions/{vid}/submit"))
        ok(admin.post(f"/api/v1/admin/template-versions/{vid}/reviews", json={"decision": "approve"}))
        ok(admin.post(f"/api/v1/admin/template-versions/{vid}/publish"))
        published = ok(admin.get("/api/v1/templates/published"))

    email, pw = f"smoke-{secrets.token_hex(4)}@example.ac.id", secrets.token_urlsafe(16)
    reg = httpx.Client(base_url=args.base, headers={"Origin": "http://localhost:3000"}, timeout=60)
    ok(reg.post("/api/v1/auth/register", json={"email": email, "password": pw, "display_name": "Smoke Test"}))
    student = session(args.base, email, pw)
    doc = ok(student.post("/api/v1/documents", json={"template_version_id": published[0]["version_id"]}))
    asset = ok(student.post(f"/api/v1/documents/{doc['id']}/assets",
                            files={"file": ("a.png", (FIX / "assets" / "ASSET-001.png").read_bytes(), "image/png")}))
    content = json.loads((FIX / "document-fmipa.json").read_text(encoding="utf-8").replace("ASSET-001", asset["id"]))
    for s in content["sections"]:
        strip_citations(s["content"])
    ok(student.patch(f"/api/v1/documents/{doc['id']}", json={"base_version": doc["head_version"], "content": content}))

    t0 = time.time()
    job = ok(student.post(f"/api/v1/documents/{doc['id']}/renders", json={"kind": "preview"}))
    print(f"job {job['id']} {job['status']}")
    while job["status"] in ("queued", "running") and time.time() - t0 < 600:
        time.sleep(3)
        job = ok(student.get(f"/api/v1/renders/{job['id']}"))
    print(f"status akhir: {job['status']} dalam {time.time() - t0:.0f} detik, halaman: {job['page_count']}")
    if job["status"] != "succeeded":
        sys.exit(f"render gagal: {job['error_code']} {job['error_message']}")
    pdf = student.get(f"/api/v1/renders/{job['id']}/pdf")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF"), pdf.status_code
    out = Path(__file__).resolve().parent.parent / "var" / "smoke-render.pdf"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(pdf.content)
    print(f"PDF {len(pdf.content)} byte disimpan ke {out}")
    again = ok(student.post(f"/api/v1/documents/{doc['id']}/renders", json={"kind": "preview"}))
    print("cache:", "HIT" if again["id"] == job["id"] else "MISS")


if __name__ == "__main__":
    main()
