import pytest

from source_ledger.adapters.model import MockModel
from source_ledger.app.service import Service
from source_ledger.config import Settings
from source_ledger.iface.shared import Workspace


@pytest.fixture
def workspace(tmp_path):
    ctx = Workspace(Settings(tmp_path, ''), Service, MockModel())
    ctx.store.save_config({
        'base_url': 'http://127.0.0.1:8766/v1',
        'model': 'mock-model',
        'cipher': ctx.secrets.encrypt('sk-test'),
        'hint': '••••test',
        'verified': False,
    })
    return ctx


@pytest.fixture
def seeded_case(workspace):
    case = workspace.service.seed()
    return case
