"""CLI for ingesting question bank files into the database.

Usage:
    python -m src.ingestion.cli parse --input ./data/
    python -m src.ingestion.cli parse --input ./data/ --category 2
"""
import argparse
import json
import logging
import sys
from pathlib import Path

from src.ingestion.base import QuestionRecord, merge_questions, upsert_questions
from src.ingestion.doc_parser import parse_docx
from src.ingestion.pdf_parser import parse_pdf
from src.models.database import CATEGORY_SEED, SessionLocal, seed_categories

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def detect_category_id(filepath: Path) -> int | None:
    """Try to detect category ID from filename.

    Expected patterns: '01_xxx.pdf', 'category_01.pdf', etc.
    Falls back to None if not detectable.
    """
    import re

    name = filepath.stem
    # Try to find a leading 2-digit number
    match = re.match(r"(\d{1,2})", name)
    if match:
        num = int(match.group(1))
        if num in {c["id"] for c in CATEGORY_SEED}:
            return num
    return None


def collect_records(args: argparse.Namespace) -> list[QuestionRecord]:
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

    return all_records


def parse_command(args: argparse.Namespace) -> None:
    all_records = collect_records(args)
    db = SessionLocal()
    try:
        seed_categories(db)
        if all_records:
            stats = upsert_questions(db, all_records)
            logger.info("Summary: %s", stats)
        else:
            logger.warning("No questions parsed from any file.")
    finally:
        db.close()


def export_command(args: argparse.Namespace) -> None:
    all_records = collect_records(args)
    if not all_records:
        logger.warning("No questions parsed from any file.")
        return

    output = Path(args.output)
    existing = json.loads(output.read_text("utf-8"))["questions"] if output.exists() else []
    data = {
        "categories": [{"id": c["id"], "name": c["name"]} for c in CATEGORY_SEED],
        "questions": merge_questions(existing, all_records),
    }
    output.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), "utf-8")
    logger.info("Wrote %d questions to %s", len(data["questions"]), output)


def main():
    parser = argparse.ArgumentParser(
        description="GPA Question Bank Ingestion CLI"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    parse_parser = subparsers.add_parser("parse", help="Parse local PDF/DOCX files")
    parse_parser.add_argument(
        "--input", "-i", required=True, help="Directory containing PDF/DOCX files"
    )
    parse_parser.add_argument(
        "--category", "-c", type=int, help="Force category ID for all files"
    )

    export_parser = subparsers.add_parser(
        "export", help="Parse local PDF/DOCX files into the static site's questions.json"
    )
    export_parser.add_argument(
        "--input", "-i", required=True, help="Directory containing PDF/DOCX files"
    )
    export_parser.add_argument(
        "--category", "-c", type=int, help="Force category ID for all files"
    )
    export_parser.add_argument(
        "--output", "-o", default="docs/questions.json", help="Output JSON path"
    )

    args = parser.parse_args()

    if args.command == "parse":
        parse_command(args)
    elif args.command == "export":
        export_command(args)


if __name__ == "__main__":
    main()
