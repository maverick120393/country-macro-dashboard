from pathlib import Path
import re
from importlib.metadata import version

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def test_app_starts():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=15).run()
    assert not app.exception
    assert app.title[0].value == "India Macro Monitor"


def test_direct_dependencies_match_pins():
    requirements = (ROOT / "requirements.txt").read_text().splitlines()
    packages = set()
    for line in requirements:
        match = re.fullmatch(r"([\w.-]+)==([\w.+-]+)", line)
        assert match, f"Expected a version pin for {line!r}"
        package, pin = match.groups()
        assert version(package) == pin
        packages.add(package)
    assert {"pandas", "plotly", "streamlit", "pytest", "playwright"} <= packages
