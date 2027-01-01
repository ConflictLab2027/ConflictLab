"""Tests for deletion, rename and unified change detection."""

import hashlib
import json
import unittest
from unittest.mock import patch

from backend.change_detector.baseline_comparator import (
    compare_file_deletions,
    compare_file_renames,
    compare_all_changes,
    ChangeDetectionError,
)

from backend.change_detector.change_detection_service import (
    detect_all_changes,
)


def entry(path, content):
    return {
        "path": path,
        "size": len(content),
        "sha256": hashlib.sha256(content).hexdigest(),
    }


def make_baseline(files):
    canonical = json.dumps(
        files,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")

    return {
        "files": files,
        "manifest_hash": hashlib.sha256(canonical).hexdigest(),
        "commit_id": "test-commit",
    }


class ChangeDetectionTests(unittest.TestCase):

    def setUp(self):
        self.files = [
            entry("calculator.py", b"calculator"),
            entry("main.py", b"main"),
            entry("README.md", b"documentation"),
        ]

        self.baseline = make_baseline(self.files)

    def snapshot(self, files, agent="agent_a"):
        return {
            "repository_id": "test-repository",
            "agent_name": agent,
            "files": files,
        }

    def compare(self, files, agent="agent_a"):
        return compare_all_changes(
            self.baseline,
            self.snapshot(files, agent),
        )

    def test_01_unchanged_workspace(self):
        self.assertEqual(
            self.compare(self.files)["total_changes"], 0
        )

    def test_02_single_deletion(self):
        result = self.compare(self.files[1:])
        self.assertEqual(result["deleted_count"], 1)

    def test_03_multiple_deletions(self):
        result = self.compare(self.files[2:])
        self.assertEqual(result["deleted_count"], 2)

    def test_04_all_files_deleted(self):
        result = self.compare([])
        self.assertEqual(result["deleted_count"], 3)

    def test_05_deleted_path(self):
        result = self.compare(self.files[1:])
        self.assertEqual(
            result["deleted_files"][0]["path"],
            "calculator.py",
        )

    def test_06_deleted_hash(self):
        result = self.compare(self.files[1:])
        self.assertEqual(
            result["deleted_files"][0]["sha256"],
            self.files[0]["sha256"],
        )

    def test_07_deleted_bytes(self):
        result = self.compare(self.files[1:])
        self.assertEqual(
            result["deleted_bytes"],
            len(b"calculator"),
        )

    def test_08_deletion_type(self):
        result = self.compare(self.files[1:])
        self.assertEqual(
            result["deleted_files"][0]["change_type"],
            "deleted",
        )

    def test_09_exact_rename(self):
        result = self.compare(
            self.files[1:] +
            [entry("math_utils.py", b"calculator")]
        )
        self.assertEqual(result["renamed_count"], 1)

    def test_10_rename_original_path(self):
        result = self.compare(
            self.files[1:] +
            [entry("math_utils.py", b"calculator")]
        )
        self.assertEqual(
            result["renamed_files"][0]["original_path"],
            "calculator.py",
        )

    def test_11_rename_current_path(self):
        result = self.compare(
            self.files[1:] +
            [entry("math_utils.py", b"calculator")]
        )
        self.assertEqual(
            result["renamed_files"][0]["current_path"],
            "math_utils.py",
        )

    def test_12_directory_move(self):
        result = self.compare(
            self.files[1:] +
            [entry("src/calculator.py", b"calculator")]
        )
        self.assertEqual(result["renamed_count"], 1)

    def test_13_rename_not_added(self):
        result = self.compare(
            self.files[1:] +
            [entry("math_utils.py", b"calculator")]
        )
        self.assertEqual(result["added_count"], 0)

    def test_14_rename_not_deleted(self):
        result = self.compare(
            self.files[1:] +
            [entry("math_utils.py", b"calculator")]
        )
        self.assertEqual(result["deleted_count"], 0)

    def test_15_rename_counted_once(self):
        result = self.compare(
            self.files[1:] +
            [entry("math_utils.py", b"calculator")]
        )
        self.assertEqual(result["total_changes"], 1)

    def test_16_rename_with_content_change(self):
        result = self.compare(
            self.files[1:] +
            [entry("math_utils.py", b"changed")]
        )
        self.assertEqual(result["renamed_count"], 0)
        self.assertEqual(result["added_count"], 1)
        self.assertEqual(result["deleted_count"], 1)

    def test_17_copy_not_rename(self):
        result = self.compare(
            self.files +
            [entry("copy.py", b"calculator")]
        )
        self.assertEqual(result["renamed_count"], 0)
        self.assertEqual(result["added_count"], 1)

    def test_18_multiple_unique_renames(self):
        result = self.compare([
            entry("math_utils.py", b"calculator"),
            entry("app.py", b"main"),
            self.files[2],
        ])
        self.assertEqual(result["renamed_count"], 2)
        self.assertEqual(result["total_changes"], 2)

    def test_19_ambiguous_one_to_many(self):
        result = self.compare(
            self.files[1:] + [
                entry("copy_a.py", b"calculator"),
                entry("copy_b.py", b"calculator"),
            ]
        )
        self.assertEqual(result["ambiguous_count"], 1)
        self.assertEqual(result["renamed_count"], 0)
        self.assertEqual(result["added_count"], 2)
        self.assertEqual(result["deleted_count"], 1)

    def test_20_ambiguous_many_to_one(self):
        self.baseline = make_baseline([
            entry("a.py", b"same"),
            entry("b.py", b"same"),
        ])

        result = self.compare([
            entry("c.py", b"same")
        ])

        self.assertEqual(result["ambiguous_count"], 1)
        self.assertEqual(result["renamed_count"], 0)

    def test_21_ambiguous_many_to_many(self):
        self.baseline = make_baseline([
            entry("a.py", b"same"),
            entry("b.py", b"same"),
        ])

        result = self.compare([
            entry("c.py", b"same"),
            entry("d.py", b"same"),
        ])

        self.assertEqual(result["ambiguous_count"], 1)
        self.assertEqual(result["renamed_count"], 0)
        self.assertEqual(result["total_changes"], 4)

    def test_22_empty_file_rename(self):
        self.baseline = make_baseline([
            entry("empty.txt", b"")
        ])

        result = self.compare([
            entry("blank.txt", b"")
        ])

        self.assertEqual(result["renamed_count"], 1)

    def test_23_binary_file_rename(self):
        self.baseline = make_baseline([
            entry("a.bin", b"\x00\x01")
        ])

        result = self.compare([
            entry("b.bin", b"\x00\x01")
        ])

        self.assertEqual(result["renamed_count"], 1)

    def test_24_mixed_changes(self):
        result = self.compare([
            entry("math_utils.py", b"calculator"),
            entry("main.py", b"updated"),
            entry("new.py", b"new"),
        ])

        self.assertEqual(result["added_count"], 1)
        self.assertEqual(result["modified_count"], 1)
        self.assertEqual(result["deleted_count"], 1)
        self.assertEqual(result["renamed_count"], 1)
        self.assertEqual(result["total_changes"], 4)

    def test_25_agent_independence(self):
        a = self.compare(self.files[1:], "agent_a")
        b = self.compare(self.files, "agent_b")

        self.assertEqual(a["deleted_count"], 1)
        self.assertEqual(b["total_changes"], 0)
        self.assertEqual(a["agent_name"], "agent_a")
        self.assertEqual(b["agent_name"], "agent_b")

    def test_26_corrupt_baseline(self):
        self.baseline["manifest_hash"] = "invalid"

        with self.assertRaises(ChangeDetectionError):
            self.compare(self.files)

    def test_27_duplicate_workspace_paths(self):
        with self.assertRaises(ChangeDetectionError):
            self.compare([self.files[0], self.files[0]])

    def test_28_duplicate_baseline_paths(self):
        self.baseline = make_baseline([
            self.files[0], self.files[0]
        ])

        with self.assertRaises(ChangeDetectionError):
            self.compare(self.files)

    def test_29_raw_deletion_comparator(self):
        result = compare_file_deletions(
            self.baseline,
            self.snapshot(self.files[1:]),
        )
        self.assertEqual(result["deleted_count"], 1)

    def test_30_raw_rename_comparator(self):
        result = compare_file_renames(
            self.baseline,
            self.snapshot(
                self.files[1:] +
                [entry("renamed.py", b"calculator")]
            ),
        )
        self.assertEqual(result["renamed_count"], 1)

    def test_31_response_metadata(self):
        result = self.compare(self.files)

        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["baseline_file_count"], 3)
        self.assertEqual(result["current_file_count"], 3)
        self.assertEqual(
            result["baseline_hash"],
            self.baseline["manifest_hash"],
        )

    def test_32_unsupported_agent(self):
        with self.assertRaises(ChangeDetectionError):
            detect_all_changes(1, "agent_c")

    def test_33_service_single_scan(self):
        module = (
            "backend.change_detector.change_detection_service"
        )

        workspace = {
            "baseline_commit": self.baseline["commit_id"],
            "baseline_hash": self.baseline["manifest_hash"],
        }

        with patch(
            module + ".get_repository",
            return_value={"id": "test-repository"},
        ), patch(
            module + ".get_baseline",
            return_value=self.baseline,
        ), patch(
            module + ".get_agent_workspace",
            return_value=workspace,
        ), patch(
            module + ".scan_agent_workspace",
            return_value=self.snapshot(self.files[1:]),
        ) as scanner:

            result = detect_all_changes(1, "agent_a")

            scanner.assert_called_once_with(workspace)

        self.assertEqual(result["deleted_count"], 1)
        self.assertEqual(result["project_id"], 1)
        self.assertEqual(result["baseline_commit"], "test-commit")

    def test_34_service_baseline_mismatch(self):
        module = (
            "backend.change_detector.change_detection_service"
        )

        with patch(
            module + ".get_repository",
            return_value={"id": "test-repository"},
        ), patch(
            module + ".get_baseline",
            return_value=self.baseline,
        ), patch(
            module + ".get_agent_workspace",
            return_value={
                "baseline_commit": "wrong-commit",
                "baseline_hash": self.baseline["manifest_hash"],
            },
        ), patch(
            module + ".scan_agent_workspace",
        ) as scanner:

            with self.assertRaises(ChangeDetectionError):
                detect_all_changes(1, "agent_a")

            scanner.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
