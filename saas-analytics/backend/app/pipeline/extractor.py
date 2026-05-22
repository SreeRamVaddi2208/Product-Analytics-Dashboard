import logging
from pathlib import Path

import pandas as pd
import requests
import sqlalchemy

from app.config import settings

logger = logging.getLogger(__name__)


def extract_from_postgres(query: str, params: dict = None) -> pd.DataFrame:
    """Extract data from source PostgreSQL or MySQL database."""
    try:
        engine = sqlalchemy.create_engine(settings.source_db_url)
        with engine.connect() as conn:
            stmt = sqlalchemy.text(query)
            df = pd.read_sql(stmt, conn, params=params)
        engine.dispose()
        logger.info(f"Extracted {len(df)} rows from source DB.")
        return df
    except Exception as e:
        logger.error(f"DB extraction failed: {e}")
        raise


def extract_from_rest_api(endpoint: str, params: dict = None) -> pd.DataFrame:
    """Extract data from a REST API endpoint with pagination support."""
    all_records: list[dict] = []
    url = f"{settings.api_source_url}/{endpoint}"
    headers = {"Authorization": f"Bearer {settings.api_source_key}"}
    page = 1

    try:
        while True:
            response = requests.get(
                url,
                headers=headers,
                params={**(params or {}), "page": page, "per_page": 100},
                timeout=15,
            )
            response.raise_for_status()
            data = response.json()

            records = data.get("data", data if isinstance(data, list) else [])
            if not records:
                break

            all_records.extend(records)
            page += 1

            if not data.get("has_more", False):
                break

        df = pd.DataFrame(all_records)
        logger.info(f"Extracted {len(df)} records from REST API endpoint: {endpoint}")
        return df
    except Exception as e:
        logger.error(f"REST API extraction failed for {endpoint}: {e}")
        raise


def extract_from_csv_directory() -> dict[str, pd.DataFrame]:
    """Scan watch directory and extract all new CSV/Excel files."""
    results: dict[str, pd.DataFrame] = {}
    watch_path = Path(settings.csv_watch_dir)
    watch_path.mkdir(parents=True, exist_ok=True)

    for file_path in watch_path.glob("*"):
        if file_path.suffix.lower() == ".csv":
            try:
                df = pd.read_csv(file_path)
                results[file_path.stem] = df
                logger.info(f"Extracted {len(df)} rows from CSV: {file_path.name}")
            except Exception as e:
                logger.error(f"CSV read failed for {file_path.name}: {e}")
        elif file_path.suffix.lower() in (".xlsx", ".xls"):
            try:
                df = pd.read_excel(file_path)
                results[file_path.stem] = df
                logger.info(f"Extracted {len(df)} rows from Excel: {file_path.name}")
            except Exception as e:
                logger.error(f"Excel read failed for {file_path.name}: {e}")

    return results
