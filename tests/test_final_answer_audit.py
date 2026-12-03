"""Regression for the post-freeze archive extractor."""
import json
import unittest

from benchmark.audit_final_answers import extract_final_answer
from benchmark.run import final_message


def message(phase, text, status="completed"):
    return dict(type="message", phase=phase, status=status,
                content=[dict(type="output_text", text=text)])


class FinalAnswerAuditTests(unittest.TestCase):
    def test_progress_commentary_is_not_final_json(self):
        answer = dict(estimate=1, lower=0.2, upper=1.8, method="Paired t", interpretation="Positive mean.")
        final = message("final_answer", json.dumps(answer))
        response = dict(status="completed", output=[
            message("commentary", "I will check the pairing."),
            dict(type="code_interpreter_call"),
            message("commentary", "All pairs were complete."),
            final,
        ])
        self.assertIsNone(final_message(response))
        self.assertEqual(extract_final_answer(response), answer)
        self.assertEqual(extract_final_answer(dict(response, output=[final])), answer)

    def test_does_not_rescue_incomplete_or_bad_final_answers(self):
        final = message("final_answer", '{"estimate":1}')
        progress = message("commentary", '{"estimate":99}')
        for response in (
            dict(status="incomplete", output=[final]),
            dict(status="completed", output=[progress]),
            dict(status="completed", output=[final, final]),
            dict(status="completed", output=[message("final_answer", "bad JSON")]),
            dict(status="completed", output=[message("final_answer", "{}", "incomplete")]),
        ):
            with self.subTest(response=response):
                self.assertIsNone(extract_final_answer(response))
