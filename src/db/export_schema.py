"""
Write the database schema (PostgreSQL and SQLite) and small sample-data CSVs for the repository.
"""

import json

import pandas as pd
from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.schema import CreateIndex, CreateTable

import src.db.models  # noqa: F401  (registers every table)
from src.config import BASE_DIR
from src.db.session import Base, engine



def main(sample_rows: int = 50) -> None:
    docs, sample = BASE_DIR / "docs", BASE_DIR / "data" / "sample"
    docs.mkdir(exist_ok=True)
    sample.mkdir(parents=True, exist_ok=True)

    for name, dialect in (("postgresql", postgresql.dialect()), ("sqlite", sqlite.dialect())):
        parts = [f"-- Generated from the SQLAlchemy models ({name}). Do not edit by hand."]
        for table in Base.metadata.sorted_tables:
            parts.append(str(CreateTable(table).compile(dialect=dialect)).strip() + ";")
            for index in sorted(table.indexes, key=lambda i: i.name or ""):
                parts.append(str(CreateIndex(index).compile(dialect=dialect)).strip() + ";")
        (docs / f"schema_{name}.sql").write_text("\n\n".join(parts) + "\n", encoding="utf-8")

    with engine.connect() as conn:
        for table in Base.metadata.sorted_tables:
            df = pd.read_sql(table.select().limit(sample_rows), conn)
            if df.empty:
                continue
            for col in df.columns:
                if df[col].map(lambda v: isinstance(v, (dict, list))).any():
                    df[col] = df[col].map(lambda v: json.dumps(v) if isinstance(v, (dict, list)) else v)
            df.to_csv(sample / f"{table.name}.csv", index=False)
    print(f"Schema written to {docs}; sample rows (up to {sample_rows} per table) written to {sample}")




if __name__ == "__main__":
    main()

    