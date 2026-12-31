"""SQLite-backed Digital Lab Notebook with search, CSV export, and printable HTML reports."""
from __future__ import annotations

import csv
from contextlib import contextmanager
import html
import json
import sqlite3
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ExperimentRecord:
    record_id: int
    title: str
    category: str
    calculator_id: str
    inputs: dict[str, Any]
    result_text: str
    notes: str
    tags: tuple[str, ...]
    created_at: str


class LabNotebook:
    """Persist chemistry calculations and lab runs in a local SQLite database."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        """Commit or roll back an operation, then release the file handle on Windows."""
        conn = self._connect()
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connection() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS experiments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL,
                    calculator_id TEXT NOT NULL,
                    inputs_json TEXT NOT NULL,
                    result_text TEXT NOT NULL,
                    notes TEXT NOT NULL DEFAULT '',
                    tags_json TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL
                )
                """
            )

    def add_entry(
        self,
        *,
        title: str,
        category: str,
        calculator_id: str,
        inputs: dict[str, Any],
        result_text: str,
        notes: str = "",
        tags: list[str] | tuple[str, ...] = (),
    ) -> ExperimentRecord:
        if not title.strip():
            raise ValueError("Experiment title cannot be empty.")
        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        clean_tags = [t.strip() for t in tags if t.strip()]
        with self._connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO experiments
                    (title, category, calculator_id, inputs_json, result_text, notes, tags_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    title.strip(),
                    category.strip(),
                    calculator_id.strip(),
                    json.dumps(inputs, ensure_ascii=False),
                    result_text,
                    notes,
                    json.dumps(clean_tags, ensure_ascii=False),
                    created_at,
                ),
            )
            record_id = int(cur.lastrowid)
        return ExperimentRecord(
            record_id=record_id,
            title=title.strip(),
            category=category.strip(),
            calculator_id=calculator_id.strip(),
            inputs=dict(inputs),
            result_text=result_text,
            notes=notes,
            tags=tuple(clean_tags),
            created_at=created_at,
        )

    def list_entries(self, *, query: str = "", category: str | None = None) -> list[ExperimentRecord]:
        sql = "SELECT * FROM experiments WHERE 1=1"
        params: list[Any] = []
        if category:
            sql += " AND lower(category) = lower(?)"
            params.append(category.strip())
        if query.strip():
            like = f"%{query.strip()}%"
            sql += " AND (title LIKE ? OR notes LIKE ? OR result_text LIKE ? OR calculator_id LIKE ?)"
            params.extend([like, like, like, like])
        sql += " ORDER BY id DESC"
        with self._connection() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [self._row_to_record(row) for row in rows]

    def delete_entry(self, record_id: int) -> bool:
        with self._connection() as conn:
            cur = conn.execute("DELETE FROM experiments WHERE id = ?", (record_id,))
            return cur.rowcount > 0

    def export_csv(self, output_path: str | Path) -> Path:
        target = Path(output_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        entries = self.list_entries()
        with target.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(
                ["id", "created_at", "title", "category", "calculator_id", "inputs", "result_text", "tags", "notes"]
            )
            for item in entries:
                writer.writerow(
                    [
                        item.record_id,
                        item.created_at,
                        item.title,
                        item.category,
                        item.calculator_id,
                        json.dumps(item.inputs, ensure_ascii=False),
                        item.result_text.replace("\n", " | "),
                        ", ".join(item.tags),
                        item.notes,
                    ]
                )
        return target

    def export_html_report(
        self,
        output_path: str | Path,
        *,
        report_title: str = "Chemistry Lab Notebook Report",
        query: str = "",
        category: str | None = None,
    ) -> Path:
        """Export a print-ready HTML lab report (use browser Print -> Save as PDF)."""
        target = Path(output_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        entries = self.list_entries(query=query, category=category)
        generated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")

        cards_html = []
        for item in entries:
            inputs_rows = "".join(
                f"<tr><th>{html.escape(str(k))}</th><td>{html.escape(str(v))}</td></tr>"
                for k, v in item.inputs.items()
            )
            tags_html = "".join(
                f'<span class="tag">{html.escape(tag)}</span>' for tag in item.tags
            )
            result_escaped = html.escape(item.result_text).replace("\n", "<br>")
            notes_block = (
                f'<p class="notes"><strong>Notes:</strong> {html.escape(item.notes)}</p>'
                if item.notes.strip()
                else ""
            )
            cards_html.append(
                f"""
                <article class="card">
                  <div class="card-head">
                    <h2>#{item.record_id} · {html.escape(item.title)}</h2>
                    <span class="meta">{html.escape(item.category)} · {html.escape(item.calculator_id)} · {html.escape(item.created_at)}</span>
                  </div>
                  <div class="grid">
                    <div>
                      <h3>Inputs</h3>
                      <table class="inputs">{inputs_rows}</table>
                    </div>
                    <div>
                      <h3>Result</h3>
                      <div class="result">{result_escaped}</div>
                    </div>
                  </div>
                  {notes_block}
                  <div class="tags">{tags_html}</div>
                </article>
                """
            )

        body = "\n".join(cards_html) or '<p class="empty">No matching lab notebook entries found.</p>'
        doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>{html.escape(report_title)}</title>
  <style>
    :root {{ color-scheme: light; font-family: "Segoe UI", system-ui, sans-serif; }}
    body {{ max-width: 960px; margin: 24px auto; padding: 0 20px; color: #1a202c; background: #f8fafc; }}
    header {{ display: flex; justify-content: space-between; align-items: baseline; border-bottom: 2px solid #0f766e; padding-bottom: 12px; margin-bottom: 20px; }}
    header h1 {{ margin: 0; font-size: 1.5rem; color: #0f766e; }}
    header span {{ font-size: 0.85rem; color: #475569; }}
    .card {{ background: #ffffff; border: 1px solid #cbd5e1; border-radius: 10px; padding: 16px; margin-bottom: 16px; break-inside: avoid; }}
    .card-head {{ display: flex; flex-wrap: wrap; justify-content: space-between; gap: 6px; margin-bottom: 12px; }}
    .card-head h2 {{ margin: 0; font-size: 1.05rem; color: #0f172a; }}
    .meta {{ font-size: 0.8rem; color: #64748b; }}
    .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
    h3 {{ margin: 0 0 6px; font-size: 0.85rem; text-transform: uppercase; letter-spacing: 0.04em; color: #475569; }}
    table.inputs {{ width: 100%; border-collapse: collapse; font-size: 0.9rem; }}
    table.inputs th, table.inputs td {{ border-bottom: 1px solid #e2e8f0; padding: 4px 6px; text-align: left; }}
    table.inputs th {{ color: #334155; font-weight: 600; width: 45%; }}
    .result {{ background: #f0fdfa; border-left: 3px solid #0f766e; padding: 10px; border-radius: 6px; font-size: 0.92rem; line-height: 1.45; }}
    .notes {{ margin: 10px 0 6px; font-size: 0.88rem; color: #334155; }}
    .tags {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }}
    .tag {{ background: #e2e8f0; color: #334155; font-size: 0.75rem; padding: 2px 8px; border-radius: 999px; }}
    .print-btn {{ background: #0f766e; color: #fff; border: 0; padding: 8px 14px; border-radius: 6px; cursor: pointer; font-size: 0.85rem; }}
    @media print {{
      body {{ background: #fff; margin: 0; }}
      .print-btn {{ display: none; }}
    }}
  </style>
</head>
<body>
  <header>
    <div>
      <h1>{html.escape(report_title)}</h1>
      <span>Generated {html.escape(generated_at)} · {len(entries)} entries</span>
    </div>
    <button class="print-btn" onclick="window.print()">Print / Save as PDF</button>
  </header>
  {body}
</body>
</html>
"""
        target.write_text(doc, encoding="utf-8")
        return target

    @staticmethod
    def _row_to_record(row: sqlite3.Row) -> ExperimentRecord:
        return ExperimentRecord(
            record_id=int(row["id"]),
            title=str(row["title"]),
            category=str(row["category"]),
            calculator_id=str(row["calculator_id"]),
            inputs=json.loads(row["inputs_json"]),
            result_text=str(row["result_text"]),
            notes=str(row["notes"]),
            tags=tuple(json.loads(row["tags_json"])),
            created_at=str(row["created_at"]),
        )
