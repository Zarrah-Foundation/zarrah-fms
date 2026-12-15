from unittest.mock import patch

from django.conf import settings
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import translation

from community.models import ContactMessage
from pages.forms import ContactForm

VALID_DATA = {
    "name": "Test Visitor",
    "email": "visitor@example.com",
    "subject": "Hello",
    "message": "Assalamu alaikum, I have a question.",
}

CAPTCHA_ON = {
    "CONTACT_CAPTCHA_ENABLED": True,
    "RECAPTCHA_SITE_KEY": "test-site-key",
    "RECAPTCHA_SECRET_KEY": "test-secret-key",
    "SITE_URL": "https://zarrah.org",
    "ALLOWED_HOSTS": ["zarrah.org", "www.zarrah.org", "testserver"],
}


@override_settings(CONTACT_CAPTCHA_ENABLED=False)
class ContactCaptchaDisabledTests(TestCase):
    def setUp(self):
        self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = "en"

    def test_widget_hidden_and_submission_still_saved(self):
        with translation.override("en"):
            response = self.client.get(reverse("contact"))
        self.assertNotContains(response, "g-recaptcha")

        with patch.object(ContactForm, "send_email", return_value=None):
            response = self.client.post(reverse("contact"), VALID_DATA)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(ContactMessage.objects.count(), 1)


@override_settings(**CAPTCHA_ON)
class ContactCaptchaEnabledTests(TestCase):
    def setUp(self):
        self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = "en"

    def test_widget_rendered_with_site_key(self):
        with translation.override("en"):
            response = self.client.get(reverse("contact"))
        self.assertContains(response, "g-recaptcha")
        self.assertContains(response, 'data-sitekey="test-site-key"')
        self.assertContains(response, "google.com/recaptcha/api.js?hl=en")

    def test_missing_token_refused_and_nothing_saved_or_emailed(self):
        with translation.override("en"), patch.object(
            ContactForm, "send_email", return_value=None
        ) as send_email:
            response = self.client.post(reverse("contact"), VALID_DATA)
        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response, "Please complete the verification and try again."
        )
        self.assertEqual(ContactMessage.objects.count(), 0)
        send_email.assert_not_called()

    def test_invalid_token_refused(self):
        data = {**VALID_DATA, "g-recaptcha-response": "bad-token"}
        with patch("pages.views.verify_contact_captcha", return_value=False), patch.object(
            ContactForm, "send_email", return_value=None
        ) as send_email:
            response = self.client.post(reverse("contact"), data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 0)
        send_email.assert_not_called()

    def test_valid_token_saved_and_emailed(self):
        data = {**VALID_DATA, "g-recaptcha-response": "good-token"}
        with patch(
            "pages.views.verify_contact_captcha", return_value=True
        ) as verify, patch.object(
            ContactForm, "send_email", return_value=None
        ) as send_email:
            response = self.client.post(reverse("contact"), data)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(ContactMessage.objects.count(), 1)
        verify.assert_called_once()
        self.assertEqual(verify.call_args.args[0], "good-token")
        send_email.assert_called_once()


@override_settings(
    CONTACT_CAPTCHA_ENABLED=True, RECAPTCHA_SITE_KEY="", RECAPTCHA_SECRET_KEY=""
)
class ContactCaptchaMisconfiguredTests(TestCase):
    def setUp(self):
        self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = "en"

    def test_enabled_without_keys_fails_closed(self):
        with translation.override("en"):
            response = self.client.get(reverse("contact"))
        self.assertNotContains(response, "g-recaptcha")
        self.assertContains(response, "Verification is currently unavailable.")

        data = {**VALID_DATA, "g-recaptcha-response": "anything"}
        with patch.object(ContactForm, "send_email", return_value=None) as send_email:
            response = self.client.post(reverse("contact"), data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 0)
        send_email.assert_not_called()
