"""Deterministic OpenAI-compatible endpoint for Source Ledger CI evidence."""
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCK = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/health':
            body = json.dumps({'status': 'ok', 'calls': self.server.calls}).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_error(404)

    def do_POST(self):
        if self.path != '/v1/chat/completions':
            self.send_error(404)
            return
        length = int(self.headers.get('Content-Length', '0'))
        payload = json.loads(self.rfile.read(length) or b'{}')
        with LOCK:
            self.server.calls += 1
            entry = {
                'seq': self.server.calls,
                'headers': {k.lower(): v for k, v in self.headers.items()},
                'body': payload,
            }
            with self.server.requests_path.open('a', encoding='utf-8') as handle:
                handle.write(json.dumps(entry, ensure_ascii=False) + '\n')
        messages = payload.get('messages', [])
        system = messages[0].get('content', '') if messages else ''
        user = messages[-1].get('content', '{}') if messages else '{}'
        try:
            context = json.loads(user)
        except ValueError:
            context = {}
        if 'Capability: plan.' in system:
            if context.get('observations'):
                content = json.dumps({'action': 'finish', 'args': {}, 'reason': '已读取来源块'})
            else:
                content = json.dumps({'action': 'read_sources', 'args': {}, 'reason': '先读取确认范围内的来源正文'})
        elif 'Capability: judge.' in system or 'Capability: explain.' in system or 'Capability: generate.' in system:
            refs = [x['id'] for x in context.get('evidence', []) if x.get('id', '').startswith('S-')][:2]
            content = json.dumps({
                'summary': '来源存在日期与范围差异，不能把候选匹配当作事实认证。',
                'items': [{'title': 'C-001 · 需要按日期和适用范围复核', 'body': '档案与更新版本的退货窗口不同；先确认主张适用的时间与商品范围，再决定支持、反驳或混合。',
                           'refs': refs, 'status': 'mixed' if refs else 'unknown'}],
                'unknowns': ['未验证来源在具体地区的适用性', '未连接真实网页抓取'],
            }, ensure_ascii=False)
        else:
            content = 'raw evaluation'
        body = json.dumps({'choices': [{'message': {'content': content}}]}).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args):
        return


def main():
    port = int(os.environ.get('MOCK_MODEL_PORT', '8766'))
    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    server.calls = 0
    server.requests_path = Path(os.environ.get('MOCK_REQUESTS', ROOT / 'artifacts' / 'mock-requests.jsonl'))
    server.requests_path.parent.mkdir(parents=True, exist_ok=True)
    server.requests_path.write_text('', encoding='utf-8')
    print(f'mock model listening on http://127.0.0.1:{port}/v1', flush=True)
    server.serve_forever()


if __name__ == '__main__':
    main()
