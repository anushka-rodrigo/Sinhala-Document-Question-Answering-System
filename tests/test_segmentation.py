"""Sentence and chunk boundary checks that do not load the retrieval models."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from segmentation import split_pieces, split_sentences


class SegmentationTests(unittest.TestCase):
    def test_initials_and_abbreviations_keep_the_following_word(self):
        sentences = [
            "ජේ. ආර්. ජයවර්ධන මහතා පැමිණියේය.",
            "අ.පො.ස. විභාගය අද පැවැත්වේ.",
            "ගාස්තුව රු. 125.50 කි.",
            "Did Dr. J. R. Silva attend?",
            "Yes!",
        ]
        self.assertEqual(split_sentences("\n".join(sentences)), sentences)

    def test_short_sinhala_endings_are_real_boundaries(self):
        sentences = ["එය අවශ්‍ය වේ.", "එය අවසන් විය.", "හරි ද?", "හරි!"]
        self.assertEqual(split_sentences(" ".join(sentences)), sentences)

    def test_name_at_piece_boundary_moves_with_its_sentence(self):
        first = "පළමු වාක්‍යය මෙතැනින් අවසන් වේ."
        second = "ජේ. ආර්. ජයවර්ධන මහතා පැමිණියේය."
        parts = list(split_pieces(first + " " + second, len(first + " ජේ. ආර්.")))
        self.assertEqual(parts[0], first)
        self.assertTrue(parts[1].endswith(second))

    def test_long_text_falls_back_to_whole_words_and_keeps_initials(self):
        text = "1980 දී ජේ. ආර්. ජයවර්ධන මහතාගේ මුලිකත්වයෙන් ආරම්භ විය"
        parts = list(split_pieces(text, len("1980 දී ජේ.")))
        self.assertGreater(len(parts), 1)
        self.assertEqual(" ".join(parts), text)
        self.assertTrue(any("ජේ. ආර්. ජයවර්ධන" in p for p in parts))
        self.assertEqual(list(split_pieces("විශ්වවිද්‍යාලය", 5)), ["විශ්වවිද්‍යාලය"])

    def test_long_sentence_breaks_before_the_word_that_would_overflow(self):
        text = "පළමු වචනය දෙවන වචනය"
        self.assertEqual(list(split_pieces(text, len("පළමු වචනය දෙ"))),
                         ["පළමු වචනය", "දෙවන වචනය"])

    def test_small_overrun_preserves_the_whole_sentence(self):
        text = "මෙම වැඩසටහන ආරම්භ කළේ 1980 දී ය."
        self.assertEqual(list(split_pieces(text, len(text) - 2)), [text])

    def test_empty_document_has_no_pieces(self):
        self.assertEqual(list(split_pieces(" \n ", 700)), [])
