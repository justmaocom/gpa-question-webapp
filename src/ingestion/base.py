import hashlib
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)

CATEGORIES = [
    {"id": 1, "name": "政府採購全生命週期概論"},
    {"id": 2, "name": "政府採購法之總則、招標及決標"},
    {"id": 3, "name": "政府採購法之履約管理及驗收"},
    {"id": 4, "name": "政府採購法之罰則及附則"},
    {"id": 5, "name": "政府採購法之爭議處理"},
    {"id": 6, "name": "底價及價格分析"},
    {"id": 7, "name": "投標須知及招標文件製作"},
    {"id": 8, "name": "採購契約"},
    {"id": 9, "name": "最有利標及評選優勝廠商"},
    {"id": 10, "name": "電子採購實務"},
    {"id": 11, "name": "工程及技術服務採購作業"},
    {"id": 12, "name": "財物及勞務採購作業"},
    {"id": 13, "name": "道德規範及違法處置"},
    {"id": 14, "name": "錯誤採購態樣"},
]


@dataclass
class QuestionRecord:
    category_id: int
    question_type: str  # 'tf' or 'mc'
    question_text: str
    correct_answer: str  # 'O'/'X' for tf, '1'/'2'/'3'/'4' for mc
    options: list[str] | None = None
    regulation_ref: str | None = None

    @property
    def source_hash(self) -> str:
        return compute_source_hash(
            self.category_id, self.question_type, self.question_text, self.options
        )


def compute_source_hash(
    category_id: int,
    question_type: str,
    question_text: str,
    options: list[str] | None = None,
) -> str:
    # MC stems are often generic ("下列敘述何者正確？"), so options must be part
    # of the identity; otherwise distinct questions collapse into one row.
    raw = f"{category_id}|{question_type}|{question_text}"
    if options:
        raw += "|" + "|".join(options)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def merge_questions(existing: list[dict], records: list[QuestionRecord]) -> list[dict]:
    """Replace the questions of every category in `records`; keep other categories as-is."""
    unique: dict[str, QuestionRecord] = {}
    for r in records:
        if r.source_hash in unique:
            logger.warning(
                "Duplicate question in source (category %d, %s): %s",
                r.category_id,
                r.question_type,
                r.question_text[:50],
            )
        unique[r.source_hash] = r

    affected = {r.category_id for r in records}
    kept = [q for q in existing if q["category_id"] not in affected]
    new = [
        {
            "category_id": r.category_id,
            "question_type": r.question_type,
            "question_text": r.question_text,
            "options": r.options,
            "correct_answer": r.correct_answer,
        }
        for r in unique.values()
    ]
    # Stable sort keeps the source order within each category
    return sorted(kept + new, key=lambda q: q["category_id"])
