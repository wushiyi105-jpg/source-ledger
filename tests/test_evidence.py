import hashlib

import pytest

from source_ledger.domain.errors import DomainError
from source_ledger.domain.evidence import candidates, claims_from_text, make_source, parse_references, save_verdict


def test_claims_from_text_limits_and_ids():
    rows = claims_from_text('- one\n- two')
    assert [r['id'] for r in rows] == ['C-001', 'C-002']
    assert rows[0]['text'] == 'one'
    with pytest.raises(DomainError, match='1—30'):
        claims_from_text('')


def test_make_source_hashes_normalizes_and_validates():
    source = make_source('S-1', 'Policy', 'a\r\nb', 'https://example.com/x', '2026-01-01')
    assert source['text'] == 'a\nb'
    assert source['sha256'] == hashlib.sha256('a\nb'.encode()).hexdigest()
    assert source['line_count'] == 2
    with pytest.raises(DomainError, match='URL'):
        make_source('S-2', 'x', 'body', 'ftp://example.com')
    with pytest.raises(DomainError, match='日期'):
        make_source('S-3', 'x', 'body', published='01/02/2026')


def test_candidates_rank_only_lexical_overlap():
    sources = [
        {'id': 'S-a', 'title': 'A', 'text': 'refund policy 30 days', 'published': '', 'sha256': 'a'},
        {'id': 'S-b', 'title': 'B', 'text': 'delivery timetable', 'published': '', 'sha256': 'b'},
    ]
    rows = candidates('refund policy', sources)
    assert rows[0]['source_id'] == 'S-a'
    assert 'refund' in rows[0]['matches']
    assert all(r['source_id'] != 'S-b' for r in rows)


def test_parse_references_checks_ids_lines_and_quote():
    sources = [make_source('S-a', 'A', 'one\ntwo\nthree')]
    refs = parse_references('S-a:1-2', sources)
    assert refs[0]['quote'] == 'one\ntwo'
    assert refs[0]['sha256'] == sources[0]['sha256']
    with pytest.raises(DomainError, match='引用格式'):
        parse_references('S-x:1-2', sources)
    with pytest.raises(DomainError, match='行号无效'):
        parse_references('S-a:1-9', sources)


def test_save_verdict_requires_real_source_for_non_unknown():
    data = {'claims': [{'id': 'C-001', 'text': 'claim'}],
            'sources': [make_source('S-a', 'A', 'one\ntwo')], 'verdicts': {}}
    with pytest.raises(DomainError, match='至少一段'):
        save_verdict(data, 'C-001', 'supported', 'ok', '')
    result = save_verdict(data, 'C-001', 'supported', 'ok', 'S-a:1-2')
    assert result['verdicts']['C-001']['status'] == 'supported'
    assert result['verdicts']['C-001']['references'][0]['quote'] == 'one\ntwo'
    unknown = save_verdict(data, 'C-001', 'unknown', 'not checked', '')
    assert unknown['verdicts']['C-001']['references'] == []
