import json
from pathlib import Path
import typer
from pydantic import ValidationError
from profile.yaml_provider import YamlProvider
from profile.provider_base import ProfileProvider
from ingest.jd_loader import read_text_from_file, read_text_from_url
from ingest.jd_normalize import parse_job_text
from match.select import select_evidence
from assemble.jsonresume import assemble_json_resume, build_coverage_report
from export.resume_cli import export_pdf as export_pdf_via_resume_cli

app = typer.Typer(help="Tailor a resume to a job description (Step 2)")

def _load_job_text(jd_url: str | None, jd_file: str | None) -> str:
    if jd_url and jd_file:
        raise typer.BadParameter("use either --jd-url or --jd-file")
    if not jd_url and not jd_file:
        raise typer.BadParameter("provide --jd-url or --jd-file")
    return read_text_from_url(jd_url) if jd_url else read_text_from_file(jd_file)  # type: ignore

def _choose_provider(profile_path: str) -> ProfileProvider:
    return YamlProvider()

@app.command()
def tailor(
    profile: str = typer.Option(..., help="YAML profile path"),
    jd_file: str | None = typer.Option(None, help="JD file (txt/pdf/md)"),
    jd_url: str | None = typer.Option(None, help="JD URL"),
    out: str = typer.Option("tailored.json", help="Output JSON Resume file"),
    max_bullets: int = typer.Option(8, help="Max highlights"),
    report: bool = typer.Option(False, help="Print coverage report"),
    pdf: str | None = typer.Option(None, help="Optional PDF path via resume-cli"),
    theme: str = typer.Option("flat", help="resume-cli theme"),
):
    raw_jd = _load_job_text(jd_url, jd_file)
    provider = _choose_provider(profile)
    try:
        prof = provider.load(profile)
    except ValidationError as ve:
        typer.secho(f"Profile validation error: {ve}", fg=typer.colors.RED)
        raise typer.Exit(code=1)
    job = parse_job_text(raw_jd)
    selected, _ = select_evidence(job, prof, max_bullets=max_bullets)
    resume = assemble_json_resume(job, prof, selected)
    Path(out).write_text(json.dumps(resume, indent=2), encoding="utf-8")
    typer.secho(f"Written: {out}", fg=typer.colors.GREEN)
    if report:
        typer.echo(build_coverage_report(job, selected, prof))
        typer.echo("\n== Selected Bullets ==")
        for i, ref in enumerate(selected, 1):
            tags = ", ".join(ref.tags) if ref.tags else "-"
            typer.echo(f"{i:>2}. {ref.text}    [tags: {tags}]")
    if pdf:
        ok = export_pdf_via_resume_cli(out, pdf, theme)
        if ok:
            typer.secho(f"PDF exported: {pdf}", fg=typer.colors.GREEN)
        else:
            typer.secho("resume-cli not found or failed; JSON only.", fg=typer.colors.YELLOW)

if __name__ == "__main__":
    app()
