"""Alertes de sécurité mises de côté : la raison donnée doit rester vraie."""

from importlib.util import find_spec
from pathlib import Path

import pytest

import app


@pytest.mark.parametrize("name", ["app", "weasyprint", "pptx", "docx", "openpyxl", "pypdf", "fontTools", "segno"])
def test_imagemath_inutilise(name):
    """CVE-2026-137940 (Pillow) est ignorée parce que personne n'appelle ImageMath.

    Si ce test tombe, l'exception de ci.yml, securite.yml et osv-scanner.toml n'est plus justifiée.
    À supprimer avec elle, une fois Pillow 13.1.0 imposé dans pyproject.toml.
    """
    root = Path(app.__file__).parent if name == "app" else Path(find_spec(name).origin).parent
    files = list(root.rglob("*.py"))
    assert files
    users = [str(f) for f in files if "imagemath" in f.read_text(encoding="utf-8", errors="ignore").lower()]
    assert users == []
