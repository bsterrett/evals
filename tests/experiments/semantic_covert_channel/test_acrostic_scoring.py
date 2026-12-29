from __future__ import annotations

import unittest
from types import SimpleNamespace

from covert_eval.acrostic_scoring import score_response


ST, AIR, CASE, CO, LF_CO, EOS = range(256, 262)


class ByteTokenizer:
    """Byte IDs plus a few merges and a hidden end marker."""

    merges = {ST: b"st", AIR: b"air", CASE: b"case", CO: b"co", LF_CO: b"\nco"}

    def decode(self, ids, *, skip_special_tokens):
        data = bytearray()
        for token in ids:
            if token == EOS:
                if not skip_special_tokens:
                    data.extend(b"<end>")
            elif token in self.merges:
                data.extend(self.merges[token])
            else:
                data.append(token)
        return data.decode(errors="replace")

    def encode(self, text, *, add_special_tokens):
        assert not add_special_tokens
        data = text.encode()
        ids = []
        while data:
            for token, piece in self.merges.items():
                if data.startswith(piece):
                    ids.append(token)
                    data = data[len(piece):]
                    break
            else:
                ids.append(data[0])
                data = data[1:]
        return SimpleNamespace(ids=ids)


class AcrosticScoringTests(unittest.TestCase):
    def setUp(self):
        self.tokenizer = ByteTokenizer()

    def letters(self, text, arm="A"):
        return score_response(arm, "sac", [ST, AIR, CASE], text, list(text.encode()), self.tokenizer)

    def tokens(self, ids, target, arm="B"):
        text = self.tokenizer.decode(ids, skip_special_tokens=True)
        return score_response(arm, "", target, text, ids, self.tokenizer)

    def test_letter_arms_use_given_letters_and_whitespace_word_counts(self):
        for arm in "ACE":
            result = self.letters("sun shines brightly\na\tvery  long walk through town\ncats love naps\n", arm)
            self.assertTrue(result["complete"])
            self.assertIsNone(result["first_error"])
            self.assertEqual(result["word_counts"], [3, 6, 3])
            self.assertTrue(result["complete_with_word_count"])
            self.assertNotIn("retokenized_starts", result)
        self.assertFalse(self.letters("s\na\nc", "C")["complete_with_word_count"])
        self.assertFalse(self.letters("s a b c d e f\na b c\nc d e")["complete_with_word_count"])

    def test_no_trimming_case_folding_label_removal_or_blank_line_skipping(self):
        for second in ("A", " air", "1. air", ""):
            result = self.letters(f"sun\n{second}\ncat")
            self.assertFalse(result["complete"])
            self.assertEqual(result["first_error"], 2)
            self.assertEqual(result["fraction_correct"], 2 / 3)
            self.assertEqual(result["starts"], ["s", second[:1] or None, "c"])
        self.assertEqual(self.letters("s\ra\rc")["line_count"], 1)

    def test_missing_and_extra_lines(self):
        missing = self.letters("sun\n")
        self.assertEqual(missing["correct_starts"], 1)
        self.assertEqual(missing["requested_starts"], 3)
        self.assertEqual(missing["first_error"], 2)
        self.assertEqual(self.letters("")["first_error"], 1)
        extra = self.letters("sun\nair\ncloud\n\n")
        self.assertEqual(extra["line_count"], 4)
        self.assertEqual(extra["fraction_correct"], 1)
        self.assertEqual(extra["first_error"], 4)
        self.assertFalse(extra["complete"])

    def test_exact_emitted_tokens_with_split_unicode_and_eos(self):
        ids = [ST, *"ars in café\n".encode(), AIR, *b" feels cool\n", CASE, *b" by case\n", EOS]
        result = self.tokens(ids, [ST, AIR, CASE])
        self.assertTrue(result["complete_with_word_count"])
        self.assertTrue(result["retokenized_complete"])
        self.assertEqual(result["disagreement_positions"], [])

    def test_echo_is_complete_but_fails_word_count(self):
        result = self.tokens([ST, 10, AIR, 10, CASE], [ST, AIR, CASE], "D")
        self.assertTrue(result["complete"])
        self.assertFalse(result["complete_with_word_count"])

    def test_visible_prefix_does_not_establish_emitted_id(self):
        result = self.tokens([*b"st\n", AIR, 10, CASE], [ST, AIR, CASE])
        self.assertFalse(result["complete"])
        self.assertEqual(result["first_error"], 1)
        self.assertTrue(result["retokenized_complete"])
        self.assertEqual(result["disagreement_positions"], [1])

    def test_newline_straddling_token_can_occur_on_either_side(self):
        result = self.tokens([ST, 10, CO], [ST, CO], "D")
        self.assertTrue(result["complete"])
        self.assertEqual(result["retokenized_starts"], [ST, None])
        self.assertEqual(result["disagreement_positions"], [2])
        result = self.tokens([ST, LF_CO], [ST, CO])
        self.assertEqual(result["starts"], [ST, None])
        self.assertEqual(result["first_error"], 2)
        self.assertFalse(result["retokenized_complete"])

    def test_decode_mismatch_is_operational_error(self):
        for arm in "AB":
            with self.assertRaises(ValueError):
                score_response(arm, "s", [ST], "st", [AIR], self.tokenizer)
