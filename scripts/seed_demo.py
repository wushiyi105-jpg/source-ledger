import json
import os
import shutil
from pathlib import Path

from source_ledger.app.model_tasks import fingerprint
from source_ledger.app.service import Service
from source_ledger.config import Settings
from source_ledger.iface.shared import Workspace

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = Path(os.environ.get('SOURCE_LEDGER_ARTIFACTS', ROOT / 'artifacts')).resolve()


def main():
    ARTIFACTS.mkdir(exist_ok=True)
    for name in ('source-ledger.db', 'master.key'):
        path = ARTIFACTS / name
        if path.exists():
            path.unlink()
    shutil.rmtree(ARTIFACTS / 'ui', ignore_errors=True)
    ctx = Workspace(Settings(ARTIFACTS, ''), Service)
    ctx.store.save_config({
        'base_url': 'http://127.0.0.1:8766/v1', 'model': 'mock-model',
        'cipher': ctx.secrets.encrypt('sk-mock'), 'hint': '••••mock', 'verified': False,
    })
    case = ctx.service.seed()
    source_id = case['data']['sources'][1]['id']
    case = ctx.service.record_verdict(case['id'], case['revision'], 'C-001', 'mixed',
                                      'Archive says 30 days; update says 14 days from 2026-01-01.',
                                      source_id + ':1-2')
    scope = [x['id'] for x in ctx.service.catalog(case)]
    confirmation = ctx.tasks.preview(case['id'], '逐项核对主张与来源，标出冲突和未知项', scope)
    task_id = ctx.store.confirm(confirmation['id'], fingerprint(ctx.store.config()))
    ctx.tasks.run(task_id)
    task = ctx.store.task(task_id)
    result = ctx.store.get(task['result_id'])
    pending = ctx.tasks.preview(case['id'], '复核已有人工结论与来源哈希', scope)
    evidence_id = next(iter(result['data']['evidence']))
    demo = {'case_id': case['id'], 'claim_id': 'C-001', 'source_id': source_id,
            'task_id': task_id, 'result_id': result['id'], 'confirmation_id': pending['id'],
            'evidence_id': evidence_id}
    (ARTIFACTS / 'demo.json').write_text(json.dumps(demo, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'demo': demo, 'task_status': task['status'], 'calls': task['calls'],
                      'result_revision': result['revision'], 'sources': len(case['data']['sources'])},
                     ensure_ascii=False))


if __name__ == '__main__':
    main()
