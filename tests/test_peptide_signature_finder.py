"""Run with `python -m pytest tests`."""
import json
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def finder():
    notebook = json.loads((ROOT / "peptide_signature_finder.ipynb").read_text(encoding="utf-8"))
    module = {"__name__": "finder"}
    exec("".join(notebook["cells"][0]["source"]), module)
    return module


def test_example_files(finder, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    files = iter([ROOT / "examples/sample.csv", ROOT / "examples/reference.csv"])
    monkeypatch.setitem(finder, "select_file", lambda prompt: files.__next__())
    monkeypatch.setattr("builtins.input", lambda prompt: "")
    finder["analyze_mass_spec_data"]()
    found = pd.read_csv("filtered_peptides.csv")
    assert found["peptide_signature"].tolist() == ["PEPTIDE1", "PEPTIDE3"]
    assert found["matched_mz"].tolist() == [500.25, 785.8426]
    assert found["ppm_difference"].tolist() == pytest.approx([2.0, 0.64], abs=0.01)


def test_mass_column_is_accepted(finder, tmp_path):
    path = tmp_path / "sample.csv"
    path.write_text("Mass, Intensity\n500.25,100\n")
    assert finder["read_ms_data"](path).columns.tolist() == ["m/z", "intensity"]


def test_missing_column_is_reported(finder, tmp_path, capsys):
    path = tmp_path / "reference.csv"
    path.write_text("peptide_signature\nPEPTIDE1\n")
    assert finder["read_ms_data"](path, ("peptide_signature", "m/z")) is None
    assert "missing these columns: m/z" in capsys.readouterr().out
