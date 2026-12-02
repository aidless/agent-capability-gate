"""Repository-level smoke tests.

Run from the repository root:

    python3 -m unittest discover -s tests -v
"""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
CHECKER = REPO / "scripts" / "capability_registry_check.py"
PROBE = REPO / "scripts" / "capability_offline_probe.py"
REGISTRY = REPO / "examples" / "capability-registry.md"
MIRROR = REPO / "examples" / "mirror"


def run(script, *args):
    return subprocess.run(
        [sys.executable, str(script), *args],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=False,
    )


class CapabilityRegistryTests(unittest.TestCase):
    def test_example_registry_passes(self):
        result = run(CHECKER, str(REGISTRY))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("problems=0 PASS", result.stdout)

    def test_checker_selftest_is_green(self):
        result = run(CHECKER, str(REGISTRY), "--selftest")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("SELFTEST PASS", result.stdout)

    def test_stale_high_status_anchor_is_red(self):
        text = REGISTRY.read_text(encoding="utf-8")
        stale = text.replace("2026-12-02；examples/", "2025-01-01；examples/", 1)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "registry.md"
            path.write_text(stale, encoding="utf-8")
            result = run(CHECKER, str(path))
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("older than", result.stdout)


class OfflineProbeTests(unittest.TestCase):
    def test_fixture_mirror_answers_offline(self):
        result = run(PROBE, "--mirror", str(MIRROR))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('"offline_drill": true', result.stdout)

    def test_probe_selftest_is_green(self):
        result = run(PROBE, "--mirror", str(MIRROR), "--selftest")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("SELFTEST PASS", result.stdout)

    def test_manifest_mutation_is_red(self):
        with tempfile.TemporaryDirectory() as tmp:
            mirror = Path(tmp) / "mirror"
            mirror.mkdir()
            (mirror / "core").mkdir()
            (mirror / "system").mkdir()
            for rel, body in [
                ("core/constitution.md", "高一层的结构"),
                ("core/capability.md", "设计 候选 已测试实现 已验证能力 可复用能力"),
                ("system/entry.md", "最值得做的事 怎样继续"),
            ]:
                (mirror / rel).write_text(body, encoding="utf-8")
            (mirror / "_manifest.json").write_text(
                '{"core/constitution.md":"OK","core/capability.md":"ERR","system/entry.md":"OK"}',
                encoding="utf-8",
            )
            result = run(PROBE, "--mirror", str(mirror))
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("manifest OK=", result.stdout)


if __name__ == "__main__":
    unittest.main()
