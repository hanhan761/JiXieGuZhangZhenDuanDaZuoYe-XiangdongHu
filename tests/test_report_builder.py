from __future__ import annotations

import importlib.util
from pathlib import Path


def load_report_builder():
    script_path = Path(__file__).resolve().parents[1] / "scripts" / "build_standard_word_report.py"
    spec = importlib.util.spec_from_file_location("build_standard_word_report", script_path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_load_csv_strips_utf8_bom(tmp_path):
    builder = load_report_builder()
    csv_path = tmp_path / "metrics.csv"
    csv_path.write_text("\ufeffmodel,accuracy\nRandomForest,0.889\n", encoding="utf-8")

    rows = builder.load_csv(csv_path)

    assert rows == [{"model": "RandomForest", "accuracy": "0.889"}]


def test_code_file_inventory_includes_project_code():
    builder = load_report_builder()
    project_root = Path(__file__).resolve().parents[1]
    expected = {
        *(project_root / "app").rglob("*.py"),
        *(project_root / "scripts").rglob("*.py"),
        *(project_root / "src").rglob("*.py"),
        *(project_root / "tests").rglob("*.py"),
        project_root / "pyproject.toml",
        project_root / "requirements.txt",
    }

    assert expected <= set(builder.CODE_FILES)


def test_report_heading_styles_are_black():
    builder = load_report_builder()
    document = builder.init_document()

    for style_name in ["Title", "Heading 1", "Heading 2", "Heading 3"]:
        assert document.styles[style_name].font.color.rgb == builder.BLACK
