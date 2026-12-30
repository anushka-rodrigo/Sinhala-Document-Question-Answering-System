"""Integration checks using the project's document index and retrieval models."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import qa
from eval_utils import nows
from evidence import location_row, required_details, supports_details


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

    def test_related_topic_without_requested_detail(self):
        for question in (
            "ICC එකේ වර්තමාන කාන්තා ක්‍රිකට් කමිටුවේ සභාපතිනිය කවුද?",
            "වොලිබෝල් තරගයකදී ලිබරෝ (Libero) ක්‍රීඩකයාට අදාළ විශේෂ නීති මොනවාද?",
            "1998 ragging act eke 18 weni waganthiye mokakda kiyanne",
            "mahapola warikaya ganna sisyayek bank account eka open karanna one mona bankuweda",
        ):
            with self.subTest(question=question):
                answer = qa.ask(question)
                self.assertTrue(answer["not_sure"])
                self.assertEqual(answer["results"], [])
                self.assertEqual(answer["passage"], "")

    def test_section_must_be_a_section_number(self):
        details = list(required_details("7 වැනි වගන්තියේ සඳහන් වන්නේ කුමක්ද?"))
        self.assertTrue(supports_details(details, "7(1) වගන්තිය යටතේ"))
        self.assertFalse(supports_details(details, "17 වගන්තිය යටතේ වසර 7 ක්"))

    def test_mixed_language_preserves_the_question(self):
        for question in ("passport එකට apply කරන්නේ කොහොමද?", "පාස්පෝට් එකට ඇප්ලයි කරන්නේ කොහොමද?"):
            with self.subTest(question=question):
                answer = qa.ask(question)
                self.assertEqual(answer["understood_as"], "විදේශ ගමන් බලපත්‍රය එකට අයදුම් කරන්නේ කොහොමද?")
                self.assertEqual(answer["results"][0]["doc"], "A01")
        self.assertEqual(qa.to_sinhala("EPF අංකය 123"), "EPF අංකය 123")

    def test_singlish_vocabulary(self):
        self.assertEqual(qa.to_sinhala("consumer kiyala kiyanne kaatada"), "පාරිභෝගිකයා කියලා කියන්නේ කාටද")
        self.assertEqual(qa.to_sinhala("labour law"), "කම්කරු නීතිය")
        self.assertEqual(qa.to_sinhala("robert knox"), "රොබට් නොක්ස්")

    def test_full_name_and_year_share_a_highlight_and_source(self):
        answer = qa.ask("පාසල් සිසුන්ට නොමිලේ පෙළපොත් ලබා දෙන වැඩපිළිවෙළ ආරම්භ කළේ කාගේ මූලිකත්වයෙන්ද?")
        self.assertIn("1980 දී ජේ. ආර්. ජයවර්ධන මහතාගේ මුලිකත්වයෙන් ආරම්භ විය", answer["passage"])
        self.assertTrue(any(r["doc"] == "D03" and r["page"] == 2 and answer["passage"] in r["text"]
                            for r in answer["results"]))

    def test_answer_is_in_the_highlighted_passage(self):
        for question, doc, evidence in (
            ("online epf balance eka check karanna website eken download karaganna one form eka mokakda",
             "A16", "WR-1"),
            ("සබරගමුව විශ්වවිද්‍යාලය පිහිටලා තියෙන්නේ කොහේද?", "D07", "බෙලිහුල්ඔය"),
            ("Dark reaction එක නැත්නම් කැල්වින් චක්‍රය සිදුවෙන්නේ කොහේද?", "D08", "පංජර"),
            ("බාල බඩුවක් ගත්තම CAA එකට complaint එකක් දාන්න පුළුවන් කාලසීමාව කොච්චරද?", "D04", "මාස 03"),
            ("2018 webometrics shrenigatha kirime palaweni sthanaya gaththa vishwavidyalaya mokakda",
             "D07", "පේරාදෙණිය 1 1 2018"),
        ):
            with self.subTest(question=question):
                answer = qa.ask(question)
                self.assertFalse(answer["not_sure"])
                self.assertIn(nows(evidence), nows(answer["passage"]))
                self.assertTrue(any(r["doc"] == doc and answer["passage"] in r["text"]
                                    for r in answer["results"]))

    def test_webometrics_answer_selects_one_row_by_year_and_place(self):
        template = "{} webometrics shrenigatha kirime {} sthanaya gaththa vishwavidyalaya mokakda"
        for year, place, name in (
            (2018, "palaweni", "පේරාදෙණිය"),
            (2018, "deweni", "කොළඹ"),
            (2016, "palaweni", "කොළඹ"),
        ):
            with self.subTest(year=year, place=place):
                out = qa.ask(template.format(year, place))
                self.assertEqual(out["answer"], name + " විශ්වවිද්‍යාලය")
                self.assertEqual(out["ranking"]["year"], year)
                self.assertEqual(len(out["results"]), 1)
                self.assertEqual(out["results"][0]["page"], 4)
                self.assertEqual(out["passage"], out["results"][0]["text"])
                self.assertTrue(out["passage"].startswith(name + " "))
                self.assertLess(len(out["passage"]), 80)
        self.assertTrue(qa.ask(template.format(2025, "palaweni"))["not_sure"])

    def test_directory_row_does_not_answer_other_questions(self):
        table = "සබරගමුව විශ්වවිද්‍යාලය බෙලිහුල්ඔය රත්නපුරය සබරගමුව 1991 රුහුණු විශ්වවිද්‍යාලය"
        self.assertFalse(location_row("වයඹ විශ්වවිද්‍යාලය කොහෙද?", table))
        self.assertFalse(location_row("සබරගමුව විශ්වවිද්‍යාලයේ නේවාසිකාගාරය කොහෙද?", table))

    def test_greetings_bypass_search(self):
        with patch.object(qa, "_search") as search:
            self.assertTrue(qa.ask("ආයුබෝවන්!")["reply"])
            search.assert_not_called()

    def test_english_ordinals_and_percentages_are_preserved(self):
        self.assertEqual(qa.to_sinhala("15% tax"), "15% බදු")
        first = qa.ask("2018 webometrics 1st place")
        self.assertFalse(first["not_sure"])
        self.assertEqual(first["answer"], "පේරාදෙණිය විශ්වවිද්‍යාලය")
        second = qa.ask("2018 webometrics 2nd place university")
        self.assertFalse(second["not_sure"])
        self.assertEqual(second["answer"], "කොළඹ විශ්වවිද්‍යාලය")
        world = qa.ask("2018 webometrics world 1st place")
        self.assertTrue(world["not_sure"])
        self.assertTrue(qa.ask("???")["not_sure"])
        self.assertFalse(qa.ask("")["not_sure"])
