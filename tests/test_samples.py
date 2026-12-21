import pathlib

import pytest

import pmdpy as pmd

FIX = pathlib.Path(__file__).parent / "fixtures" / "samples"
VALID = sorted(FIX.glob("*.pmd"))
INVALID = sorted((FIX / "invalid").glob("*.pmd"))


def read(p):
    return p.read_text(encoding="utf-8")


@pytest.mark.parametrize("path", VALID, ids=[p.name for p in VALID])
def test_official_valid_samples_have_no_issues(path):
    assert pmd.check(read(path)) == []


@pytest.mark.parametrize("path", INVALID, ids=[p.stem for p in INVALID])
def test_official_invalid_samples_report_their_error(path):
    codes = [i.code for i in pmd.check(read(path))]
    assert path.stem in codes, codes


def test_fixture_counts():
    assert len(VALID) == 5 and len(INVALID) == 23
