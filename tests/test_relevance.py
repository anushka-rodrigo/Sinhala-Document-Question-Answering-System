"""Integration checks using the project's document index and retrieval models."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import qa


class RelevanceTests(unittest.TestCase):
    def test_unsupported_questions_have_no_excerpts(self):
        with patch.object(qa, "best_passage") as select_passage:
            for question in (
                "අද කොළඹ කාලගුණය කොහොමද?",
                "loke thiyena usama kanda mokakda",
                "asdfghjkl",
                "123456",
            ):
                with self.subTest(question=question):
                    answer = qa.ask(question)
                    self.assertTrue(answer["not_sure"])
                    self.assertEqual(answer["passage"], "")
                    self.assertEqual(answer["results"], [])
            select_passage.assert_not_called()

    def test_supported_questions_keep_their_sources(self):
        for question, doc in (
            ("විශ්වවිද්‍යාල ශිෂ්‍යාධාර ගෙවීම අත්හිටුවන්න පුළුවන් හේතු මොනවාද?", "A09"),
            ("passport ekata apply karanne kohomada", "A01"),
            ("ird eke wadi wisthara ahanna katha karanna thiyena hotline number eka mokakda", "A17"),
        ):
            with self.subTest(question=question):
                answer = qa.ask(question)
                self.assertFalse(answer["not_sure"])
                self.assertTrue(answer["passage"])
                self.assertEqual(answer["results"][0]["doc"], doc)

    def test_high_rerank_score_alone_is_insufficient(self):
        with patch.object(qa, "rerank", return_value=[(0, 10.0)]):
            self.assertEqual(qa.search("අඟහරු ග්‍රහයාගේ වර්ණය කුමක්ද?"), [])

    def test_greetings_bypass_search(self):
        with patch.object(qa, "_search") as search:
            self.assertTrue(qa.ask("ආයුබෝවන්!")["reply"])
            search.assert_not_called()
