#!/usr/bin/env python3
"""Synthetic manifest-contract tests. These do not certify any game engine or VFX."""
import copy
import json
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path
from unittest.mock import patch

from validate_vfx_job import CORE_CHECKS, digest, image_size, validate_job


def png(width, height):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)
    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    pixels = (b"\x00" + b"\xff\x80\x20\xff" * width) * height
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b"")


class VFXManifestTests(unittest.TestCase):
    def setUp(self):
        package = Path(__file__).resolve().parent.parent
        self.temp = tempfile.TemporaryDirectory(prefix=".selftest-", dir=package)
        self.root = Path(self.temp.name).resolve()
        self.assertTrue(self.root.is_relative_to(package))
        self.addCleanup(self.temp.cleanup)
        (self.root / "engine.json").write_text('{"fixture_only":true}', encoding="utf-8")
        (self.root / "proof.json").write_text('{"synthetic_test_only":true}', encoding="utf-8")
        self.job = {
            "schema_version": 1, "job_id": "synthetic-test", "revision": "v001", "status": "verified",
            "engine": {"name": "SyntheticFixtureEngine", "version": "test-1"},
            "brief": {"intent": "manifest test", "style": "fixture", "camera": "fixture"},
            "artifacts": [{"id": "engine", "role": "engine_asset", "path": "engine.json", "status": "adopted",
                           "sha256": digest(self.root / "engine.json"), "provenance": {"method": "synthetic_fixture", "source": "test input"}}],
            "effects": [{"id": "bolt", "intent": "test", "timing": {"release_seconds": .2, "duration_seconds": .6, "impact_driver": "collision"},
                         "runtime_artifact_ids": ["engine"], "engine_entries": ["fixture://effect"],
                         "checks": {key: [key] for key in CORE_CHECKS}}],
            "evidence": []}
        for check in CORE_CHECKS:
            self.job["evidence"].append(self.evidence(check, check))
        self.job["evidence"][-1]["metrics"] = {
            "environment": {"platform": "fixture", "hardware": "fixture", "resolution": [640, 360], "quality": "fixture", "concurrency": 2},
            "measurements": [{"metric": "GPU", "unit": "ms", "baseline": [2., 2.], "with_effect": [2.2, 2.4],
                              "budget": {"mode": "delta_mean", "maximum": .5}}]}

    def evidence(self, ident, check):
        return {"id": ident, "check": check, "effect_ids": ["bolt"], "status": "pass", "path": "proof.json",
                "sha256": digest(self.root / "proof.json"), "summary": "synthetic contract fixture only", "build_id": "fixture",
                "observed_at": "2026-10-25T12:00:00+09:00", "subject_revision": "v001"}

    def test_complete_manifest_contract(self):
        result = validate_job(self.job, self.root)
        self.assertTrue(result["claim_verified"], result)

    def test_missing_lifecycle_cannot_claim_verified(self):
        self.job["effects"][0]["checks"].pop("death")
        result = validate_job(self.job, self.root)
        self.assertFalse(result["claim_verified"])
        self.assertTrue(any(item["check"] == "death" for item in result["pending_checks"]))

    def test_candidate_valid_is_not_verified(self):
        self.job["status"] = "candidate"
        self.job["effects"][0]["checks"] = {}
        result = validate_job(self.job, self.root)
        self.assertTrue(result["schema_valid"])
        self.assertFalse(result["ready_for_verified"])

    def test_draft_unknown_timing_is_pending_without_invented_values(self):
        self.job["status"] = "draft"
        self.job["engine"] = {"name": "unknown", "version": "unknown"}
        self.job["effects"][0]["timing"] = {"release_seconds": None, "duration_seconds": None, "impact_driver": None}
        result = validate_job(self.job, self.root)
        self.assertTrue(result["schema_valid"], result)
        self.assertFalse(result["ready_for_verified"])
        self.assertIsNone(self.job["effects"][0]["timing"]["release_seconds"])
        self.assertIsNone(self.job["effects"][0]["timing"]["impact_driver"])
        self.assertTrue(any(item["check"] == "timing_contract" for item in result["pending_checks"]))
        self.assertTrue(any(item["check"] == "engine_name" for item in result["pending_checks"]))

    def test_candidate_and_verified_still_require_known_timing(self):
        self.job["effects"][0]["timing"]["release_seconds"] = None
        for state in ("candidate", "verified"):
            with self.subTest(status=state):
                self.job["status"] = state
                result = validate_job(self.job, self.root)
                self.assertFalse(result["schema_valid"])
                self.assertFalse(result["claim_verified"])

    def test_draft_invalid_numbers_are_not_unknown(self):
        self.job["status"] = "draft"
        for value in (-1, "unknown", float("nan")):
            with self.subTest(value=value):
                self.job["effects"][0]["timing"]["release_seconds"] = value
                self.assertFalse(validate_job(self.job, self.root)["schema_valid"])

    def test_concept_cannot_be_runtime_resource(self):
        self.job["artifacts"][0]["role"] = "concept"
        self.assertFalse(validate_job(self.job, self.root)["schema_valid"])

    def test_concept_cannot_be_mislabeled_as_runtime_evidence(self):
        path = self.root / "concept.png"
        path.write_bytes(png(16, 16))
        self.job["artifacts"].append({"id": "concept", "role": "concept", "path": "concept.png", "status": "candidate"})
        runtime = next(row for row in self.job["evidence"] if row["check"] == "runtime")
        runtime.update(path="concept.png", sha256=digest(path))
        self.assertFalse(validate_job(self.job, self.root)["claim_verified"])

    def test_stale_revision_is_not_current_proof(self):
        self.job["evidence"][0]["subject_revision"] = "v000"
        result = validate_job(self.job, self.root)
        self.assertFalse(result["claim_verified"])
        self.assertTrue(any(item["check"] == "engine" for item in result["pending_checks"]))

    def test_changed_resource_hash_rejected(self):
        (self.root / "engine.json").write_text('{"changed":true}', encoding="utf-8")
        self.assertFalse(validate_job(self.job, self.root)["schema_valid"])

    def test_performance_over_budget_rejected(self):
        self.job["evidence"][-1]["metrics"]["measurements"][0]["with_effect"] = [8., 8.]
        self.assertFalse(validate_job(self.job, self.root)["schema_valid"])

    def test_linked_failure_is_not_hidden_by_pass(self):
        failed = self.evidence("runtime-failed", "runtime")
        failed["status"] = "fail"
        self.job["evidence"].append(failed)
        self.job["effects"][0]["checks"]["runtime"].append(failed["id"])
        self.assertFalse(validate_job(self.job, self.root)["claim_verified"])

    def add_atlas(self):
        path = self.root / "tiny.png"
        path.write_bytes(png(128, 64))
        atlas = {"id": "atlas", "role": "production_atlas", "path": "tiny.png", "status": "adopted",
                 "sha256": digest(path), "provenance": {"method": "synthetic_fixture", "source": "test sequence"},
                 "dimensions": [128, 64], "color_space": "linear", "channels": "RGBA", "alpha_mode": "straight",
                 "atlas": {"columns": 2, "rows": 1, "tile_width": 64, "tile_height": 64, "frame_count": 2,
                           "playback_fps": 4, "duration_seconds": .5, "loop": True, "temporal_source": "manual_sequence"},
                 "temporal_review_evidence": "temporal", "loop_review_evidence": "loop"}
        self.job["artifacts"].append(atlas)
        self.job["effects"][0]["runtime_artifact_ids"].append("atlas")
        self.job["evidence"] += [self.evidence("temporal", "temporal"), self.evidence("loop", "loop_seam")]
        return atlas

    def test_small_two_frame_atlas_is_not_forced_to_2k_64(self):
        self.add_atlas()
        self.assertTrue(validate_job(self.job, self.root)["claim_verified"])

    def test_mismatched_actual_dimensions_rejected(self):
        self.add_atlas()["dimensions"] = [256, 128]
        self.assertFalse(validate_job(self.job, self.root)["schema_valid"])

    def test_atlas_needs_temporal_and_loop_proof(self):
        self.add_atlas().pop("loop_review_evidence")
        self.assertFalse(validate_job(self.job, self.root)["claim_verified"])

    def test_independent_ai_frames_are_not_a_simulation(self):
        self.add_atlas()["atlas"]["temporal_source"] = "independent_ai_frames"
        self.assertFalse(validate_job(self.job, self.root)["schema_valid"])

    def test_png_stdlib_fallback_checks_chunks(self):
        self.add_atlas()
        with patch.dict(sys.modules, {"PIL": None}):
            self.assertEqual(image_size(self.root / "tiny.png")[0], [128, 64])
            (self.root / "tiny.png").write_bytes(png(128, 64)[:24])
            with self.assertRaises(ValueError):
                image_size(self.root / "tiny.png")

    def test_initializer_keeps_existing_job(self):
        brief = {key: copy.deepcopy(self.job[key]) for key in ("engine", "brief", "effects")}
        brief["effects"][0].update(runtime_artifact_ids=[], engine_entries=[], checks={})
        (self.root / "brief.json").write_text(json.dumps(brief), encoding="utf-8")
        command = [sys.executable, "-B", str(Path(__file__).with_name("new_vfx_job.py")), "--brief", str(self.root / "brief.json"),
                   "--project-root", str(self.root), "--job-id", "new-fixture", "--out", str(self.root / "job.json")]
        first = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(first.returncode, 0, first.stderr)
        content = (self.root / "job.json").read_bytes()
        second = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
        self.assertNotEqual(second.returncode, 0)
        self.assertEqual((self.root / "job.json").read_bytes(), content)

    def test_initializer_preserves_unresolved_lightning_brief(self):
        brief = {"engine": {"name": "unknown", "version": "unknown"},
                 "brief": {"intent": "new ranged lightning", "style": "unapproved proposal", "camera": "top-down, FOV unresolved"},
                 "effects": [{"id": "new-lightning", "intent": "show actual contact direction",
                              "timing": {"release_seconds": None, "duration_seconds": None, "impact_driver": "authority_event"},
                              "runtime_artifact_ids": [], "engine_entries": [], "checks": {}}]}
        brief_path = self.root / "lightning-brief.json"
        brief_path.write_text(json.dumps(brief), encoding="utf-8")
        out = self.root / "lightning-job.json"
        run = subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("new_vfx_job.py")),
                              "--brief", str(brief_path), "--project-root", str(self.root),
                              "--job-id", "unresolved-lightning", "--out", str(out)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stderr)
        created = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(created["effects"][0]["timing"], brief["effects"][0]["timing"])
        self.assertEqual(created["engine"], brief["engine"])
        result = validate_job(created, self.root)
        self.assertTrue(result["schema_valid"], result)
        self.assertFalse(result["ready_for_verified"])


if __name__ == "__main__":
    unittest.main()
