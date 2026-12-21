import json
import os
import pathlib
import subprocess
import sys

FIX = pathlib.Path(__file__).parent / "fixtures" / "samples"
SRC = str(pathlib.Path(__file__).parent.parent / "src")


def run(*args):
    env = dict(os.environ, PYTHONPATH=SRC + os.pathsep + os.environ.get("PYTHONPATH", ""))
    return subprocess.run([sys.executable, "-m", "pmdpy", *args], capture_output=True, text=True, env=env)


def test_check_ok_and_fail():
    r = run("check", str(FIX / "invoice.pmd"))
    assert r.returncode == 0 and r.stdout.strip().endswith(": ok")
    r = run("check", str(FIX / "invalid" / "wrong-value.pmd"))
    assert r.returncode == 1 and "wrong-value" in r.stdout


def test_json(tmp_path):
    r = run("json", str(FIX / "form.pmd"))
    data = json.loads(r.stdout)
    assert data["version"] == "0.1" and data["form"]


def test_recalc_writes_file(tmp_path):
    out = tmp_path / "fixed.pmd"
    r = run("recalc", str(FIX / "invalid" / "wrong-value.pmd"), str(out))
    assert r.returncode == 0
    assert run("check", str(out)).returncode == 0


def test_pack(tmp_path):
    (tmp_path / "body.md").write_text("# Report {#top}\n\n![Chart](asset:chart)\n", encoding="utf-8")
    (tmp_path / "chart.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"/>', encoding="utf-8")
    out = tmp_path / "r.pmd"
    r = run("pack", str(tmp_path / "body.md"), "-o", str(out), "--meta", "title=Report", "--asset", f"chart={tmp_path / 'chart.svg'}")
    assert r.returncode == 0, r.stderr
    assert "%PMD:asset chart image/svg+xml utf8" in out.read_text(encoding="utf-8")


def test_pack_rejects_bad_meta_and_unknown_asset_type(tmp_path):
    (tmp_path / "body.md").write_text("Text.\n", encoding="utf-8")
    (tmp_path / "x.bin").write_bytes(b"\x00")
    out = tmp_path / "r.pmd"
    assert run("pack", str(tmp_path / "body.md"), "-o", str(out), "--meta", "no-equals").returncode == 2
    assert run("pack", str(tmp_path / "body.md"), "-o", str(out), "--meta", "a:b=c").returncode == 2
    r = run("pack", str(tmp_path / "body.md"), "-o", str(out), "--asset", f"x={tmp_path / 'x.bin'}")
    assert r.returncode == 2 and not out.exists()


def test_pack_font_is_base64_with_font_type(tmp_path):
    (tmp_path / "body.md").write_text("Text.\n", encoding="utf-8")
    (tmp_path / "f.ttf").write_bytes(bytes(range(256)))
    out = tmp_path / "r.pmd"
    r = run("pack", str(tmp_path / "body.md"), "-o", str(out), "--asset", f"f={tmp_path / 'f.ttf'}")
    assert r.returncode == 0, r.stderr
    assert "%PMD:asset f font/ttf base64" in out.read_text(encoding="utf-8")
