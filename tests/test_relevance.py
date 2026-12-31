"""Regression checks using the project's document index and retrieval models."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import qa
from eval_utils import nows


class RelevanceTests(unittest.TestCase):
    def test_unsupported_questions_trigger_low_confidence_warning(self):
        for question in (
            "අද කොළඹ කාලගුණය කොහොමද?",
            "loke thiyena usama kanda mokakda",
            "asdfghjkl",
        ):
            with self.subTest(question=question):
                answer = qa.ask(question)
                self.assertTrue(answer["not_sure"])

    def test_empty_and_non_alpha_queries_return_no_results(self):
        for question in ("123456", "???"):
            with self.subTest(question=question):
                answer = qa.ask(question)
                self.assertTrue(answer["not_sure"])
                self.assertEqual(answer["passage"], "")
                self.assertEqual(answer["results"], [])
        self.assertFalse(qa.ask("")["not_sure"])

    def test_supported_questions_keep_their_sources(self):
        for question, doc in (
            ("විශ්වවිද්‍යාල ශිෂ්‍යාධාර ගෙවීම අත්හිටුවන්න පුළුවන් හේතු මොනවාද?", "A09"),
            ("passport ekata apply karanne kohomada", "A01"),
            ("ird eke wadi wisthara ahanna katha karanna thiyena hotline number eka mokakda", "A17"),
        ):
            with self.subTest(question=question):
                answer = qa.ask(question)
                self.assertTrue(answer["passage"])
                self.assertEqual(answer["results"][0]["doc"], doc)
                self.assertEqual(len(answer["results"]), 3)

    def test_paraphrased_questions_are_not_hidden(self):
        # Colloquial mixed-language and paraphrased queries must still surface
        # the right document instead of returning an empty "No matches".
        for question, doc in (
            ("අනුරාධපුරයේ මිනිස්සුන්ගේ ප්‍රධාන income source එක මොකක්ද?", "D11"),
            ("අපි අලුතින් හදපු දෙයක් හෝ ලියපු ගීතයක් වෙන කෙනෙක් copy කරන එකෙන් protect වෙන්නේ මොන නීතියෙන්ද?", "D06"),
            ("ඔන්ලයින් නැතුව TIN එකක් ගන්න තනි පුද්ගලයෙක් පාවිච්චි කරන්න ඕනේ පෝරමය මොකක්ද?", "A17"),
            ("EPF ප්‍රතිලාභ මුදල රුපියල් ලක්ෂ 50 ට වඩා වැඩි නම් ඒක සාමාජිකයාට ගෙවන්නේ කොහොමද?", "A16"),
        ):
            with self.subTest(question=question):
                answer = qa.ask(question)
                self.assertTrue(answer["passage"])
                self.assertEqual(answer["results"][0]["doc"], doc)

    def test_mixed_language_preserves_the_question(self):
        for question in ("passport එකට apply කරන්නේ කොහොමද?", "පාස්පෝට් එකට ඇප්ලයි කරන්නේ කොහොමද?"):
            with self.subTest(question=question):
                answer = qa.ask(question)
                self.assertEqual(answer["understood_as"], "විදේශ ගමන් බලපත්‍රය එකට අයදුම් කරන්නේ කොහොමද?")
                self.assertEqual(answer["results"][0]["doc"], "A01")
        self.assertEqual(qa.to_sinhala("EPF අංකය 123"), "EPF අංකය 123")
        self.assertEqual(qa.to_sinhala("15% tax"), "15% බදු")

    def test_singlish_converts_corpus_place_names_before_latin_fallback(self):
        self.assertEqual(qa.to_sinhala("sigiriya kiyana nama"), "සීගිරිය කියන නම")
        self.assertEqual(qa.to_sinhala("sinharaja"), "සිංහරාජ")
        self.assertEqual(qa.to_sinhala("anuradhapura"), "අනුරාධපුර")
        self.assertEqual(qa.to_sinhala("EPF TIN NIC"), "EPF TIN NIC")

    def test_singlish_vocabulary(self):
        self.assertEqual(qa.to_sinhala("consumer kiyala kiyanne kaatada"), "පාරිභෝගිකයා කියලා කියන්නේ කාටද")
        self.assertEqual(qa.to_sinhala("labour law"), "කම්කරු නීතිය")

    def test_full_name_and_year_share_a_highlight_and_source(self):
        answer = qa.ask("පාසල් සිසුන්ට නොමිලේ පෙළපොත් ලබා දෙන වැඩපිළිවෙළ ආරම්භ කළේ කාගේ මූලිකත්වයෙන්ද?")
        self.assertIn("1980 දී ජේ. ආර්. ජයවර්ධන මහතාගේ මුලිකත්වයෙන් ආරම්භ විය", answer["passage"])
        self.assertTrue(any(r["doc"] == "D03" and r["page"] == 2 and answer["passage"] in r["text"]
                            for r in answer["results"]))

    def test_greetings_bypass_search(self):
        answer = qa.ask("ආයුබෝවන්!")
        self.assertTrue(answer["reply"])
        self.assertEqual(answer["results"], [])


if __name__ == "__main__":
    unittest.main()
