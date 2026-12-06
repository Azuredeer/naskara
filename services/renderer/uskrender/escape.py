"""Escaping teks pengguna menjadi LaTeX aman.

Setiap teks dari pengguna WAJIB melewati `escape_tex`. Hasilnya hanya berisi
karakter biasa atau urutan escape yang ada di `ESCAPES`, sehingga tidak bisa
memanggil perintah LaTeX apa pun.
"""

import re

ESCAPES: dict[str, str] = {
    "\\": r"\textbackslash{}",
    "{": r"\{",
    "}": r"\}",
    "$": r"\$",
    "&": r"\&",
    "#": r"\#",
    "%": r"\%",
    "_": r"\_",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
    # Kurung siku dibungkus agar tidak terbaca sebagai argumen opsional (mis. "\\[" setelah baris baru
    # atau "\item[...]"); tampilannya tetap sama.
    "[": r"{[}",
    "]": r"{]}",
}

# Karakter kontrol (kecuali tab/newline yang dinormalisasi jadi spasi) dibuang.
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_WHITESPACE = re.compile(r"[\t\r\n]+")
_SPECIALS = re.compile("[" + re.escape("".join(ESCAPES)) + "]")


def escape_tex(text: str) -> str:
    text = _CONTROL.sub("", text)
    text = _WHITESPACE.sub(" ", text)
    return _SPECIALS.sub(lambda m: ESCAPES[m.group(0)], text)
