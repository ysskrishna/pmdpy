import pytest

import pmdpy as pmd

BASE = "%PMD-0.1\n%PMD:meta\ntitle: T\n%PMD:body\nText.\n"
GOOD = "version 1\nface serif\npage 595276 841890 1\nanchor 70866 70866 top\nfont 0 11000 000000 liga=0\ntext 90626 70866 Hello 118834 world.\nrect 70866 120466 66934 550 000000\nimage 0 0 10 10 pic\nlink 0 0 10 10 #top\nblock 3\nblock 4 2\nmarker 5\nlang en\nlang\nheading 1 2 0\ncomment 1 2 3 4 0\nfield 1 2 3 4 name\n"
ASSETS = "%PMD:asset serif font/ttf base64\nAAAA\n%PMD:asset pic image/png base64\nAAAA\n"


def doc(layout, assets=ASSETS):
    return BASE + assets + "%PMD:layout\n" + layout + "%PMD:end\n"


def codes(text):
    return [i.code for i in pmd.check(text)]


def test_well_formed_layout_is_clean():
    assert codes(doc(GOOD)) == []


@pytest.mark.parametrize("layout,code", [
    ("page 1 1 1\n", "bad-layout"),                                    # no version first
    ("version 2\n", "unsupported-layout"),
    ("version 1\nface nope\n", "bad-layout"),                          # not an asset
    ("version 1\nface pic\n", "bad-layout"),                           # image, not a font
    ("version 1\nface serif\npage 1 1 1\nimage 0 0 1 1 serif\n", "bad-layout"),   # font, not an image
    ("version 1\nface serif\npage 1 1 1\nrect 0 0 1 1 FFFFFF\n", "bad-layout"),   # upper-case colour
    ("version 1\nface serif\npage 1 1 1\nrect 01 0 1 1 ffffff\n", "bad-layout"),  # leading zero
    ("version 1\nface serif\npage 1 1 1\nrect +1 0 1 1 ffffff\n", "bad-layout"),  # plus sign
    ("version 1\nface serif\npage 1 1 1\nfont 3 1000 000000\ntext 1 1 a\n", "bad-layout"),  # face 3 does not exist
    ("version 1\nface serif\npage 1 1 1\ntext 1 1 a\n", "bad-layout"),  # no font in force
    ("version 1\nface serif\npage 1 1 1\nfont 0 1000 000000\ntext 1 1\n", "bad-layout"),
    ("version 1\nface serif\npage 1 1 1\nfont 0 1000 000000\ntext 1 1 a\\q\n", "bad-layout"),  # bad escape
    ("version 1\nface serif\npage 1 1 1\n\nrect 0 0 1 1 ffffff\n", "bad-layout"),   # empty line
    ("version 1\nface serif\npage 1 1 1\nrect  0 0 1 1 ffffff\n", "bad-layout"),    # double space
    ("version 1\nface serif\nzzz 1\n", "bad-layout"),                  # unknown record
    ("version 1\nrect 0 0 1 1 ffffff\n", "bad-layout"),                # record before first page
    ("version 1\nversion 1\n", "bad-layout"),
])
def test_layout_errors(layout, code):
    assert code in codes(doc(layout))


def test_escaped_words_and_features():
    ok = "version 1\nface serif\npage 1 1 1\nfont 0 1000 000000 tnum=1 liga=0\ntext 1 1 a\\sb 5 c\\\\d\n"
    assert codes(doc(ok)) == []


def test_layout_section_round_trips_through_dumps():
    text = doc(GOOD)
    d = pmd.parse(text)
    assert d.layout.startswith("version 1")
    assert pmd.check(d.dumps()) == []
