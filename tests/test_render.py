"""Tests for the CV generator. Stdlib unittest only — no third-party deps.

Run from the repo root:
    python3 -m unittest discover -s tests -v
"""
import json
import re
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import render  # noqa: E402


def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


class BuildHelpers(unittest.TestCase):
    def test_contacts_joins_with_separator(self):
        html = render.build_contacts(
            [
                {"label": "a@x.com", "href": "mailto:a@x.com"},
                {"label": "site", "href": "https://site"},
            ]
        )
        self.assertIn('<a href="mailto:a@x.com">a@x.com</a>', html)
        self.assertIn('<a href="https://site">site</a>', html)
        self.assertIn("sep", html)  # separator between the two

    def test_skills_renders_group_and_items(self):
        html = render.build_skills([{"group": "Backend", "items": "Go, Rust"}])
        self.assertIn("<strong>Backend:</strong>", html)
        self.assertIn("Go, Rust", html)

    def test_experience_renders_role_date_ctx_bullets(self):
        html = render.build_experience(
            [
                {
                    "role": "Dev — Co",
                    "date": "2020 – 2022",
                    "ctx": "context",
                    "bullets": ["did <strong>x</strong>", "did y"],
                }
            ]
        )
        self.assertIn("Dev — Co", html)
        self.assertIn("2020 – 2022", html)
        self.assertIn("context", html)
        self.assertIn("<li>did <strong>x</strong></li>", html)
        self.assertIn("<li>did y</li>", html)

    def test_experience_handles_missing_bullets(self):
        html = render.build_experience(
            [{"role": "R", "date": "D", "ctx": "C"}]
        )
        self.assertIn("<ul>", html)


class RenderHtml(unittest.TestCase):
    def setUp(self):
        self.template = (ROOT / "template.html").read_text(encoding="utf-8")

    def _render(self, data):
        return render.render_html(data, self.template)

    def test_no_unresolved_tokens(self):
        for name in ("cv.example.json", "examples/cv.designer.json"):
            with self.subTest(data=name):
                html = self._render(load(name))
                leftover = re.findall(r"\{\{\w+\}\}", html)
                self.assertEqual(leftover, [], f"unresolved tokens: {leftover}")

    def test_data_values_present(self):
        data = load("cv.example.json")
        html = self._render(data)
        self.assertIn(data["name"], html)
        self.assertIn(data["title"], html)
        self.assertIn(data["languages"], html)

    def test_example_data_is_placeholder_only(self):
        # the shipped example must use placeholder contacts, never a real address
        data = load("cv.example.json")
        for contact in data["contacts"]:
            href = contact["href"].lower()
            if href.startswith("mailto:"):
                self.assertTrue(
                    href.endswith("@example.com"),
                    f"example email must be a placeholder: {href}",
                )


@unittest.skipUnless(
    shutil.which("chrome")
    or Path(render.DEFAULT_CHROME).exists(),
    "Chrome not available — skipping PDF smoke test",
)
class RenderPdfSmoke(unittest.TestCase):
    def test_pdf_is_valid(self):
        import tempfile

        data = load("cv.example.json")
        template = (ROOT / "template.html").read_text(encoding="utf-8")
        html = render.render_html(data, template)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "cv.pdf"
            render.render_pdf(html, out, render.DEFAULT_CHROME)
            self.assertTrue(out.exists())
            self.assertGreater(out.stat().st_size, 10_000)
            self.assertTrue(out.read_bytes().startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main()
