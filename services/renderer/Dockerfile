# Worker render: kode API (modul rendering) + uskrender + TeX Live. Build context = root repo:
#   docker build -f services/renderer/Dockerfile .
FROM python:3.11-slim-trixie
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 DEBIAN_FRONTEND=noninteractive

# TeX Live dari paket Debian (allowlist paket; tanpa auto-install paket saat render).
RUN apt-get update && apt-get install -y --no-install-recommends \
      texlive-luatex texlive-latex-recommended texlive-latex-extra texlive-fonts-recommended \
      texlive-bibtex-extra texlive-science biber tex-gyre lmodern \
    && rm -rf /var/lib/apt/lists/*
# Font OTF TeX Gyre (Termes + Math), fontconfig (agar luaotfload menemukan font sistem) dan babel-indonesian
# (texlive-lang-other). Layer terpisah agar cache layer TeX Live utama tetap terpakai.
RUN apt-get update && apt-get install -y --no-install-recommends       fonts-texgyre fonts-texgyre-math fontconfig texlive-lang-other     && rm -rf /var/lib/apt/lists/*
# ulem (garis bawah) ada di texlive-plain-generic.
RUN apt-get update && apt-get install -y --no-install-recommends texlive-plain-generic     && rm -rf /var/lib/apt/lists/*

WORKDIR /repo/apps/api
COPY packages/schemas /repo/packages/schemas
COPY packages/core /repo/packages/core
COPY services/renderer /repo/services/renderer
COPY template-library /repo/template-library
COPY fixtures/dummy /repo/fixtures/dummy
COPY apps/api /repo/apps/api
RUN pip install --upgrade pip && pip install -c requirements.lock -e /repo/packages/core -e /repo/services/renderer -e .

# Pengguna non-root; cache font LuaTeX di volume (root FS read-only saat berjalan).
RUN useradd --create-home --uid 10001 app && mkdir -p /home/app/.texmf-var && chown -R app /home/app
ENV TEXMFVAR=/home/app/.texmf-var HOME=/home/app TMPDIR=/tmp
USER app
# -B: beat (tugas berkala, mis. cleanup per jam) di proses yang sama; jadwal di /tmp (root FS read-only)
CMD ["celery", "-A", "app.worker", "worker", "--loglevel=info", "--concurrency=2", "-B", "-s", "/tmp/celerybeat-schedule"]
