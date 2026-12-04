import hashlib
import re
from datetime import date
from urllib.parse import urlparse

from source_ledger.domain.errors import DomainError

STATUSES = ('unknown', 'supported', 'contradicted', 'mixed')


def claims_from_text(text):
    rows = [line.strip().lstrip('- ').strip() for line in text.splitlines() if line.strip()]
    if not 1 <= len(rows) <= 30 or any(len(x) > 1000 for x in rows):
        raise DomainError('填写1—30条主张，每条不超过1000字符')
    return [{'id': f'C-{i+1:03d}', 'text': text} for i, text in enumerate(rows)]


def make_source(key, title, text, url='', published=''):
    text = text.replace('\r\n', '\n').strip()
    if not title.strip() or not text or len(text) > 80000 or len(text.splitlines()) > 2000:
        raise DomainError('来源需标题和非空正文，最多80000字符/2000行')
    if url:
        p = urlparse(url)
        if p.scheme not in ('http', 'https') or not p.hostname or p.username:
            raise DomainError('来源URL需为无凭据的HTTP(S)地址；本应用不会自动抓取')
    if published:
        try:
            date.fromisoformat(published)
        except ValueError as exc:
            raise DomainError('日期格式需为YYYY-MM-DD') from exc
    return {'id':key, 'title':title.strip()[:240], 'text':text, 'url':url[:2000],
            'published':published, 'sha256':hashlib.sha256(text.encode()).hexdigest(),
            'line_count':len(text.splitlines())}


def terms(text):
    result = set(re.findall(r'[a-z0-9]{3,}', text.casefold()))
    for sequence in re.findall(r'[\u4e00-\u9fff]+', text):
        result.update(sequence[i:i+2] for i in range(len(sequence)-1))
    return result - {'the','are','and','with','that','from','this','for'}


def candidates(claim, sources):
    words = terms(claim)
    rows = []
    for source in sources:
        overlap = sorted(words & terms(source['text']))
        if overlap:
            rows.append({'source_id':source['id'], 'title':source['title'], 'matches':overlap,
                         'score':len(overlap), 'published':source['published']})
    return sorted(rows, key=lambda x: (-x['score'], x['source_id']))


def parse_references(text, sources):
    lookup = {s['id']:s for s in sources}
    refs = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        m = re.fullmatch(r'(S-[A-Za-z0-9]+):(\d+)-(\d+)', line)
        if not m or m.group(1) not in lookup:
            raise DomainError('引用格式需为来源ID:开始行-结束行，且来源存在')
        source = lookup[m.group(1)]
        start, end = int(m.group(2)), int(m.group(3))
        if not 1 <= start <= end <= source['line_count'] or end-start >= 100:
            raise DomainError('引用行号无效或超过100行')
        refs.append({'source_id':source['id'],'start_line':start,'end_line':end,'sha256':source['sha256'],
                     'quote':'\n'.join(source['text'].splitlines()[start-1:end])})
    return refs


def save_verdict(case_data, claim_id, status, note, reference_text):
    if claim_id not in {c['id'] for c in case_data['claims']} or status not in STATUSES:
        raise DomainError('主张或结论状态无效')
    refs = parse_references(reference_text, case_data['sources'])
    if status != 'unknown' and not refs:
        raise DomainError('支持/反驳/混合结论需要至少一段真实来源引用')
    notes = {**case_data.get('verdicts', {}), claim_id:{'status':status,'note':note[:12000],
                                                      'references':refs,'origin':'human review'}}
    return {**case_data,'verdicts':notes}
