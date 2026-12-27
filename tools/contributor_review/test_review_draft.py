"""Small synthetic controls for the optional editorial checker."""

import unittest

from review_draft import identity, review


class DraftTests(unittest.TestCase):
    def setUp(self):
        self.url = "https://example.org/guide?edition=A"
        self.packet = {
            "bit": {
                "title": "What happens to an old attachment?",
                "link": self.url,
                "text": "A revised online estimate does not replace the emailed copy.",
            },
            "source": {
                "url": self.url,
                "http": 200,
                "text": "The online estimate changes. The emailed copy stays the same.",
                "anchors": ["online estimate", "emailed copy"],
            },
            "decision": "Does the customer need a new PDF?",
            "counterexample": "Only the appointment time changed.",
        }

    def test_useful_non_numeric_rule(self):
        result = review(self.packet)
        self.assertEqual(result["review"], [])
        self.assertEqual(result["next"], "independent_source_review")

    def test_page_returned_without_evidence(self):
        for body in [
            "", "Page not found", "Whoops, we couldn't find that.",
            "Sorry, we're unable to complete your request",
        ]:
            self.packet["source"]["text"] = body
            self.assertIn("check_placeholder_response", review(self.packet)["review"])

        # Test an error in the title while the body still contains generic text.
        self.packet["source"]["title"] = "Whoops, we couldn\u2019t find that."
        self.packet["source"]["text"] = "Choose a category or go to the homepage."
        self.assertIn("check_placeholder_response", review(self.packet)["review"])

    def test_check_anchor_and_number(self):
        self.packet["source"]["text"] = "A calendar with one open slot."
        self.packet["bit"]["text"] += " Changes cost $37."
        self.assertEqual(
            review(self.packet)["review"],
            ["locate_supporting_passage", "review_numbers_in_context"],
        )

    def test_preserve_document_id(self):
        self.assertNotEqual(identity(self.url), identity(self.url[:-1] + "B"))
        self.assertNotEqual(identity(self.url), identity(self.url.replace("guide", "Guide")))
        self.assertEqual(identity(self.url), identity(self.url + "&utm_medium=feed#p2"))

    def test_prior_state_changes_next_step(self):
        outcomes = {
            "shown": "compare_existing_claim",
            "waiting": "resolve_earlier_attempt",
            "unknown": "resolve_earlier_attempt",
            "refused": "read_original_refusal",
        }
        for state, issue in outcomes.items():
            self.packet["prior"] = [{"state": state, "link": self.url + "#summary"}]
            self.assertEqual(review(self.packet)["review"], [issue])

    def test_failure_is_not_no_evidence(self):
        self.packet["source"]["http"] = 503
        self.assertEqual(review(self.packet)["review"], ["source_unavailable"])

    def test_one_number_is_not_a_unit_check(self):
        self.packet["bit"]["text"] = "The fee is $10 per office."
        self.packet["source"]["text"] += " The fee is $10 per member."
        # A real limitation. The same digits do not establish the correct unit.
        self.assertEqual(review(self.packet)["next"], "independent_source_review")


if __name__ == "__main__":
    unittest.main()
