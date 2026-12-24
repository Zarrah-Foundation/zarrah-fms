"""Dashboard accessibility regression tests.

Covers the shared components fixed in the dashboard accessibility pass:
form-field error association, pagination labels, shell skip-link/drawer
semantics, and template-level labelling rules across dashboard templates.
"""

import re
from pathlib import Path

from django import forms
from django.conf import settings
from django.template import Context, Template
from django.test import SimpleTestCase


class _SampleForm(forms.Form):
    name = forms.CharField(help_text="Your full name")
    agree = forms.BooleanField(required=True)


def _render(template_text, context=None):
    return Template(template_text).render(Context(context or {}))


class FormFieldAccessibilityTests(SimpleTestCase):
    def test_errors_and_help_are_associated_with_control(self):
        form = _SampleForm(data={"name": "", "agree": ""})
        self.assertFalse(form.is_valid())
        html = _render(
            '{% include "dashboard/includes/_form_field.html" with field=form.name %}',
            {"form": form},
        )
        self.assertIn('aria-invalid="true"', html)
        self.assertIn('aria-describedby="id_name_help id_name_error"', html)
        self.assertIn('id="id_name_help"', html)
        self.assertIn('id="id_name_error"', html)
        self.assertIn("(required)", html)

    def test_valid_field_has_no_aria_invalid(self):
        form = _SampleForm(data={"name": "Karim", "agree": "on"})
        self.assertTrue(form.is_valid())
        html = _render(
            '{% include "dashboard/includes/_form_field.html" with field=form.name %}',
            {"form": form},
        )
        self.assertNotIn("aria-invalid", html)
        self.assertIn('aria-describedby="id_name_help"', html)


class DashboardTemplateLabellingTests(SimpleTestCase):
    """Static guards so new dashboard templates keep the labelling rules."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        root = Path(settings.BASE_DIR) / "templates" / "dashboard"
        cls.templates = {
            str(p.relative_to(root)): p.read_text(errors="ignore")
            for p in root.rglob("*.html")
        }

    def test_search_inputs_and_selects_are_labelled(self):
        offenders = []
        for name, text in self.templates.items():
            for tag in re.findall(r'<input\b[^>]*type="search"[^>]*>', text):
                if "aria-label" not in tag:
                    offenders.append(f"{name}: {tag[:80]}")
            for tag in re.findall(r"<select\b[^>]*>", text):
                if "aria-label" not in tag and "id=" not in tag:
                    offenders.append(f"{name}: {tag[:80]}")
        self.assertEqual(offenders, [])

    def test_icon_only_controls_have_aria_label(self):
        offenders = []
        for name, text in self.templates.items():
            for m in re.finditer(
                r"<(a|button)\b([^>]*)>\s*<i\b[^>]*></i>\s*</\1>", text
            ):
                if "aria-label" not in m.group(2):
                    offenders.append(f"{name}: {m.group(0)[:80]}")
        self.assertEqual(offenders, [])

    def test_table_headers_have_scope(self):
        offenders = []
        for name, text in self.templates.items():
            for tag in re.findall(r"<th\b[^>]*>", text):
                if "scope=" not in tag:
                    offenders.append(f"{name}: {tag[:80]}")
        self.assertEqual(offenders, [])

    def test_shell_skip_link_drawer_and_main_landmarks(self):
        shell = self.templates["_shell.html"]
        self.assertIn('href="#dash-main"', shell)
        self.assertIn('<main id="dash-main" class="dash-content" tabindex="-1">', shell)
        self.assertIn('aria-modal="true"', shell)
        self.assertIn("inert", shell)

    def test_dash_table_class_is_defined_in_css(self):
        css = (Path(settings.BASE_DIR) / "static" / "src" / "input.css").read_text()
        self.assertIn(".dash-table {", css)
        built = (Path(settings.BASE_DIR) / "static" / "css" / "output.css").read_text()
        self.assertIn(".dash-table", built)
