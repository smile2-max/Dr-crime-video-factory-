import unittest

from scripts.generate_approved_scripts import (
    get_approved_claims,
    safe_name,
)


def make_source(
    status="confirmed",
    approved=True,
    inspected=True,
    decision="approved",
    qualification="",
):
    return {
        "title": "Test source",
        "url": "https://example.com/test",
        "human_review": {
            "claim": "A test claim",
            "exact_passage": "A supporting test passage",
            "speaker_or_origin": "Test source",
            "evidence_status": status,
            "source_inspected": inspected,
            "qualification": qualification,
            "reviewer_decision": decision,
            "approved_for_script": approved,
        },
    }


class TestApprovedScripts(unittest.TestCase):

    def test_confirmed_claim_is_accepted(self):
        data = {"sources": [make_source()]}
        claims, rejected = get_approved_claims(data)

        self.assertEqual(len(claims), 1)
        self.assertEqual(claims[0]["status"], "confirmed")
        self.assertEqual(rejected, 0)

    def test_qualified_allegation_is_accepted(self):
        source = make_source(
            status="allegation",
            qualification="Police alleged this; it is not proven."
        )
        claims, _ = get_approved_claims({"sources": [source]})

        self.assertEqual(len(claims), 1)

    def test_qualified_disputed_claim_is_accepted(self):
        source = make_source(
            status="disputed",
            qualification="This account is contested."
        )
        claims, _ = get_approved_claims({"sources": [source]})

        self.assertEqual(len(claims), 1)

    def test_unverified_claim_is_rejected(self):
        source = make_source(status="unverified")

        with self.assertRaisesRegex(ValueError, "unverified"):
            get_approved_claims({"sources": [source]})

    def test_unqualified_allegation_is_rejected(self):
        source = make_source(status="allegation")

        with self.assertRaisesRegex(ValueError, "qualification"):
            get_approved_claims({"sources": [source]})

    def test_unqualified_disputed_claim_is_rejected(self):
        source = make_source(status="disputed")

        with self.assertRaisesRegex(ValueError, "qualification"):
            get_approved_claims({"sources": [source]})

    def test_uninspected_source_is_rejected(self):
        source = make_source(inspected=False)

        with self.assertRaisesRegex(ValueError, "inspected"):
            get_approved_claims({"sources": [source]})

    def test_unapproved_record_is_skipped(self):
        source = make_source(approved=False)

        with self.assertRaisesRegex(ValueError, "No eligible"):
            get_approved_claims({"sources": [source]})

    def test_wrong_reviewer_decision_is_rejected(self):
        source = make_source(decision="rejected")

        with self.assertRaisesRegex(ValueError, "decision"):
            get_approved_claims({"sources": [source]})

    def test_invalid_source_url_is_rejected(self):
        source = make_source()
        source["url"] = "not-a-url"

        with self.assertRaisesRegex(ValueError, "URL"):
            get_approved_claims({"sources": [source]})

    def test_safe_filename(self):
        self.assertEqual(
            safe_name("Madeleine McCann"),
            "Madeleine_McCann"
        )


if __name__ == "__main__":
    unittest.main()
