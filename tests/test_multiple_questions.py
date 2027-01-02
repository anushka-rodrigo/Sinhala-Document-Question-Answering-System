"""Regression checks for independent questions in the same search."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import qa
from questions import split_questions


class QuestionSplittingTests(unittest.TestCase):
    def test_two_topics_share_the_same_request(self):
        for joiner in (" saha ", " සහ ", " හා ", " and ", " & "):
            self.assertEqual(
                split_questions(f"EPF{joiner}TIN ganna kohomada?"),
                ["EPF ganna kohomada?", "TIN ganna kohomada?"],
            )
        self.assertEqual(
            split_questions("EPF, TIN saha NIC ganna kohomada"),
            ["EPF ganna kohomada", "TIN ganna kohomada", "NIC ganna kohomada"],
        )
        self.assertEqual(
            split_questions("passport saha NIC ekata apply karanne kohomada?"),
            ["passport ekata apply karanne kohomada?", "NIC ekata apply karanne kohomada?"],
        )
        self.assertEqual(
            split_questions("EPF සහ TIN මොනවාද?"),
            ["EPF මොනවාද?", "TIN මොනවාද?"],
        )

    def test_independent_clauses_keep_their_own_wording(self):
        first = "passport ekata apply karanne kohomada"
        second = "TIN අංකයක් ලබා ගන්නේ කොහොමද?"
        for separator in (" saha ", " සහ ", "; ", "\n", ", "):
            self.assertEqual(split_questions(first + separator + second), [first, second])

    def test_related_terms_are_not_separate_questions(self):
        for question in (
            "EPF සහ TIN අතර වෙනස මොකක්ද?",
            "EPF saha TIN athara wenasa mokakda",
            "අද කොළඹ කාලගුණය කොහොමද, වැස්සක් එයිද?",
            "වොලිබෝල් court එකේ දිග සහ පළල මීටර් කීයද?",
            "මහපොළ සහ ශිෂ්‍යාධාර ගෙවීම් සම්බන්ධීකරණය කිරීමට පත් කරන කමිටුවේ ප්‍රධානියා කවුද?",
            "ලංකාවේ ප්‍රථම විශ්වවිද්‍යාලය ආරම්භ කළේ කවදාද සහ එහි නම මොකක්ද?",
            "වයස සහ ආදායම් සීමාව මොනවාද?",
            "වයස සහ ආදායම් සීමාව කුමක්ද?",
            "වයස සහ ආදායම් සීමාව පිළිබඳ විස්තර මොනවාද?",
            "පිරිමි සහ කාන්තා දැලේ උස මොනවාද?",
            "ප්‍රධාන වගාවන් සහ ජීවනෝපායන් මොනවාද?",
            "සාමාන්‍ය සහ එක් දින ගාස්තු මොනවාද?",
            "EPF සහ ETF දායක මුදල් මොනවාද?",
            "age and income limit monawada?",
            "name and address mokakda?",
        ):
            with self.subTest(question=question):
                self.assertEqual(split_questions(question), [question])


class MultipleAnswerTests(unittest.TestCase):
    def test_application_topics_have_separate_sources(self):
        for question in (
            "EPF saha TIN ganna one karana mulika thorathuru monawada",
            "EPF සහ TIN ලබා ගැනීමට අවශ්‍ය ලියකියවිලි මොනවාද?",
        ):
            with self.subTest(question=question):
                answer = qa.ask(question)
                self.assertFalse(answer["not_sure"])
                self.assertFalse(answer["partial"])
                self.assertEqual([r["doc"] for r in answer["results"]], ["A15", "A17"])
                self.assertEqual(len(answer["parts"]), 2)
                for part, source in zip(answer["parts"], answer["results"]):
                    self.assertTrue(part["passage"])
                    self.assertIn(part["passage"], source["text"])
                    self.assertIn(part["passage"], answer["passage"])
                    self.assertIn(source, part["results"])

    def test_missing_part_does_not_hide_a_supported_answer(self):
        answer = qa.ask("අද කොළඹ කාලගුණය කොහොමද? passport ekata apply karanne kohomada?")
        self.assertTrue(answer["partial"])
        self.assertFalse(answer["not_sure"])
        missing, found = answer["parts"]
        self.assertTrue(missing["not_sure"])
        self.assertEqual(found["results"][0]["doc"], "A01")
        self.assertEqual(answer["passage"], found["passage"])

    def test_all_missing(self):
        answer = qa.ask("අද කොළඹ කාලගුණය කොහොමද? loke thiyena usama kanda mokakda?")
        self.assertTrue(answer["not_sure"])
        self.assertFalse(answer["partial"])
        self.assertEqual(answer["results"], [])
        self.assertEqual(answer["passage"], "")

    def test_unresolved_followup_parts_are_not_counted_as_answered(self):
        mixed = qa.ask("passport eka ganna kohomada? ඒකට ගාස්තුව කීයද?")
        self.assertFalse(mixed["not_sure"])
        self.assertTrue(mixed["partial"])
        self.assertEqual(mixed["parts"][1]["not_sure"], True)

        both_unresolved = qa.ask("ඒකට ගාස්තුව කීයද? ඒකේ උස කීයද?")
        self.assertTrue(both_unresolved["not_sure"])
        self.assertFalse(both_unresolved["partial"])
        self.assertEqual(both_unresolved["results"], [])
        self.assertEqual(both_unresolved["passage"], "")
