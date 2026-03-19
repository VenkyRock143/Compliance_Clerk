import click
from pathlib import Path
from src.pdf_parser import extract_text_from_pdf
from src.llm_extractor import extract_data
from src.audit_logger import init_db
from src.excel_reporter import init_report, append_record


@click.group()
def cli():
    """The Compliance Clerk — automated document extraction tool."""
    pass


@cli.command()
@click.argument("pdf_path", type=click.Path(exists=True))
@click.option("--type", "doc_type", required=True,
              type=click.Choice(["echallan", "na_permission"]),
              help="Document type to extract")
def process(pdf_path: str, doc_type: str):
    """Process a single PDF and append results to the Excel report."""
    init_db()
    init_report()

    file_name = Path(pdf_path).name
    click.echo(f"[1/3] Extracting text from: {file_name}")
    text = extract_text_from_pdf(pdf_path)
    click.echo(f"      Got {len(text)} characters")

    click.echo(f"[2/3] Sending to Claude for extraction...")
    data = extract_data(text, doc_type, file_name)
    click.echo(f"      Extracted: {data}")

    click.echo(f"[3/3] Writing to Excel report...")
    append_record(file_name, doc_type, data)
    click.echo(f"      Done! Report saved to data/output/compliance_report.xlsx")


@cli.command()
@click.argument("folder", type=click.Path(exists=True))
@click.option("--type", "doc_type", required=True,
              type=click.Choice(["echallan", "na_permission"]))
def batch(folder: str, doc_type: str):
    """Process all PDFs in a folder."""
    init_db()
    init_report()

    pdfs = list(Path(folder).glob("*.pdf"))
    click.echo(f"Found {len(pdfs)} PDF(s) in {folder}")

    for pdf_path in pdfs:
        click.echo(f"\nProcessing: {pdf_path.name}")
        try:
            text = extract_text_from_pdf(str(pdf_path))
            data = extract_data(text, doc_type, pdf_path.name)
            append_record(pdf_path.name, doc_type, data)
            click.echo(f"  ✓ Success")
        except Exception as e:
            click.echo(f"  ✗ Failed: {e}", err=True)

    click.echo(f"\nBatch complete. Report: data/output/compliance_report.xlsx")


if __name__ == "__main__":
    cli()