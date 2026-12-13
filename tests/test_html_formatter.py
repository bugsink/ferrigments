"""
    Pygments HTML formatter tests
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

    :copyright: Copyright 2006-present by the Pygments team, see AUTHORS.
    :license: BSD, see LICENSE for details.
"""

import os
import re
import tempfile
from io import StringIO
from os import path

import pytest

from ferrigments.formatters import HtmlFormatter, NullFormatter
from ferrigments.lexers import PythonLexer
from ferrigments.style import Style
from ferrigments.token import Name, Token
from ferrigments.util import html_escape

TESTDIR = path.dirname(path.abspath(__file__))
TESTFILE = path.join(TESTDIR, 'test_html_formatter.py')

with open(TESTFILE, encoding='utf-8') as fp:
    tokensource = list(PythonLexer().get_tokens(fp.read()))


def test_correct_output():
    hfmt = HtmlFormatter(nowrap=True)
    houtfile = StringIO()
    hfmt.format(tokensource, houtfile)

    nfmt = NullFormatter()
    noutfile = StringIO()
    nfmt.format(tokensource, noutfile)

    stripped_html = re.sub('<.*?>', '', houtfile.getvalue())
    # The formatter escapes token values as element text content, where the
    # quote characters do not need escaping (quote=False), so compare against
    # text escaped the same way.
    escaped_text = html_escape(noutfile.getvalue(), quote=False)
    assert stripped_html == escaped_text


def test_quotes_in_token_text_are_not_escaped():
    # Token values are emitted as element text content, so " and ' are left
    # as-is (html.escape(..., quote=False)); only &, < and > are escaped.
    # This documents the behaviour introduced in PR #3185.
    fmt = HtmlFormatter(nowrap=True)
    outfile = StringIO()
    fmt.format([(Token.Text, 'a "b" \'c\' & <d>\n')], outfile)
    output = outfile.getvalue()

    assert '"b"' in output       # double quotes stay literal
    assert "'c'" in output       # single quotes stay literal
    assert '&quot;' not in output
    assert '&#x27;' not in output
    assert '&amp;' in output      # ampersand is still escaped
    assert '&lt;d&gt;' in output  # angle brackets are still escaped


def test_external_css():
    # test correct behavior
    # CSS should be in /tmp directory
    fmt1 = HtmlFormatter(full=True, cssfile='fmt1.css', outencoding='utf-8')
    # CSS should be in TESTDIR (TESTDIR is absolute)
    fmt2 = HtmlFormatter(full=True, cssfile=path.join(TESTDIR, 'fmt2.css'),
                         outencoding='utf-8')
    tfile = tempfile.NamedTemporaryFile(suffix='.html')
    fmt1.format(tokensource, tfile)
    try:
        fmt2.format(tokensource, tfile)
        assert path.isfile(path.join(TESTDIR, 'fmt2.css'))
    except OSError:
        # test directory not writable
        pass
    tfile.close()

    assert path.isfile(path.join(path.dirname(tfile.name), 'fmt1.css'))
    os.unlink(path.join(path.dirname(tfile.name), 'fmt1.css'))
    try:
        os.unlink(path.join(TESTDIR, 'fmt2.css'))
    except OSError:
        pass


def test_all_options():
    def check(optdict):
        outfile = StringIO()
        fmt = HtmlFormatter(**optdict)
        fmt.format(tokensource, outfile)

    for optdict in [
        dict(nowrap=True),
        dict(linenos=True, full=True),
        dict(linenos=True, linespans='L'),
        dict(hl_lines=[1, 5, 10, 'xxx']),
        dict(hl_lines=[1, 5, 10], noclasses=True),
    ]:
        check(optdict)

    for linenos in [False, 'table', 'inline']:
        for noclasses in [False, True]:
            for linenospecial in [0, 5]:
                for anchorlinenos in [False, True]:
                    optdict = dict(
                        linenos=linenos,
                        noclasses=noclasses,
                        linenospecial=linenospecial,
                        anchorlinenos=anchorlinenos,
                    )
                    check(optdict)


def test_linespans():
    outfile = StringIO()
    fmt = HtmlFormatter(linespans='L', anchorlinenos=True, linenos="inline")
    fmt.format(tokensource, outfile)
    html = outfile.getvalue()
    assert re.search(r"""<span id="L-1">\s*<a href="#L-1"><span\s*class="linenos">\s*1</span></a>""", html)


def test_lineanchors():
    optdict = dict(lineanchors="foo")
    outfile = StringIO()
    fmt = HtmlFormatter(**optdict)
    fmt.format(tokensource, outfile)
    html = outfile.getvalue()
    assert re.search("<pre>\\s*<span>\\s*</span>\\s*<a id=\"foo-1\" name=\"foo-1\" href=\"#foo-1\">", html)


def test_lineanchors_with_startnum():
    optdict = dict(lineanchors="foo", linenostart=5)
    outfile = StringIO()
    fmt = HtmlFormatter(**optdict)
    fmt.format(tokensource, outfile)
    html = outfile.getvalue()
    assert re.search("<pre>\\s*<span>\\s*</span>\\s*<a id=\"foo-5\" name=\"foo-5\" href=\"#foo-5\">", html)


def test_valid_output():
    # test all available wrappers
    fmt = HtmlFormatter(full=True, linenos=True, noclasses=True,
                        outencoding='utf-8')

    handle, pathname = tempfile.mkstemp('.html')
    with os.fdopen(handle, 'w+b') as tfile:
        fmt.format(tokensource, tfile)
    catname = os.path.join(TESTDIR, 'dtds', 'HTML4.soc')
    try:
        import subprocess
        po = subprocess.Popen(['nsgmls', '-s', '-c', catname, pathname],
                              stdout=subprocess.PIPE)
        ret = po.wait()
        output = po.stdout.read()
        po.stdout.close()
    except OSError:
        # nsgmls not available
        pass
    else:
        if ret:
            print(output)
        assert not ret, 'nsgmls run reported errors'

    os.unlink(pathname)


@pytest.mark.parametrize('linenos', ['inline', 'table'])
def test_noclasses_escapes_style_attributes(linenos):
    color = 'var(--accent,/*"A&B"*/red)'
    escaped_color = 'var(--accent,/*&quot;A&amp;B&quot;*/red)'

    class CustomStyle(Style):
        background_color = color
        highlight_color = color
        line_number_color = color
        line_number_special_background_color = color
        styles = {Name: color}

    fmt = HtmlFormatter(style=CustomStyle, noclasses=True, linenos=linenos, linenospecial=2,
                        hl_lines=[1], cssstyles=f'outline-color: {color}')
    outfile = StringIO()
    fmt.format(PythonLexer().get_tokens('hello\nworld\n'), outfile)
    output = outfile.getvalue()

    assert f'style="background: {escaped_color}; outline-color: {escaped_color}"' in output
    assert f'style="background-color: {escaped_color}"' in output
    assert f'style="color: {escaped_color}">hello</span>' in output
    assert f'style="color: {escaped_color}; background-color: transparent;' in output
    assert f'style="color: #000000; background-color: {escaped_color};' in output
    assert f'.n {{ color: {color} }}' in fmt.get_style_defs()


def test_get_style_defs_contains_pre_style():
    style_defs = HtmlFormatter().get_style_defs().splitlines()
    assert style_defs[0] == 'pre { line-height: 125%; }'


def test_get_style_defs_contains_default_line_numbers_styles():
    style_defs = HtmlFormatter().get_style_defs().splitlines()

    assert style_defs[1] == (
        'td.linenos .normal '
        '{ color: inherit; background-color: transparent; padding-left: 5px; padding-right: 5px; }'
    )
    assert style_defs[2] == (
        'span.linenos '
        '{ color: inherit; background-color: transparent; padding-left: 5px; padding-right: 5px; }'
    )


def test_get_style_defs_contains_style_specific_line_numbers_styles():
    class TestStyle(Style):
        line_number_color = '#ff0000'
        line_number_background_color = '#0000ff'
        line_number_special_color = '#00ff00'
        line_number_special_background_color = '#ffffff'

    style_defs = HtmlFormatter(style=TestStyle).get_style_defs().splitlines()

    assert style_defs[1] == (
        'td.linenos .normal '
        '{ color: #ff0000; background-color: #0000ff; padding-left: 5px; padding-right: 5px; }'
    )
    assert style_defs[2] == (
        'span.linenos '
        '{ color: #ff0000; background-color: #0000ff; padding-left: 5px; padding-right: 5px; }'
    )
    assert style_defs[3] == (
        'td.linenos .special '
        '{ color: #00ff00; background-color: #ffffff; padding-left: 5px; padding-right: 5px; }'
    )
    assert style_defs[4] == (
        'span.linenos.special '
        '{ color: #00ff00; background-color: #ffffff; padding-left: 5px; padding-right: 5px; }'
    )


def test_get_style_defs_allows_transparent_color():
    class TransparentStyle(Style):
        styles = {
            Name: 'transparent bg:transparent border:transparent',
        }

    ndef = TransparentStyle.style_for_token(Name)
    assert ndef['color'] == 'transparent'
    assert ndef['bgcolor'] == 'transparent'
    assert ndef['border'] == 'transparent'

    assert (
        '.n { color: transparent; background-color: transparent; '
        'border: 1px solid transparent } /* Name */'
    ) in HtmlFormatter(style=TransparentStyle).get_style_defs()


@pytest.mark.parametrize(
    "formatter_kwargs, style_defs_args, assert_starts_with, assert_contains",
    [
        [{}, [], ".", []],
        [{"cssclass": "foo"}, [], ".foo .", []],
        [{"cssclass": "foo"}, [".bar"], ".bar .", []],
        [{"cssclass": "foo"}, [[".bar", ".baz"]], ".ba", [".bar .", ".baz ."]],
    ]
)
def test_get_token_style_defs_uses_css_prefix(
    formatter_kwargs, style_defs_args, assert_starts_with, assert_contains
):
    formatter = HtmlFormatter(**formatter_kwargs)

    for line in formatter.get_token_style_defs(*style_defs_args):
        assert line.startswith(assert_starts_with)
        for s in assert_contains:
            assert s in line


def test_get_background_style_defs_uses_multiple_css_prefixes():
    formatter = HtmlFormatter()

    lines = formatter.get_background_style_defs([".foo", ".bar"])
    assert lines[0].startswith(".foo .hll, .bar .hll {")
    assert lines[1].startswith(".foo , .bar {")


def test_unicode_options():
    fmt = HtmlFormatter(title='Föö',
                        cssclass='bär',
                        cssstyles='div:before { content: \'bäz\' }',
                        encoding='utf-8')
    handle, pathname = tempfile.mkstemp('.html')
    with os.fdopen(handle, 'w+b') as tfile:
        fmt.format(tokensource, tfile)


def test_ctags():
    try:
        import ctags # noqa: F401
    except ImportError:
        # we can't check without the ctags module, but at least check the exception
        assert pytest.raises(
            RuntimeError, HtmlFormatter, tagsfile='tests/support/tags'
        )
    else:
        # this tagfile says that test_ctags() is on line 165, even if it isn't
        # anymore in the actual source
        fmt = HtmlFormatter(tagsfile='tests/support/tags', lineanchors='L',
                            tagurlformat='%(fname)s%(fext)s')
        outfile = StringIO()
        fmt.format(tokensource, outfile)
        assert '<a href="test_html_formatter.py#L-165">test_ctags</a>' \
            in outfile.getvalue()


def test_ctags_link_escapes_href(monkeypatch):
    fmt = HtmlFormatter(lineanchors='section&line',
                        tagurlformat='%(path)s%(fname)s%(fext)s?view=source&tab=1')
    fmt.tagsfile = 'tags'
    monkeypatch.setattr(fmt, '_lookup_ctag', lambda token: ('src/research&notes.py', 42))
    outfile = StringIO()
    fmt.format([(Name, 'hello'), (Token.Text.Whitespace, '\n')], outfile)

    assert ('href="src/research&amp;notes.py?view=source&amp;tab=1#section&amp;line-42"'
            '>hello</a>') in outfile.getvalue()


def test_ctags_does_not_change_cached_token_text(monkeypatch):
    fmt = HtmlFormatter(nowrap=True, tagurlformat='%(fname)s')
    fmt.tagsfile = 'tags'
    monkeypatch.setattr(fmt, '_lookup_ctag', lambda token: ('index', 1))
    outfile = StringIO()
    fmt.format([(Name, 'hello'), (Token.Text, 'hello')], outfile)
    assert outfile.getvalue().count('<a href=') == 1


def test_filename():
    optdict = dict(filename="test.py")
    outfile = StringIO()
    fmt = HtmlFormatter(**optdict)
    fmt.format(tokensource, outfile)
    html = outfile.getvalue()
    assert re.search("<span class=\"filename\">test.py</span><pre>", html)


def test_filename_none():
    fmt = HtmlFormatter(filename=None)
    assert fmt.filename == ''
    outfile = StringIO()
    fmt.format(tokensource, outfile)
    assert '<span class="filename">' not in outfile.getvalue()


def test_debug_token_types():
    fmt_nod_token_types = HtmlFormatter(debug_token_types=False)
    outfile_nod_token_types = StringIO()
    fmt_nod_token_types.format(tokensource, outfile_nod_token_types)
    html_nod_token_types = outfile_nod_token_types.getvalue()
    assert '<span class="n" title="Name">TESTDIR</span>' not in html_nod_token_types

    fmt_debug_token_types = HtmlFormatter(debug_token_types=True)
    outfile_debug_token_types = StringIO()
    fmt_debug_token_types.format(tokensource, outfile_debug_token_types)
    html_debug_token_types = outfile_debug_token_types.getvalue()
    assert '<span class="n" title="Name">TESTDIR</span>' in html_debug_token_types


@pytest.mark.parametrize('linenos', [False, 'table'])
def test_formatter_options_are_escaped_in_rendered_html(linenos):
    fmt = HtmlFormatter(
        full=True,
        linenos=linenos,
        cssclass='bad<script>',
        cssstyles='color: "&"',
        filename='<file\'>.py',
        lineseparator='<br>',
        lineanchors='anchor"name',
        linespans='span&name',
        title='</title><script>',
        classprefix='pre"fix-',
        prestyles='color: "&"',
    )
    outfile = StringIO()
    fmt.format([(Token.Keyword, 'def\n')], outfile)
    html = outfile.getvalue()

    assert '<title>&lt;/title&gt;&lt;script&gt;</title>' in html
    assert '<h2>&lt;/title&gt;&lt;script&gt;</h2>' in html
    assert '<div class="bad&lt;script&gt;" style="color: &quot;&amp;&quot;">' in html
    assert '<span class="filename">&lt;file&#x27;&gt;.py</span>' in html
    assert '<pre style="color: &quot;&amp;&quot;">' in html
    assert '<span id="span&amp;name-1">' in html
    assert '<a id="anchor&quot;name-1" name="anchor&quot;name-1"' in html
    assert '<span class="pre&quot;fix-k">def</span>&lt;br&gt;' in html
    if linenos:
        assert '<table class="bad&lt;script&gt;table">' in html
    else:
        assert 'href="#anchor&quot;name-1"' in html


def test_none_formatter_options():
    fmt_none = HtmlFormatter(
        cssclass=None,
        cssstyles=None,
        filename=None,
        lineseparator=None,
        lineanchors=None,
        linespans=None,
        title=None,
        classprefix=None,
        prestyles=None,
    )
    assert fmt_none.cssclass == ''
    assert fmt_none.cssstyles == ''
    assert fmt_none.filename == ''
    assert fmt_none.lineseparator == ''
    assert fmt_none.lineanchors == ''
    assert fmt_none.linespans == ''
    assert fmt_none.title == ''
    assert fmt_none.classprefix == ''
    assert fmt_none.prestyles == ''


def test_html_escape_attributes_in_output():
    outfile = StringIO()
    fmt = HtmlFormatter(classprefix='"><b x="', prestyles='"><b x="')
    fmt.format([(Token.Keyword, 'def\n')], outfile)
    html = outfile.getvalue()
    assert '<b x=' not in html
    assert 'class="&quot;&gt;&lt;b x=&quot;k"' in html
    assert 'style="&quot;&gt;&lt;b x=&quot;"' in html


def test_token_type_name_is_escaped_in_attributes():
    ttype = getattr(Name, 'Weird"><b y="')
    outfile = StringIO()
    fmt = HtmlFormatter(debug_token_types=True)
    fmt.format([(ttype, 'x\n')], outfile)
    html = outfile.getvalue()
    assert '<b y=' not in html
    assert 'class="n n-Weird&quot;&gt;&lt;b y=&quot;"' in html
    assert 'title="Name.Weird&quot;&gt;&lt;b y=&quot;"' in html


def test_cssfile_is_escaped_in_link_href():
    with tempfile.TemporaryDirectory() as tmpdir:
        outfile = StringIO()
        fmt = HtmlFormatter(full=True, title='a&b',
                            cssfile=path.join(tmpdir, 'a&b.css'))
        fmt.format([(Token.Text, 'x\n')], outfile)
        html = outfile.getvalue()
    assert 'a&amp;b.css" type="text/css">' in html
    assert '<title>a&amp;b</title>' in html


def test_custom_token_name_and_text_render_as_data():
    from html.parser import HTMLParser
    from ferrigments import format

    class Spans(HTMLParser):
        def __init__(self):
            super().__init__()
            self.elements = []
            self.text = []

        def handle_starttag(self, tag, attrs):
            self.elements.append((tag, attrs))

        def handle_data(self, data):
            self.text.append(data)

    formatter = HtmlFormatter(nowrap=True, debug_token_types=True)
    parser = Spans()
    tokens = [(getattr(Name, 'Type"&'), '<sample>')]
    parser.feed(format(tokens, formatter))
    parser.close()
    assert parser.elements == [('span', [('class', 'n n-Type"&'), ('title', 'Name.Type"&')])]
    assert ''.join(parser.text) == '<sample>\n'


@pytest.mark.parametrize('linenos', [False, 'table'])
def test_wrappers_must_mark_their_own_html(linenos):
    from ferrigments import highlight
    from ferrigments.formatters.html import format_html
    from ferrigments.lexers.special import TextLexer

    class Wrapped(HtmlFormatter):
        def wrap(self, source):
            yield 0, '<aside>'
            for kind, line in source:
                yield kind, format_html('<b>{}</b>', line)

    output = highlight('<em>&', TextLexer(), Wrapped(linenos=linenos, full=True))
    assert '&lt;aside&gt;<b>&lt;em&gt;&amp;\n</b>' in output


def test_safe_string_token_value_is_still_source_text():
    from ferrigments.formatters.html import mark_safe

    outfile = StringIO()
    HtmlFormatter(nowrap=True).format([(Token.Text, mark_safe('<em>'))], outfile)
    assert outfile.getvalue() == '&lt;em&gt;\n'


def test_generated_css_selects_literal_class_names():
    fmt = HtmlFormatter(cssclass='a&b', classprefix='1x-')
    outfile = StringIO()
    fmt.format([(Token.Keyword, 'if')], outfile)
    assert 'class="a&amp;b"' in outfile.getvalue()
    assert 'class="1x-k"' in outfile.getvalue()
    assert r'.a\&b .\31 x-k {' in fmt.get_style_defs()
    assert r'#preview > pre .\31 x-k {' in fmt.get_style_defs('#preview > pre')


def test_full_document_rejects_stylesheet_end_tag():
    class Theme(Style):
        background_color = '</StYlE>'

    with pytest.raises(ValueError, match='Cannot embed a stylesheet'):
        HtmlFormatter(full=True, style=Theme).format([(Token.Text, 'sample')], StringIO())
