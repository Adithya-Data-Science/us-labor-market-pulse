"""Regression checks for the Streamlit dashboard's Plotly chart identifiers."""
import ast
from pathlib import Path


def test_plotly_chart_calls_have_unique_explicit_keys():
    """Prevent StreamlitDuplicateElementId after charts appear in multiple tabs."""
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    tree = ast.parse(app_path.read_text(encoding="utf-8"))
    keys = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not (isinstance(func, ast.Attribute) and func.attr == "plotly_chart"):
            continue
        names = {item.arg: item.value for item in node.keywords}
        assert "key" in names, f"Plotly chart at line {node.lineno} lacks a key"
        keys.append(ast.unparse(names["key"]))
    assert len(keys) >= 9, "Expected all overview and deep-dive charts"
    assert len(keys) == len(set(keys)), "Plotly chart keys must be unique by call site"
