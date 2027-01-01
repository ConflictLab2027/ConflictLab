"""Functional tests for file modification detection."""

import hashlib
import json
import unittest
from unittest.mock import patch

from backend.change_detector.baseline_comparator import (
    compare_file_modifications,
    ChangeDetectionError,
)

from backend.change_detector.modification_detector import (
    detect_file_modifications,
)


def file_entry(path, content):
    return {
        "path": path,
        "size": len(content),
        "sha256": hashlib.sha256(content).hexdigest(),
    }


class ModificationTests(unittest.TestCase):

    def setUp(self):
        files = [
            file_entry("main.py", b"print(1)"),
            file_entry("utils.py", b"x = 10"),
            file_entry("README.md", b"Original"),
        ]

        canonical = json.dumps(
            files,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode("utf-8")

        self.baseline = {
            "files": files,
            "manifest_hash": hashlib.sha256(
                canonical
            ).hexdigest(),
            "commit_id": "test-commit",
        }

    def snapshot(self, files, agent="agent_a"):
        return {
            "repository_id": "test-repository",
            "agent_name": agent,
            "files": files,
        }

    def compare(self, files, agent="agent_a"):
        return compare_file_modifications(
            self.baseline,
            self.snapshot(files, agent),
        )

    def test_01_unchanged_files(self):
        result = self.compare(self.baseline["files"])
        self.assertEqual(result["modified_count"], 0)

    def test_02_same_size_modification(self):
        result = self.compare([
            file_entry("main.py", b"print(2)")
        ])
        self.assertEqual(result["modified_count"], 1)
        self.assertEqual(
            result["modified_files"][0]["size_difference"], 0
        )

    def test_03_larger_file(self):
        result = self.compare([
            file_entry("main.py", b"print(12345)")
        ])
        self.assertGreater(
            result["modified_files"][0]["size_difference"], 0
        )

    def test_04_smaller_file(self):
        result = self.compare([
            file_entry("main.py", b"x=1")
        ])
        self.assertLess(
            result["modified_files"][0]["size_difference"], 0
        )

    def test_05_empty_file(self):
        result = self.compare([
            file_entry("main.py", b"")
        ])
        self.assertEqual(
            result["modified_files"][0]["current_size"], 0
        )

    def test_06_added_file_excluded(self):
        result = self.compare(
            self.baseline["files"] +
            [file_entry("new.py", b"x=1")]
        )
        self.assertEqual(result["modified_count"], 0)

    def test_07_deleted_file_excluded(self):
        result = self.compare(self.baseline["files"][1:])
        self.assertEqual(result["modified_count"], 0)

    def test_08_multiple_modifications(self):
        result = self.compare([
            file_entry("main.py", b"print(9)"),
            file_entry("utils.py", b"x = 99"),
        ])
        self.assertEqual(result["modified_count"], 2)

    def test_09_original_hash(self):
        result = self.compare([
            file_entry("main.py", b"print(2)")
        ])
        self.assertEqual(
            result["modified_files"][0]["original_sha256"],
            self.baseline["files"][0]["sha256"],
        )

    def test_10_current_hash(self):
        updated = file_entry("main.py", b"print(2)")
        result = self.compare([updated])
        self.assertEqual(
            result["modified_files"][0]["current_sha256"],
            updated["sha256"],
        )

    def test_11_change_type(self):
        result = self.compare([
            file_entry("main.py", b"print(2)")
        ])
        self.assertEqual(
            result["modified_files"][0]["change_type"],
            "modified",
        )

    def test_12_agent_a_identity(self):
        result = self.compare([], "agent_a")
        self.assertEqual(result["agent_name"], "agent_a")

    def test_13_agent_b_identity(self):
        result = self.compare([], "agent_b")
        self.assertEqual(result["agent_name"], "agent_b")

    def test_14_agent_independence(self):
        a = self.compare([
            file_entry("main.py", b"print(2)")
        ], "agent_a")

        b = self.compare([
            file_entry("utils.py", b"x = 20")
        ], "agent_b")

        self.assertEqual(
            a["modified_files"][0]["path"], "main.py"
        )
        self.assertEqual(
            b["modified_files"][0]["path"], "utils.py"
        )

    def test_15_sorted_results(self):
        result = self.compare([
            file_entry("utils.py", b"x=20"),
            file_entry("main.py", b"print(2)"),
        ])
        self.assertEqual(
            [f["path"] for f in result["modified_files"]],
            ["main.py", "utils.py"],
        )

    def test_16_corrupt_baseline(self):
        self.baseline["manifest_hash"] = "invalid"

        with self.assertRaises(ChangeDetectionError):
            self.compare([])

    def test_17_duplicate_workspace_paths(self):
        entry = file_entry("main.py", b"print(2)")

        with self.assertRaises(ChangeDetectionError):
            self.compare([entry, entry])

    def test_18_binary_modification(self):
        result = self.compare([
            file_entry("main.py", b"\x00\x01\x02")
        ])
        self.assertEqual(result["modified_count"], 1)

    def test_19_response_metadata(self):
        result = self.compare(self.baseline["files"])

        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["baseline_file_count"], 3)
        self.assertEqual(result["current_file_count"], 3)
        self.assertEqual(
            result["baseline_hash"],
            self.baseline["manifest_hash"],
        )

    def test_20_unsupported_agent(self):
        with self.assertRaises(ChangeDetectionError):
            detect_file_modifications(1, "agent_c")

    @patch(
        "backend.change_detector.modification_detector"
        ".get_repository",
        return_value=None,
    )
    def test_21_missing_repository(self, mock_repository):
        with self.assertRaises(ChangeDetectionError):
            detect_file_modifications(1, "agent_a")

    def test_22_service_integration(self):
        module = (
            "backend.change_detector.modification_detector"
        )

        workspace = {
            "baseline_commit": self.baseline["commit_id"],
            "baseline_hash": self.baseline["manifest_hash"],
        }

        snapshot = self.snapshot([
            file_entry("main.py", b"print(2)")
        ])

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
            return_value=snapshot,
        ):
            result = detect_file_modifications(1, "agent_a")

        self.assertEqual(result["modified_count"], 1)
        self.assertEqual(result["project_id"], 1)
        self.assertEqual(result["baseline_commit"], "test-commit")

    def test_23_baseline_mismatch(self):
        module = (
            "backend.change_detector.modification_detector"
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
        ):
            with self.assertRaises(ChangeDetectionError):
                detect_file_modifications(1, "agent_a")


if __name__ == "__main__":
    unittest.main(verbosity=2)
