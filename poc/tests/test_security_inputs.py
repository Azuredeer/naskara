"""Escaping teks & allowlist persamaan."""

import re

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from awpoc.escape import ESCAPES, escape_tex
from awpoc.mathguard import MathError, check_math

_SEQ = re.compile("|".join(re.escape(v) for v in sorted(ESCAPES.values(), key=len, reverse=True)))


def test_escape_specials():
    assert escape_tex(r"50% & $5 #1 a_b {x} ~ ^ \ ") == (
        r"50\% \& \$5 \#1 a\_b \{x\} \textasciitilde{} \textasciicircum{} \textbackslash{} "
    )


def test_escape_injection_is_literal():
    out = escape_tex(r"\input{/etc/passwd}\write18{rm -rf /}")
    assert "\\input" not in out and "\\write18" not in out
    assert out.startswith(r"\textbackslash{}input\{")


def test_control_chars_and_newlines():
    assert escape_tex("a\x00b\x1b\nc\td") == "ab c d"


@settings(max_examples=500)
@given(st.text())
def test_escape_output_has_no_live_specials(s):
    """Setelah membuang urutan escape yang dikenal, tidak boleh tersisa karakter khusus TeX."""
    stripped = _SEQ.sub("", escape_tex(s))
    assert not set(stripped) & set(ESCAPES), stripped


@pytest.mark.parametrize("src", [
    r"y = mx + c",
    r"\frac{a}{b} + \sqrt{x^2 + y^2}",
    r"\sum_{i=1}^{n} \beta_i x_i + \varepsilon",
    r"\left( \int_0^\infty e^{-x} \, dx \right)",
    r"\mathbb{R} \subseteq \mathcal{C}",
    r"\text{rata-rata} = \bar{x}",
    r"a \leq b \neq c",
])
def test_math_allowed(src):
    check_math(src)


@pytest.mark.parametrize("src", [
    r"\input{/etc/passwd}",
    r"\include{x}",
    r"\write18{rm -rf /}",
    r"\immediate\write18{x}",
    r"\directlua{os.execute('x')}",
    r"\def\x{y}",
    r"\catcode`\^=0",
    r"\csname input\endcsname",
    r"\begin{verbatim}",
    r"\end{equation} \input{x}",
    r"x ^^5cinput{y}",
    r"\openin1=x",
    r"x \\ y",
    r"\]\input{x}\[",
    r"a # b",
    r"a % comment",
    r"a $ b",
    r"a & b",
    r"{{x}",
    r"x}",
    r"x \ ",
    r"\mathrm{\input{x}}",
    "",
    "x" * 2001,
])
def test_math_rejected(src):
    with pytest.raises(MathError):
        check_math(src)
