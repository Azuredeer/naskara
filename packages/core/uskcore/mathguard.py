# Disalin dari poc/awpoc/mathguard.py (PoC tetap tidak diubah).
"""Validasi allowlist untuk isi node `equation` (latex_math).

Ini satu-satunya tempat input pengguna masuk ke LaTeX tanpa di-escape, jadi
yang lolos hanya: karakter ASCII aman + perintah matematika di allowlist.
Environment (\\begin/\\end), definisi makro, I/O file, dan Lua ditolak.
"""



import re

ALLOWED_COMMANDS: frozenset[str] = frozenset(
    # Huruf Yunani
    """alpha beta gamma delta epsilon varepsilon zeta eta theta vartheta iota kappa lambda mu nu xi
    pi varpi rho varrho sigma varsigma tau upsilon phi varphi chi psi omega
    Gamma Delta Theta Lambda Xi Pi Sigma Upsilon Phi Psi Omega"""
    # Struktur
    """ frac dfrac tfrac sqrt binom sum prod int iint iiint oint lim limsup liminf
    left right big Big bigg Bigg middle"""
    # Operator & relasi
    """ cdot times div pm mp ast star circ bullet leq geq neq approx equiv sim simeq cong propto
    ll gg in notin ni subset subseteq supset supseteq cup cap setminus emptyset forall exists
    neg land lor rightarrow leftarrow leftrightarrow Rightarrow Leftarrow Leftrightarrow to mapsto
    infty partial nabla ldots cdots vdots ddots prime mid parallel perp angle degree"""
    # Aksen & gaya
    """ bar hat tilde vec dot ddot overline underline widehat widetilde
    mathrm mathbf mathit mathsf mathtt mathbb mathcal text"""
    # Fungsi
    """ sin cos tan cot sec csc arcsin arccos arctan sinh cosh tanh log ln lg exp max min sup inf
    det arg deg dim gcd ker Pr"""
    # Spasi
    """ quad qquad""".split()
)

# Perintah satu karakter non-huruf yang aman.
ALLOWED_SYMBOL_COMMANDS: frozenset[str] = frozenset({",", ";", "!", ":", "{", "}", "|", " "})

_SAFE_CHARS = set(
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    " +-*/=<>()[]|,.;:'!^_{}"
)
_TOKEN = re.compile(r"\\([A-Za-z]+|.)|(.)", re.DOTALL)
MAX_BRACE_DEPTH = 20
MAX_LENGTH = 2000


class MathError(ValueError):
    pass


def check_math(src: str) -> None:
    """Raise MathError jika `src` tidak aman. Tidak mengembalikan apa pun jika lolos."""
    if not src.strip():
        raise MathError("Persamaan kosong")
    if len(src) > MAX_LENGTH:
        raise MathError("Persamaan terlalu panjang")
    if "^^" in src:  # notasi caret TeX dapat menghasilkan karakter apa pun, termasuk backslash
        raise MathError("Urutan '^^' tidak diizinkan")
    depth = 0
    for m in _TOKEN.finditer(src):
        cmd, ch = m.group(1), m.group(2)
        if cmd is not None:
            if len(cmd) == 1 and not cmd.isalpha():
                if cmd not in ALLOWED_SYMBOL_COMMANDS:
                    raise MathError(f"Perintah '\\{cmd}' tidak diizinkan")
            elif cmd not in ALLOWED_COMMANDS:
                raise MathError(f"Perintah '\\{cmd}' tidak diizinkan")
            continue
        if ch not in _SAFE_CHARS:
            raise MathError(f"Karakter {ch!r} tidak diizinkan dalam persamaan")
        if ch == "{":
            depth += 1
            if depth > MAX_BRACE_DEPTH:
                raise MathError("Kurung kurawal terlalu dalam")
        elif ch == "}":
            depth -= 1
            if depth < 0:
                raise MathError("Kurung kurawal tidak seimbang")
    if depth != 0:
        raise MathError("Kurung kurawal tidak seimbang")
    if src.rstrip().endswith("\\"):
        raise MathError("Persamaan tidak boleh diakhiri backslash")
