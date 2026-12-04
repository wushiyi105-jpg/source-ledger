import typer
import uvicorn

app = typer.Typer(no_args_is_help=True)


@app.command()
def serve(port: int = 8045, host: str = '127.0.0.1'):
    """Start the local Source Ledger workbench."""
    uvicorn.run('source_ledger.iface.web:create_app', factory=True, host=host, port=port)


@app.command()
def doctor():
    """Show the local startup contract; does not call a model."""
    typer.echo('Source Ledger · localhost port 8045 · configure BYOK in /app/settings/ai')
