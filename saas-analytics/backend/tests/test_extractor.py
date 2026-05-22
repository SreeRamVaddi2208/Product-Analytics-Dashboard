import pytest
import pandas as pd
from unittest.mock import patch, MagicMock
from pathlib import Path
import tempfile
import os


class TestExtractFromCSVDirectory:
    """Tests for CSV/Excel file extraction."""

    def test_reads_csv_files(self, tmp_path):
        csv_file = tmp_path / "users.csv"
        csv_file.write_text("external_id,email,signup_date\n1,a@b.com,2024-01-01\n")

        with patch("app.pipeline.extractor.settings") as mock_settings:
            mock_settings.csv_watch_dir = str(tmp_path)
            from app.pipeline.extractor import extract_from_csv_directory
            results = extract_from_csv_directory()

        assert "users" in results
        assert len(results["users"]) == 1
        assert results["users"]["email"].iloc[0] == "a@b.com"

    def test_reads_xlsx_files(self, tmp_path):
        xlsx_file = tmp_path / "data.xlsx"
        df = pd.DataFrame({"col1": [1, 2], "col2": ["a", "b"]})
        df.to_excel(xlsx_file, index=False)

        with patch("app.pipeline.extractor.settings") as mock_settings:
            mock_settings.csv_watch_dir = str(tmp_path)
            from app.pipeline.extractor import extract_from_csv_directory
            results = extract_from_csv_directory()

        assert "data" in results
        assert len(results["data"]) == 2

    def test_empty_directory(self, tmp_path):
        with patch("app.pipeline.extractor.settings") as mock_settings:
            mock_settings.csv_watch_dir = str(tmp_path)
            from app.pipeline.extractor import extract_from_csv_directory
            results = extract_from_csv_directory()

        assert results == {}

    def test_skips_non_data_files(self, tmp_path):
        (tmp_path / "readme.txt").write_text("not a data file")
        (tmp_path / "image.png").write_bytes(b"\x89PNG")

        with patch("app.pipeline.extractor.settings") as mock_settings:
            mock_settings.csv_watch_dir = str(tmp_path)
            from app.pipeline.extractor import extract_from_csv_directory
            results = extract_from_csv_directory()

        assert results == {}
