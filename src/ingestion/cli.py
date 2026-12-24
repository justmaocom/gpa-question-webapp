"""CLI for parsing question bank files into the static site's questions.json and home page.

Usage:
    python -m src.ingestion.cli export --input ./data/
    python -m src.ingestion.cli export --input ./data/ --category 2
"""
import argparse
import json
import logging
import sys
from datetime import date
from pathlib import Path

from src.ingestion.base import CATEGORIES, QuestionRecord, merge_questions
from src.ingestion.doc_parser import parse_docx
from src.ingestion.home_page import fill_home_page
from src.ingestion.pdf_parser import parse_pdf

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def detect_category_id(filepath: Path) -> int | None:
    """Return the ID of the category whose name appears in the filename, else None."""
    return next((c["id"] for c in CATEGORIES if c["name"] in filepath.stem), None)


def export_command(args: argparse.Namespace) -> None:
    input_dir = Path(args.input)
    if not input_dir.is_dir():
        logger.error("Input directory does not exist: %s", input_dir)
        sys.exit(1)

    files = list(input_dir.glob("*.pdf")) + list(input_dir.glob("*.docx"))
    if not files:
        logger.error("No PDF or DOCX files found in %s", input_dir)
        sys.exit(1)

    logger.info("Found %d files to parse", len(files))

    all_records: list[QuestionRecord] = []
    downloaded: dict[int, str] = {}  # category id -> download date of its oldest file in this run
    for filepath in sorted(files):
        if args.category:
            category_id = args.category
        else:
            category_id = detect_category_id(filepath)
            if category_id is None:
                logger.warning(
                    "Cannot detect category for %s. Use --category flag. Skipping.",
                    filepath.name,
                )
                continue

        logger.info("Parsing %s (category %d)...", filepath.name, category_id)

        if filepath.suffix.lower() == ".pdf":
            records = parse_pdf(filepath, category_id)
        elif filepath.suffix.lower() == ".docx":
            records = parse_docx(filepath, category_id)
        else:
            continue

        all_records.extend(records)
        if records:
            # shortcut: mtime stands in for the download date, read the PDF's 資料產生日期 line if files get copied without their timestamps
            day = date.fromtimestamp(filepath.stat().st_mtime).isoformat()
            downloaded[category_id] = min(day, downloaded.get(category_id, day))

    if not all_records:
        logger.warning("No questions parsed from any file.")
        return

    output = Path(args.output)
    old = json.loads(output.read_text("utf-8")) if output.exists() else {}
    # Categories kept from the last export keep their own date. A file written before
    # per-category dates existed has only the top-level one, so they fall back to it.
    # Only categories that have questions get a date.
    imported = {q["category_id"] for q in old.get("questions", [])}
    dates = {
        c["id"]: c.get("downloaded_on", old.get("downloaded_on"))
        for c in old.get("categories", [])
        if c["id"] in imported
    } | downloaded
    data = {
        "categories": [
            {**c, "downloaded_on": dates[c["id"]]} if dates.get(c["id"]) else c for c in CATEGORIES
        ],
        "questions": merge_questions(old.get("questions", []), all_records),
        # The oldest category, so checking for updates since this date covers every category.
        "downloaded_on": min(d for d in dates.values() if d),
    }
    # Filled in before anything is written, so a home page without the markers leaves both files alone.
    home = output.with_name("index.html")
    page = fill_home_page(home.read_text("utf-8"), data) if home.exists() else None
    output.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), "utf-8")
    logger.info("Wrote %d questions to %s", len(data["questions"]), output)
    if page is None:
        logger.warning("No index.html next to %s, so no home page was updated", output)
    else:
        home.write_text(page, "utf-8")
        logger.info("Updated the categories and counts in %s", home)


def main():
    parser = argparse.ArgumentParser(
        description="GPA Question Bank Ingestion CLI"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    export_parser = subparsers.add_parser(
        "export", help="Parse local PDF/DOCX files into the static site's questions.json and index.html"
    )
    export_parser.add_argument(
        "--input", "-i", required=True, help="Directory containing PDF/DOCX files"
    )
    export_parser.add_argument(
        "--category", "-c", type=int, help="Force category ID for all files"
    )
    export_parser.add_argument(
        "--output", "-o", default="docs/questions.json", help="Output JSON path; the index.html next to it is updated too"
    )

    args = parser.parse_args()

    if args.command == "export":
        export_command(args)


if __name__ == "__main__":
    main()
