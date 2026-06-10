"""Tests for utility functions: _normalize_folder, get_cache_file, format_eta."""

import os
import re
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import mediasweep_pro as msp


class TestNormalizeFolder:
    def test_forward_slashes_converted(self):
        assert msp._normalize_folder("S:/foo/bar") == "S:\\FOO\\BAR"

    def test_backslashes_preserved(self):
        assert msp._normalize_folder("S:\\foo\\bar") == "S:\\FOO\\BAR"

    def test_trailing_slash_removed(self):
        assert msp._normalize_folder("C:\\Users\\") == "C:\\USERS"

    def test_trailing_forward_slash_removed(self):
        result = msp._normalize_folder("C:/Users/")
        assert not result.endswith("\\") or result == "C:\\USERS"

    def test_case_uppercased(self):
        assert msp._normalize_folder("d:\\photos\\vacation") == "D:\\PHOTOS\\VACATION"

    def test_leading_trailing_spaces_stripped(self):
        assert msp._normalize_folder("  C:\\foo  ") == "C:\\FOO"

    def test_mixed_separators(self):
        result = msp._normalize_folder("C:/foo\\bar/baz")
        assert result == "C:\\FOO\\BAR\\BAZ"

    def test_empty_string(self):
        assert msp._normalize_folder("") == ""

    def test_single_drive_letter(self):
        assert msp._normalize_folder("C:") == "C:"


class TestGetCacheFile:
    def test_returns_path_in_cache_dir(self):
        result = msp.get_cache_file("C:\\Photos")
        assert result.startswith(msp.CACHE_DIR)

    def test_starts_with_dedup_cache_prefix(self):
        result = msp.get_cache_file("C:\\Photos")
        basename = os.path.basename(result)
        assert basename.startswith("dedup_cache_")

    def test_ends_with_json_extension(self):
        result = msp.get_cache_file("C:\\Photos")
        assert result.endswith(".json")

    def test_different_folders_get_different_cache_files(self):
        r1 = msp.get_cache_file("C:\\Photos")
        r2 = msp.get_cache_file("D:\\Videos")
        assert r1 != r2

    def test_same_folder_different_case_same_result(self):
        r1 = msp.get_cache_file("C:\\Photos")
        r2 = msp.get_cache_file("c:\\photos")
        assert r1 == r2

    def test_forward_and_back_slash_same_result(self):
        r1 = msp.get_cache_file("C:/Photos/Sub")
        r2 = msp.get_cache_file("C:\\Photos\\Sub")
        assert r1 == r2


class TestFormatEta:
    def test_seconds_only(self):
        result = msp.format_eta(30)
        assert result.startswith("30s")
        assert "(done ~" in result

    def test_minutes_and_seconds(self):
        result = msp.format_eta(90)
        assert result.startswith("1m 30s")

    def test_hours_and_minutes(self):
        result = msp.format_eta(3661)
        assert result.startswith("1h 1m")

    def test_zero_seconds(self):
        result = msp.format_eta(0)
        assert result.startswith("0s")

    def test_exactly_one_minute(self):
        result = msp.format_eta(60)
        assert result.startswith("1m 0s")

    def test_exactly_one_hour(self):
        result = msp.format_eta(3600)
        assert result.startswith("1h 0m")

    def test_contains_time_estimate(self):
        result = msp.format_eta(120)
        # Should contain AM or PM time
        assert "AM" in result or "PM" in result
