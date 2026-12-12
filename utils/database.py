
import sqlite3
import json
from pathlib import Path
from datetime import datetime


# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Database location
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DATA_DIR / "research_papers.db"


def get_connection():
    """Create a SQLite database connection."""

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    return connection


def init_db():
    """Create the research papers table if it doesn't exist."""

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS papers (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                title TEXT NOT NULL,

                authors TEXT,

                abstract TEXT,

                full_text TEXT,

                page_count INTEGER DEFAULT 0,

                word_count INTEGER DEFAULT 0,

                analysis TEXT,

                uploaded_at TEXT NOT NULL

            )
        """)

        connection.commit()


def save_paper(paper_data, analysis_data):
    """
    Save research paper information and AI analysis.
    Returns the newly created paper ID.
    """

    if not paper_data:
        raise ValueError("Paper information is missing.")

    if not analysis_data:
        raise ValueError("AI analysis is missing.")

    uploaded_at = datetime.now().isoformat(
        timespec="seconds"
    )

    analysis_json = json.dumps(
        analysis_data,
        ensure_ascii=False
    )

    with get_connection() as connection:

        cursor = connection.execute("""
            INSERT INTO papers (
                title,
                authors,
                abstract,
                full_text,
                page_count,
                word_count,
                analysis,
                uploaded_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            paper_data.get("title", "Untitled Paper"),
            paper_data.get("authors", "Unknown"),
            paper_data.get("abstract", ""),
            paper_data.get("full_text", ""),
            paper_data.get("page_count", 0),
            paper_data.get("word_count", 0),
            analysis_json,
            uploaded_at
        ))

        connection.commit()

        return cursor.lastrowid


def get_all_papers(search_query=""):
    """
    Retrieve all papers or search by title,
    author or abstract.
    """

    with get_connection() as connection:

        if search_query.strip():

            query = f"%{search_query.strip()}%"

            cursor = connection.execute("""
                SELECT
                    id,
                    title,
                    authors,
                    abstract,
                    page_count,
                    word_count,
                    uploaded_at
                FROM papers
                WHERE title LIKE ?
                   OR authors LIKE ?
                   OR abstract LIKE ?
                ORDER BY uploaded_at DESC
            """, (query, query, query))

        else:

            cursor = connection.execute("""
                SELECT
                    id,
                    title,
                    authors,
                    abstract,
                    page_count,
                    word_count,
                    uploaded_at
                FROM papers
                ORDER BY uploaded_at DESC
            """)

        return [dict(row) for row in cursor.fetchall()]


def get_paper_by_id(paper_id):
    """Retrieve one complete research paper."""

    with get_connection() as connection:

        cursor = connection.execute("""
            SELECT *
            FROM papers
            WHERE id = ?
        """, (paper_id,))

        row = cursor.fetchone()

        if row is None:
            return None

        paper = dict(row)

        # Convert saved JSON back into a Python dictionary
        paper["analysis"] = json.loads(
            paper["analysis"]
        ) if paper["analysis"] else {}

        return paper


def delete_paper(paper_id):
    """Delete a research paper from the database."""

    with get_connection() as connection:

        cursor = connection.execute("""
            DELETE FROM papers
            WHERE id = ?
        """, (paper_id,))

        connection.commit()

        return cursor.rowcount > 0


def get_database_statistics():
    """Get basic database statistics."""

    with get_connection() as connection:

        cursor = connection.execute("""
            SELECT
                COUNT(*) AS total_papers,
                COALESCE(SUM(page_count), 0) AS total_pages,
                COALESCE(SUM(word_count), 0) AS total_words
            FROM papers
        """)

        return dict(cursor.fetchone())
