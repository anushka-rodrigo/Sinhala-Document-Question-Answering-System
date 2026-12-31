"""Rendering checks for app/app.py output states."""
import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

APP_PATH = Path(__file__).resolve().parents[1] / "app" / "app.py"
WARNING_TEXT = "The documents may not contain this answer. Please verify the excerpts below against their original sources."


class _DummyWidget:
    def __init__(self, *args, **kwargs):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def __call__(self, *args, **kwargs):
        return self

    def __getattr__(self, name):
        return _DummyWidget()


def _load_app():
    fake_qa = types.ModuleType("qa")
    fake_qa.ask = lambda q, context=None: {}
    fake_gradio = types.ModuleType("gradio")
    fake_gradio.update = lambda **kw: kw
    fake_gradio.themes = types.SimpleNamespace(Base=object)
    fake_gradio.__getattr__ = lambda name: _DummyWidget
    spec = importlib.util.spec_from_file_location("sindocqa_app_under_test", APP_PATH)
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {"qa": fake_qa, "gradio": fake_gradio}):
        spec.loader.exec_module(module)
    return module


class RenderOutputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = _load_app()
        cls.sample_result = {
            "doc": "A01",
            "title": "Passport Guide",
            "source": "https://example.com/a01",
            "page": None,
            "text": "Sample excerpt text from document.",
        }

    def test_low_confidence_with_results_hides_best_passage(self):
        markup, has_passage = self.app.render_output({
            "reply": None,
            "not_sure": True,
            "passage": "Should not be highlighted as best passage.",
            "results": [self.sample_result],
        })
        self.assertFalse(has_passage)
        self.assertIn(WARNING_TEXT, markup)
        self.assertNotIn("sd-passage-card", markup)
        self.assertNotIn("Best passage", markup)
        self.assertIn("Closest related excerpts", markup)
        self.assertNotIn("Top results", markup)
        self.assertIn("Sample excerpt text from document.", markup)

    def test_confident_result_keeps_best_passage_and_top_results(self):
        markup, has_passage = self.app.render_output({
            "reply": None,
            "not_sure": False,
            "passage": "Highlighted answer passage.",
            "results": [self.sample_result],
        })
        self.assertTrue(has_passage)
        self.assertNotIn(WARNING_TEXT, markup)
        self.assertIn("sd-passage-card", markup)
        self.assertIn("Best passage", markup)
        self.assertIn("Highlighted answer passage.", markup)
        self.assertIn("Top results", markup)
        self.assertNotIn("Closest related excerpts", markup)

    def test_low_confidence_without_results_shows_no_matches(self):
        markup, has_passage = self.app.render_output({
            "reply": None,
            "not_sure": True,
            "passage": "",
            "results": [],
        })
        self.assertFalse(has_passage)
        self.assertIn("No matches", markup)
        self.assertNotIn("sd-passage-card", markup)
        self.assertNotIn("Closest related excerpts", markup)


if __name__ == "__main__":
    unittest.main()
