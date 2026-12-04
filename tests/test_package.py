from pathlib import Path

import source_ledger


def test_package_contains_web_resources():
    root = Path(source_ledger.__file__).parent
    assert (root / 'templates' / 'base.html').is_file()
    assert (root / 'static' / 'app.css').is_file()
    assert (root / 'migrations' / 'env.py').is_file()
    assert (root / 'migrations' / 'versions' / '0001_workspace.py').is_file()
