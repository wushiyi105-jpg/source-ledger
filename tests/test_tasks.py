import pytest
from fastapi.testclient import TestClient

from source_ledger.app.model_tasks import export_result, fingerprint
from source_ledger.domain.errors import Conflict, DomainError
from source_ledger.iface.web import create_app


def make_task(workspace, case, goal='逐项核对主张并给出报告'):
    scope = [x['id'] for x in workspace.service.catalog(case)]
    confirmation = workspace.tasks.preview(case['id'], goal, scope)
    task_id = workspace.store.confirm(confirmation['id'], fingerprint(workspace.store.config()))
    return scope, confirmation, task_id


def test_task_runs_planner_and_three_reports(workspace, seeded_case):
    scope, confirmation, task_id = make_task(workspace, seeded_case)
    workspace.tasks.run(task_id)
    task = workspace.store.task(task_id)
    assert task['status'] == 'done'
    assert task['calls'] == 5
    result = workspace.store.get(task['result_id'])
    assert result['kind'] == 'result'
    assert result['data']['source_hashes']
    assert result['data']['reports']['judge']['items'][0]['refs']
    assert result['data']['observations'][0]['tool'] == 'read_sources'


def test_config_change_pauses_before_model_call(workspace, seeded_case):
    _, _, task_id = make_task(workspace, seeded_case)
    workspace.store.save_config({
        'base_url': 'http://127.0.0.1:9998/v1', 'model': 'changed',
        'cipher': workspace.secrets.encrypt('sk-other'), 'hint': '••••ther', 'verified': False,
    })
    workspace.tasks.run(task_id)
    task = workspace.store.task(task_id)
    assert task['status'] == 'needs_confirmation'
    assert '配置变化' in task['error']
    assert task['calls'] == 0


def test_source_revision_change_marks_stale(workspace, seeded_case):
    _, _, task_id = make_task(workspace, seeded_case)
    workspace.store.update(seeded_case['id'], seeded_case['revision'], {**seeded_case['data'], 'question': 'changed'})
    workspace.tasks.run(task_id)
    task = workspace.store.task(task_id)
    assert task['status'] == 'stale'
    assert task['calls'] == 0


def test_cancel_prevents_late_result(workspace, seeded_case):
    _, _, task_id = make_task(workspace, seeded_case)
    workspace.store.cancel(task_id)
    workspace.tasks.run(task_id)
    assert workspace.store.task(task_id)['status'] == 'cancelled'


def test_budget_and_lease_are_bounded(workspace, seeded_case):
    _, _, task_id = make_task(workspace, seeded_case)
    assert workspace.store.acquire(task_id, 'owner-1') is True
    for _ in range(8):
        assert workspace.store.reserve(task_id, 'owner-1', 8) is True
    assert workspace.store.reserve(task_id, 'owner-1', 8) is False


def test_confirmation_rejects_changed_config(workspace, seeded_case):
    scope = [x['id'] for x in workspace.service.catalog(seeded_case)]
    confirmation = workspace.tasks.preview(seeded_case['id'], '核对', scope)
    old = workspace.store.config()
    workspace.store.save_config({**old, 'model': 'changed'})
    with pytest.raises(Conflict):
        workspace.store.confirm(confirmation['id'], fingerprint(workspace.store.config()))


def test_manual_verdict_and_exports(workspace, seeded_case):
    source_id = seeded_case['data']['sources'][0]['id']
    case = workspace.service.record_verdict(seeded_case['id'], seeded_case['revision'], 'C-001', 'supported',
                                            'archive supports 30 days', source_id + ':1-2')
    assert case['data']['verdicts']['C-001']['references'][0]['quote']
    json_text, json_media, _ = workspace.service.export(case, 'json')
    md_text, md_media, _ = workspace.service.export(case, 'markdown')
    csv_text, csv_media, _ = workspace.service.export(case, 'csv')
    assert '30 days' in json_text and json_media == 'application/json'
    assert '人工核验记录' in md_text and md_media == 'text/markdown'
    assert 'claim_id' in csv_text and csv_media == 'text/csv'


def test_duplicate_source_is_rejected(workspace, seeded_case):
    source = seeded_case['data']['sources'][0]
    with pytest.raises(DomainError, match='同样正文'):
        workspace.service.add_source(seeded_case['id'], seeded_case['revision'], 'Copy', source['text'],
                                     'https://example.invalid/copy', '2026-01-01')


def test_result_markdown_keeps_status_and_line_citations():
    data = {
        'subject_id': 'case-1', 'subject_revision': 3,
        'reports': {
            key: {'summary': key + ' summary', 'items': [], 'unknowns': []}
            for key in ('judge', 'explain', 'generate')
        },
        'evidence': {
            'S-a:1-2': {
                'label': 'Source A · L1–2',
                'source': {'id': 'S-a', 'sha256': 'a' * 64, 'start_line': 1, 'end_line': 2},
            },
        },
        'evaluations': [],
    }
    data['reports']['judge']['items'] = [{
        'title': 'C-001 · archive retention', 'body': 'Archive supports 30 days.',
        'refs': ['S-a:1-2'], 'unverified': ['S-missing:1-2'], 'status': status,
    } for status in ('supported', 'contradicted', 'mixed', 'unknown')]
    text = export_result({'title': 'Fact check', 'data': data})
    for status in ('supported', 'contradicted', 'mixed', 'unknown'):
        assert '- 状态：' + status in text
    assert text.count('- 状态：') == 4
    assert 'C-001 · archive retention' in text
    assert 'S-a L1–2' in text
    assert 'SHA aaaaaaaaaaaa' in text
    assert '待核实引用：S-missing:1-2' in text


def test_confirmation_get_page_is_readable(workspace, seeded_case):
    scope = [x['id'] for x in workspace.service.catalog(seeded_case)]
    confirmation = workspace.tasks.preview(seeded_case['id'], '核对', scope)
    app = create_app(settings=workspace.settings, model=workspace.model)
    with TestClient(app) as client:
        response = client.get('/app/assistant/confirm/' + confirmation['id'])
        assert response.status_code == 200
        assert '确认' in response.text
