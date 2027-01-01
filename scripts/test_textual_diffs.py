"""Functional tests for baseline-relative textual differences."""

import hashlib
import unittest

from unittest.mock import patch

from backend.change_detector.text_diff_engine import (
    generate_text_diff,
    TextDiffError,
)

from backend.change_detector.diff_statistics import (
    calculate_diff_statistics,
)

from backend.change_detector.diff_service import (
    get_file_diff,
    DiffServiceError,
)

from backend.change_detector.baseline_content_reader import (
    read_baseline_content,
    BaselineContentError,
)

from backend.change_detector.agent_content_reader import (
    read_agent_content,
    AgentContentError,
)


def make_diff(old, new, old_path="test.py", new_path="test.py"):
    return generate_text_diff(
        old, new, old_path, new_path
    )


class TestTextDiffEngine(unittest.TestCase):

    def test_01_unchanged_content(self):
        result = make_diff(b"x = 1\n", b"x = 1\n")
        self.assertFalse(result["content_changed"])
        self.assertEqual(result["unified_diff"], "")

    def test_02_modified_content(self):
        result = make_diff(b"x = 1\n", b"x = 2\n")
        self.assertTrue(result["content_changed"])
        self.assertIn("-x = 1", result["unified_diff"])
        self.assertIn("+x = 2", result["unified_diff"])

    def test_03_added_file(self):
        result = make_diff(b"", b"x = 1\n", None, "new.py")
        self.assertIn("--- /dev/null", result["unified_diff"])
        self.assertIn("+x = 1", result["unified_diff"])

    def test_04_deleted_file(self):
        result = make_diff(b"x = 1\n", b"", "old.py", None)
        self.assertIn("+++ /dev/null", result["unified_diff"])
        self.assertIn("-x = 1", result["unified_diff"])

    def test_05_exact_rename(self):
        result = make_diff(
            b"x = 1\n", b"x = 1\n", "old.py", "new.py"
        )
        self.assertFalse(result["content_changed"])
        self.assertNotEqual(
            result["original_path"], result["current_path"]
        )

    def test_06_empty_files(self):
        result = make_diff(b"", b"")
        self.assertEqual(result["unified_diff"], "")
        self.assertFalse(result["is_binary"])

    def test_07_binary_original(self):
        result = make_diff(b"\x00\x01", b"hello")
        self.assertTrue(result["is_binary"])

    def test_08_binary_current(self):
        result = make_diff(b"hello", b"\x00\x02")
        self.assertTrue(result["is_binary"])

    def test_09_invalid_utf8(self):
        result = make_diff(b"hello", b"\xff\xfe")
        self.assertEqual(
            result["status"], "binary_or_unsupported"
        )

    def test_10_unicode_content(self):
        result = make_diff(
            "hello\n".encode("utf-8"),
            "hello \u03a9\n".encode("utf-8"),
        )
        self.assertFalse(result["is_binary"])
        self.assertIn("\u03a9", result["unified_diff"])

    def test_11_missing_final_newline(self):
        result = make_diff(b"x = 1", b"x = 2")
        self.assertIn(
            "No newline at end of file",
            result["unified_diff"],
        )

    def test_12_line_ending_change(self):
        result = make_diff(b"x = 1\r\n", b"x = 1\n")
        self.assertTrue(result["content_changed"])

    def test_13_bom_preservation(self):
        result = make_diff(
            b"\xef\xbb\xbfx = 1\n",
            b"x = 1\n",
        )
        self.assertTrue(result["content_changed"])
        self.assertTrue(
            result["original_text"].startswith("\ufeff")
        )

    def test_14_original_hash(self):
        result = make_diff(b"old", b"new")
        self.assertEqual(
            result["original_sha256"],
            hashlib.sha256(b"old").hexdigest(),
        )

    def test_15_current_hash(self):
        result = make_diff(b"old", b"new")
        self.assertEqual(
            result["current_sha256"],
            hashlib.sha256(b"new").hexdigest(),
        )

    def test_16_invalid_context(self):
        with self.assertRaises(TextDiffError):
            generate_text_diff(
                b"a", b"b", "a.py", "b.py",
                context_lines=-1,
            )

    def test_17_excessive_context(self):
        with self.assertRaises(TextDiffError):
            generate_text_diff(
                b"a", b"b", "a.py", "b.py",
                context_lines=21,
            )

    def test_18_invalid_content_type(self):
        with self.assertRaises(TextDiffError):
            make_diff("old", b"new")

    def test_19_line_limit(self):
        with self.assertRaises(TextDiffError):
            make_diff(b"x\n" * 20001, b"y\n")

    def test_20_control_character(self):
        result = make_diff(b"hello", b"hello\x01")
        self.assertTrue(result["is_binary"])


class TestDiffStatistics(unittest.TestCase):

    def test_21_replacement_statistics(self):
        stats = calculate_diff_statistics(
            make_diff(b"x = 1\n", b"x = 2\n")
        )
        self.assertEqual(stats["added_lines"], 1)
        self.assertEqual(stats["removed_lines"], 1)
        self.assertEqual(stats["total_changed_lines"], 2)

    def test_22_added_lines(self):
        stats = calculate_diff_statistics(
            make_diff(b"", b"a\nb\nc\n")
        )
        self.assertEqual(stats["added_lines"], 3)
        self.assertEqual(stats["net_line_change"], 3)

    def test_23_removed_lines(self):
        stats = calculate_diff_statistics(
            make_diff(b"a\nb\nc\n", b"")
        )
        self.assertEqual(stats["removed_lines"], 3)
        self.assertEqual(stats["net_line_change"], -3)

    def test_24_unchanged_lines(self):
        stats = calculate_diff_statistics(
            make_diff(b"a\nb\n", b"a\nb\n")
        )
        self.assertEqual(stats["unchanged_lines"], 2)
        self.assertEqual(stats["total_changed_lines"], 0)

    def test_25_binary_statistics(self):
        stats = calculate_diff_statistics(
            make_diff(b"\x00", b"\x01")
        )
        self.assertFalse(stats["statistics_available"])
        self.assertIsNone(stats["added_lines"])

    def test_26_empty_statistics(self):
        stats = calculate_diff_statistics(
            make_diff(b"", b"")
        )
        self.assertEqual(stats["original_lines"], 0)
        self.assertEqual(stats["current_lines"], 0)
        self.assertEqual(stats["hunk_count"], 0)

    def test_27_multiple_hunks(self):
        old = [f"line {i}\n" for i in range(30)]
        new = old.copy()
        new[1] = "first change\n"
        new[28] = "second change\n"

        stats = calculate_diff_statistics(
            make_diff(
                "".join(old).encode(),
                "".join(new).encode(),
            )
        )
        self.assertEqual(stats["hunk_count"], 2)

    def test_28_header_like_content(self):
        stats = calculate_diff_statistics(
            make_diff(b"--old\n", b"++new\n")
        )
        self.assertEqual(stats["added_lines"], 1)
        self.assertEqual(stats["removed_lines"], 1)

    def test_29_newline_statistics(self):
        stats = calculate_diff_statistics(
            make_diff(b"x = 1", b"x = 1\n")
        )
        self.assertEqual(stats["added_lines"], 1)
        self.assertEqual(stats["removed_lines"], 1)

    def test_30_rename_statistics(self):
        stats = calculate_diff_statistics(
            make_diff(b"a\n", b"a\n", "a.py", "b.py")
        )
        self.assertEqual(stats["total_changed_lines"], 0)
        self.assertEqual(stats["unchanged_lines"], 1)


class TestContentReaderValidation(unittest.TestCase):

    def test_31_baseline_traversal(self):
        with self.assertRaises(BaselineContentError):
            read_baseline_content({}, {}, "../secret.py")

    def test_32_baseline_absolute_path(self):
        with self.assertRaises(BaselineContentError):
            read_baseline_content({}, {}, "C:/secret.py")

    def test_33_baseline_git_access(self):
        with self.assertRaises(BaselineContentError):
            read_baseline_content({}, {}, ".git/config")

    def test_34_baseline_secret_access(self):
        with self.assertRaises(BaselineContentError):
            read_baseline_content({}, {}, ".env")

    def test_35_baseline_empty_path(self):
        with self.assertRaises(BaselineContentError):
            read_baseline_content({}, {}, "")

    def test_36_unsupported_agent(self):
        with self.assertRaises(AgentContentError):
            read_agent_content(1, "agent_c", "test.py")

    def test_37_corrupt_manifest(self):
        baseline = {
            "files": [],
            "manifest_hash": "invalid",
        }
        with self.assertRaises(BaselineContentError):
            read_baseline_content({}, baseline, "test.py")


class TestUnifiedDiffService(unittest.TestCase):

    def test_38_invalid_agent(self):
        with self.assertRaises(DiffServiceError):
            get_file_diff(1, "agent_c", "test.py")

    def test_39_empty_path(self):
        with self.assertRaises(DiffServiceError):
            get_file_diff(1, "agent_a", "")

    @patch(
        "backend.change_detector.diff_service.get_repository",
        return_value=None,
    )
    def test_40_missing_repository(self, repository):
        with self.assertRaises(DiffServiceError):
            get_file_diff(1, "agent_a", "test.py")

    @patch(
        "backend.change_detector.diff_service.get_baseline",
        return_value=None,
    )
    @patch(
        "backend.change_detector.diff_service.get_repository",
        return_value={"id": "repository"},
    )
    def test_41_missing_baseline(self, repository, baseline):
        with self.assertRaises(DiffServiceError):
            get_file_diff(1, "agent_a", "test.py")


if __name__ == "__main__":
    unittest.main(verbosity=2)
