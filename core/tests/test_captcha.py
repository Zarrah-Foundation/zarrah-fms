from unittest.mock import Mock, patch

import requests
from django.test import SimpleTestCase, override_settings

from core.captcha import verify_contact_captcha

SETTINGS = {
    "CONTACT_CAPTCHA_ENABLED": True,
    "RECAPTCHA_SITE_KEY": "site-key",
    "RECAPTCHA_SECRET_KEY": "secret-key",
    "SITE_URL": "https://zarrah.org",
    "ALLOWED_HOSTS": ["zarrah.org", "www.zarrah.org"],
}


def _response(payload):
    response = Mock()
    response.json.return_value = payload
    response.raise_for_status.return_value = None
    return response


@override_settings(**SETTINGS)
class VerifyContactCaptchaTests(SimpleTestCase):
    def test_success_for_expected_hostname(self):
        with patch(
            "core.captcha.requests.post",
            return_value=_response({"success": True, "hostname": "www.zarrah.org"}),
        ) as post:
            self.assertTrue(verify_contact_captcha("token", "203.0.113.10"))
        payload = post.call_args.kwargs["data"]
        self.assertEqual(payload["response"], "token")
        self.assertEqual(payload["remoteip"], "203.0.113.10")

    def test_rejects_other_hostname(self):
        with patch(
            "core.captcha.requests.post",
            return_value=_response({"success": True, "hostname": "evil.example"}),
        ):
            self.assertFalse(verify_contact_captcha("token"))

    def test_rejects_unsuccessful_and_network_errors(self):
        with patch(
            "core.captcha.requests.post",
            return_value=_response(
                {"success": False, "error-codes": ["invalid-input-response"]}
            ),
        ):
            self.assertFalse(verify_contact_captcha("token"))
        with patch(
            "core.captcha.requests.post", side_effect=requests.Timeout("slow")
        ):
            self.assertFalse(verify_contact_captcha("token"))

    def test_missing_token_never_calls_google(self):
        with patch("core.captcha.requests.post") as post:
            self.assertFalse(verify_contact_captcha(""))
        post.assert_not_called()
