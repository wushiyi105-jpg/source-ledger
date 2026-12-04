"""Real browser E2E for Source Ledger against the production HttpModel path."""
import json
import os
import sqlite3
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BASE = os.environ.get('SOURCE_LEDGER_BASE', 'http://127.0.0.1:8045').rstrip('/')
DB = Path(os.environ.get('SOURCE_LEDGER_DB', ROOT / 'artifacts' / 'source-ledger.db'))
REQUESTS = Path(os.environ.get('MOCK_REQUESTS', ROOT / 'artifacts' / 'mock-requests.jsonl'))
ARTIFACTS = ROOT / 'artifacts'


def calls():
    import urllib.request
    with urllib.request.urlopen(BASE.replace(':8045', ':8766') + '/health', timeout=10) as response:
        return json.load(response)['calls']


def record(key):
    with sqlite3.connect(DB) as conn:
        row = conn.execute('select data from records where id=?', (key,)).fetchone()
    return json.loads(row[0]) if row else None


def task_row(key):
    with sqlite3.connect(DB) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute('select * from tasks where id=?', (key,)).fetchone()
    return dict(row) if row else None


def request_log():
    return [json.loads(line) for line in REQUESTS.read_text(encoding='utf-8').splitlines() if line.strip()]


def main():
    ARTIFACTS.mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={'width': 1280, 'height': 900}, accept_downloads=True)
        page = context.new_page()
        baseline = calls()
        page.goto(BASE + '/app/settings/ai', wait_until='networkidle')
        page.fill('input[name=base_url]', 'http://127.0.0.1:8766/v1')
        page.fill('input[name=model]', 'mock-model')
        page.fill('input[name=api_key]', 'sk-e2e-source')
        page.click('button:has-text("加密保存")')
        page.wait_for_load_state('networkidle')
        assert calls() == baseline, 'saving model settings must not call the model'

        page.goto(BASE + '/app/cases/new', wait_until='networkidle')
        page.fill('input[name=title]', 'E2E 退货窗口核对')
        page.fill('textarea[name=question]', '2026 年公告中的退货窗口是否仍然适用？')
        page.fill('textarea[name=claims]', 'The return window is 30 days.\nCustom-made goods can always be refunded.')
        page.click('button:has-text("创建项目")')
        page.wait_for_load_state('networkidle')
        case_id = page.url.rstrip('/').split('/')[-1]
        assert case_id.startswith('case_')

        page.goto(BASE + f'/app/cases/{case_id}/sources/new', wait_until='networkidle')
        page.fill('input[name=title]', 'E2E 退货公告')
        page.fill('input[name=url]', 'https://example.invalid/e2e-policy')
        page.fill('input[name=published]', '2026-01-01')
        page.fill('textarea[name=text]', 'Archive policy: returns accepted within 30 days.\nUpdate: from 2026-01-01 the window is 14 days.')
        page.click('button:has-text("保存来源版本")')
        page.wait_for_load_state('networkidle')
        case = record(case_id)
        source_id = case['sources'][0]['id']

        page.goto(BASE + f'/app/cases/{case_id}?claim=C-001&source={source_id}', wait_until='networkidle')
        page.select_option('select[name=status]', 'supported')
        page.fill('textarea[name=note]', 'E2E 人工核验：档案写 30 天，更新写 14 天。')
        page.fill('textarea[name=references]', source_id + ':1-2')
        page.click('button:has-text("保存人工结论")')
        page.wait_for_load_state('networkidle')
        assert 'supported' in page.content()

        page.goto(BASE + f'/app/assistant?subject_id={case_id}', wait_until='networkidle')
        page.fill('textarea[name=goal]', '逐项核对退货窗口与更新日期')
        checked = page.locator('input[name=scope]:checked')
        assert checked.count() > 0
        page.click('button:has-text("预览将发送的内容")')
        page.wait_for_load_state('networkidle')
        confirmation_id = page.get_attribute('form[action^="/app/assistant/confirm/"]', 'action').rstrip('/').split('/')[-1]
        assert confirmation_id.startswith('confirmation_')
        page.check('input[name=confirm_send]')
        page.click('button:has-text("确认并创建/恢复任务")')
        page.wait_for_load_state('networkidle')
        task_id = page.url.rstrip('/').split('/')[-1]
        assert task_id.startswith('task_')

        page.wait_for_selector('a[href^="/app/results/"]', timeout=90000)
        result_href = page.get_attribute('a[href^="/app/results/"]', 'href')
        result_id = result_href.rstrip('/').split('/')[-1]
        page.goto(BASE + result_href, wait_until='networkidle')
        assert 'mixed' in page.content()

        page.fill('textarea[name=summary]', 'E2E 编辑后的摘要')
        page.fill('textarea[name=item_body]', 'E2E 编辑后的正文：先确认适用日期，再判断支持、反驳或混合。')
        page.click('button:has-text("保存新修订")')
        page.wait_for_load_state('networkidle')
        page.reload(wait_until='networkidle')
        assert 'E2E 编辑后的正文' in page.content()

        with page.expect_download() as download_info:
            page.click(f'a[href="/app/results/{result_id}/export"]')
        download = download_info.value
        markdown = Path(download.path()).read_text(encoding='utf-8')
        assert '- 状态：mixed' in markdown
        assert 'E2E 编辑后的正文' in markdown
        assert source_id + ' L1–2' in markdown
        assert '待核实引用：' in markdown or '未知项：' in markdown

        response = page.request.get(BASE + f'/app/results/{result_id}/export?format=json')
        assert response.ok
        exported = response.json()
        assert exported['data']['reports']['generate']['items'][0]['status'] == 'mixed'
        assert exported['data']['reports']['generate']['items'][0]['body'].startswith('E2E 编辑后的正文')

        task = task_row(task_id)
        confirmation = record(confirmation_id)
        assert task['status'] == 'done'
        assert task['scope'] and confirmation['used'] is True
        assert confirmation['subject_id'] == case_id
        scope = task['scope'] if isinstance(task['scope'], list) else json.loads(task['scope'])
        entries = [item for item in request_log() if item['headers'].get('x-source-ledger-task') == task_id]
        assert entries, 'no model request bound to the confirmed task'
        assert all(item['headers'].get('x-source-ledger-subject') == case_id for item in entries)
        assert all(item['headers'].get('x-source-ledger-scope') == ','.join(scope) for item in entries)
        if os.environ.get('GITHUB_SHA'):
            assert all(item['headers'].get('x-github-sha') == os.environ['GITHUB_SHA'] for item in entries)

        summary = {'case_id': case_id, 'source_id': source_id, 'confirmation_id': confirmation_id,
                   'task_id': task_id, 'result_id': result_id, 'task_status': task['status'],
                   'model_calls': len(entries), 'scope': scope,
                   'github_sha': os.environ.get('GITHUB_SHA', ''),
                   'download': {'status': 'mixed', 'edited': True, 'lines': len(markdown.splitlines())}}
        (ARTIFACTS / 'e2e-flow.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2),
                                                 encoding='utf-8')
        print(json.dumps(summary, ensure_ascii=False))
        context.close()
        browser.close()


if __name__ == '__main__':
    main()
