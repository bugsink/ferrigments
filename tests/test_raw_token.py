import bz2
import gzip

from ferrigments import highlight
from ferrigments.formatters import RawTokenFormatter
from ferrigments.lexers import PythonLexer


def test_raw_token():
    code = "2 + α"
    raw = highlight(code, PythonLexer(), RawTokenFormatter())
    assert b"Token.Name\t'\\u03b1'\n" in raw
    assert gzip.decompress(highlight(code, PythonLexer(), RawTokenFormatter(compress="gz"))) == raw
    assert bz2.decompress(highlight(code, PythonLexer(), RawTokenFormatter(compress="bz2"))) == raw


def test_raw_token_error_color():
    # ``error_color`` wraps Error tokens in an ANSI color. The output stream is
    # binary, so the colorized line must stay bytes (regression test for the
    # ``str``/``bytes`` mix that crashed the formatter).
    from ferrigments.console import codes

    out = highlight("$", PythonLexer(), RawTokenFormatter(error_color="red"))
    assert out == (
        codes["red"].encode()
        + b"Token.Error\t'$'\n"
        + codes["reset"].encode()
        + b"Token.Text.Whitespace\t'\\n'\n"
    )
