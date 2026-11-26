"""No real annual cache: strict two-audit admission with deliberately small fixtures."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from zhouyi.features.ziwei_annual_access import AnnualAccess, DIMENSIONS, META, SCHEMA, NOTICE


class AnnualAccessTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.row = dict(k="1956-02-29-0-male", y=1956, m=2, d=29, h=0, g="male",
                        c={d: "合成准入验证段落" for d in DIMENSIONS})
        self.entry = dict(year=1956, source_dataset_version="v4.0-13d", source_engine_commit="c25dd495",
                          source_sha256="a" * 64, brightness_audit_version="rules-1",
                          copyright_audit_version="rights-1", completed=True,
                          internal_preview_status="approved_internal_preview", commercial_approved=False,
                          source="https://example.test/fixed-release", license="source-license")
        self.shard = {"schema": SCHEMA, **{k: self.entry[k] for k in META}, "charts": {self.row["k"]: {}}}
        for dim in DIMENSIONS:
            loc = dict(k=self.row["k"], dimension=dim, number=1,
                       text_sha256=hashlib.sha256(self.row["c"][dim].encode()).hexdigest())
            self.shard["charts"][self.row["k"]][dim] = [{
                "brightness": {**loc, "class": "D", "route": "candidate", "audit_version": "rules-1"},
                "copyright": {**loc, "status": "internal_preview_unreviewed", "reasons": [],
                              "evidence_sources": ["fixed-course-corpus-hash"], "audit_version": "rights-1"}}]

    def save(self, name, value):
        raw = json.dumps(value, ensure_ascii=False).encode()
        (self.root / name).write_bytes(raw)
        return {"path": name, "sha256": hashlib.sha256(raw).hexdigest()}

    def store(self, edit_review=None):
        for kind in ("brightness", "copyright"):
            review = {k: self.entry[k] for k in META}
            review.update(kind=kind, completed=True)
            if edit_review:
                edit_review(kind, review)
            ref = self.save(kind + ".json", review)
            self.entry[kind + "_audit"] = ref
            self.entry[kind + "_audit_sha256"] = ref["sha256"]
        self.entry.update(shards={"first": self.save("shard.json", self.shard)}, index={self.row["k"]: "first"})
        ref = self.save("registry.json", {"schema": SCHEMA, "years": {"1956": self.entry}})
        return AnnualAccess(self.root, "registry.json", ref["sha256"])

    def assert_held(self, result):
        self.assertFalse(any(d["paragraphs"] for d in result["dimensions"].values()))
        self.assertNotIn("合成准入验证段落", json.dumps(result, ensure_ascii=False))
        self.assertFalse(result["commercial_approved"])

    def test_d_candidate_and_rights_clear_is_internal_only(self):
        result = self.store().filter_row(self.row)
        self.assertEqual(result["status"], "audited_internal_preview")
        self.assertEqual(result["notice"], NOTICE)
        for d in result["dimensions"].values():
            self.assertEqual(len(d["paragraphs"]), 1)
            self.assertTrue(d["paragraphs"][0]["internal_preview_eligible"])
            self.assertFalse(d["paragraphs"][0]["commercial_approved"])

    def test_brightness_a_b_c_unknown_and_non_candidate_held(self):
        original = copy.deepcopy(self.shard)
        for level, route in [("A", "candidate"), ("B", "candidate"), ("C", "candidate"),
                             ("unknown", "candidate"), ("D", "research")]:
            with self.subTest(level=level, route=route):
                self.shard = copy.deepcopy(original)
                for values in self.shard["charts"][self.row["k"]].values():
                    values[0]["brightness"].update({"class": level, "route": route})
                self.assert_held(self.store().filter_row(self.row))

    def test_every_copyright_risk_held(self):
        for status in ("course_quarantine", "course_fingerprint", "course_section", "rights_review",
                       "classic_edition_review", "quotation_review", "unknown"):
            with self.subTest(status=status):
                for values in self.shard["charts"][self.row["k"]].values():
                    values[0]["copyright"]["status"] = status
                self.assert_held(self.store().filter_row(self.row))

    def test_no_registry_or_no_digest_fails_closed(self):
        self.assert_held(AnnualAccess(self.root, "missing.json", "a" * 64).filter_row(self.row))
        self.store()
        self.assert_held(AnnualAccess(self.root, "registry.json", "").filter_row(self.row))

    def test_changed_shard_hash_fails_closed(self):
        store = self.store()
        (self.root / "shard.json").write_text("{}")
        self.assert_held(store.filter_row(self.row))

    def test_either_audit_version_or_completion_mismatch_held(self):
        def mismatch(kind, review):
            if kind == "copyright":
                review["brightness_audit_version"] = "another-version"
        self.assert_held(self.store(mismatch).filter_row(self.row))
        self.assert_held(self.store(lambda _, r: r.update(completed=False)).filter_row(self.row))

    def test_exact_four_part_locator_on_both_audits(self):
        original = copy.deepcopy(self.shard)
        for kind in ("brightness", "copyright"):
            for field, wrong in (("k", "1956-02-29-1-male"), ("dimension", "not_a_dimension"),
                                 ("number", 2), ("text_sha256", "b" * 64), ("audit_version", "stale")):
                with self.subTest(kind=kind, field=field):
                    self.shard = copy.deepcopy(original)
                    for values in self.shard["charts"][self.row["k"]].values():
                        values[0][kind][field] = wrong
                    self.assert_held(self.store().filter_row(self.row))

    def test_source_edition_and_review_metadata_required(self):
        for field, wrong in (("license", ""), ("source_dataset_version", "v3"),
                             ("source_engine_commit", "0e39b5c"), ("completed", False),
                             ("commercial_approved", True), ("internal_preview_status", "pending")):
            with self.subTest(field=field):
                saved = self.entry[field]
                self.entry[field] = wrong
                self.assert_held(self.store().filter_row(self.row))
                self.entry[field] = saved

    def test_invalid_birth_and_missing_year_never_borrow_other_year(self):
        store = self.store()
        wrong = copy.deepcopy(self.row)
        wrong["k"] = "1956-02-28-0-male"
        self.assert_held(store.filter_row(wrong))
        wrong.update(y=1957, m=1, d=1, k="1957-01-01-0-male")
        self.assert_held(store.filter_row(wrong))

    def test_path_escape_is_not_read(self):
        self.assert_held(AnnualAccess(self.root, "../registry.json", "a" * 64).filter_row(self.row))


if __name__ == "__main__":
    unittest.main()
