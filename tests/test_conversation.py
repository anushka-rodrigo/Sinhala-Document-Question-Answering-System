"""Session context for Sinhala and Singlish follow-up questions."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import qa
from conversation import answer_context, followup_detail


class ConversationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.passport = qa.ask("passport eka ganna kohomada")["context"]

    def test_followups_keep_the_topic_across_languages(self):
        self.assertEqual(self.passport["doc"], "A01")
        context = self.passport
        for question, evidence in (
            ("ඒකට ගාස්තුව කීයද?", "සාමාන්‍ය පදනම"),
            ("ekata fee eka keeyada?", "ගාස්තුව"),
            ("ඒකට අවශ්‍ය ලියකියවිලි මොනවාද?", "අයදුම් පත්‍රය"),
            ("eke valid period eka mokakda", "වලංගු"),
        ):
            with self.subTest(question=question):
                out = qa.ask(question, context=context)
                self.assertIn("ගමන් බලපත්‍රය", out["resolved_question"])
                self.assertIn(evidence, out["passage"])
                self.assertEqual({r["doc"] for r in out["results"]}, {"A01"})
                context = out["context"]

    def test_sessions_and_topic_switch(self):
        second = qa.ask("සීගිරිය පිළිබඳ වැදගත් තොරතුරු මොනවාද?", context=self.passport)
        self.assertNotIn("resolved_question", second)
        self.assertEqual(second["context"]["doc"], "D02")
        height = qa.ask("ඒකේ උස කීයද?", context=second["context"])
        self.assertIn("180", height["passage"])
        self.assertTrue(qa.ask("ඒකේ උස කීයද?", context=self.passport)["not_sure"])
        self.assertEqual(qa.ask("thanks", context=self.passport)["context"], self.passport)
        self.assertIsNone(qa.ask("අද කොළඹ කාලගුණය කොහොමද?", context=self.passport)["context"])

    def test_no_context_asks_for_a_subject(self):
        out = qa.ask("ඒකට ගාස්තුව කීයද?")
        self.assertTrue(out["not_sure"])
        self.assertTrue(out["reply"])
        self.assertEqual(out["results"], [])
        self.assertIsNone(out["context"])

    def test_source_follows_the_passage_and_ambiguity_clears_context(self):
        answer = {"passage": "chosen", "results": [
            {"doc": "D01", "title": "other", "text": "unrelated"},
            {"doc": "A17", "title": "registration (TIN)", "text": "chosen answer"},
        ]}
        self.assertEqual(answer_context("TIN ganna kohomada", answer), {"topic": "TIN", "doc": "A17"})
        self.assertIsNone(answer_context("EPF saha TIN ganna kohomada", answer))
        self.assertIsNone(followup_detail("passport ekata apply karanne kohomada"))
