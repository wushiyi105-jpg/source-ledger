from fastapi import Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from source_ledger.app.service import Service
from source_ledger.domain.errors import DomainError
from source_ledger.iface.shared import build_workspace


def create_app(settings=None, model=None):
    app, ctx = build_workspace(Service, settings, model)

    @app.get('/', response_class=HTMLResponse)
    def landing(request: Request):
        return ctx.render(request, 'landing.html')

    @app.get('/app', response_class=HTMLResponse)
    def dashboard(request: Request):
        cases = ctx.service.subjects()
        claims = [c for case in cases for c in ctx.service.claim_rows(case)]
        return ctx.render(request, 'dashboard.html', cases=cases, claims=claims,
                          sources=sum(len(c['data']['sources']) for c in cases),
                          reviewed=sum(c['verdict']['status']!='unknown' for c in claims))

    @app.get('/app/cases', response_class=HTMLResponse)
    def cases(request: Request, q: str = ''):
        return ctx.render(request, 'cases.html', cases=[c for c in ctx.service.subjects() if q.casefold() in c['title'].casefold()], q=q)

    @app.get('/app/cases/new', response_class=HTMLResponse)
    def new_case(request: Request):
        return ctx.render(request, 'new_case.html')

    @app.post('/app/cases/new')
    async def create_case(request: Request):
        form = await request.form()
        case = ctx.service.create(str(form.get('title','')), str(form.get('claims','')), str(form.get('question','')))
        return RedirectResponse('/app/cases/' + case['id'], 303)

    @app.post('/app/seed')
    def seed():
        case = ctx.service.seed()
        return RedirectResponse('/app/cases/' + case['id'], 303)

    @app.get('/app/cases/{key}', response_class=HTMLResponse)
    def case_detail(request: Request, key: str, claim: str = '', source: str = ''):
        case = ctx.service.get_case(key)
        claims = ctx.service.claim_rows(case)
        selected = next((c for c in claims if c['id']==claim), claims[0])
        sources = case['data']['sources']
        selected_source = next((s for s in sources if s['id']==source), sources[0] if sources else None)
        references = '\n'.join(f"{r['source_id']}:{r['start_line']}-{r['end_line']}" for r in selected['verdict']['references'])
        return ctx.render(request, 'case.html', case=case, claims=claims, selected=selected,
                          source=selected_source, references=references,
                          source_lines=list(enumerate(selected_source['text'].splitlines(), 1)) if selected_source else [])

    @app.get('/app/cases/{key}/sources/new', response_class=HTMLResponse)
    def add_source_page(request: Request, key: str):
        return ctx.render(request, 'new_source.html', case=ctx.service.get_case(key))

    @app.post('/app/cases/{key}/sources/new')
    async def add_source(request: Request, key: str):
        form = await request.form()
        text = str(form.get('text', ''))
        file = form.get('file')
        if file and getattr(file,'filename',''):
            try:
                text = (await file.read(320001)).decode('utf-8-sig')
            except UnicodeError as exc:
                raise DomainError('当前文件导入仅支持UTF-8文本/Markdown') from exc
        case = ctx.service.add_source(key, int(form.get('revision',0)), str(form.get('title','')), text,
                                      str(form.get('url','')), str(form.get('published','')))
        return RedirectResponse('/app/cases/' + case['id'], 303)

    @app.post('/app/cases/{key}/claims/{claim_id}')
    async def save_claim(request: Request, key: str, claim_id: str):
        form = await request.form()
        ctx.service.record_verdict(key, int(form.get('revision',0)), claim_id, str(form.get('status','unknown')),
                                   str(form.get('note','')), str(form.get('references','')))
        return RedirectResponse('/app/cases/' + key + '?claim=' + claim_id, 303)

    @app.get('/app/cases/{key}/export')
    def export_case(key: str, format: str = 'markdown'):
        case = ctx.service.get_case(key)
        text, media, ext = ctx.service.export(case, format)
        return Response(text, media_type=media, headers={'Content-Disposition': f'attachment; filename="{key}{ext}"'})

    @app.get('/app/cases/{key}/matrix', response_class=HTMLResponse)
    def matrix(request: Request, key: str):
        case = ctx.service.get_case(key)
        return ctx.render(request, 'matrix.html', case=case, claims=ctx.service.claim_rows(case))

    return app
