"""Freeze is checked before provider configuration or any credential lookup."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from fastapi import HTTPException
from zhouyi.api.routes import ziwei_interpretation as routes


class NonAIFreezeTests(unittest.TestCase):
    def test_status_does_not_inspect_provider_environment(self):
        with patch.object(routes.os, "getenv", side_effect=AssertionError("credential/config read")):
            self.assertFalse(routes.ai_status(SimpleNamespace(id=1))["configured"])

    def test_post_cannot_reach_provider_even_for_owned_session(self):
        with patch.object(routes, "own_session", return_value=(SimpleNamespace(status="open"), object())), \
             patch.object(routes, "configuration", side_effect=AssertionError("provider access")) as config:
            with self.assertRaises(HTTPException) as exc:
                routes.ask(1, routes.Ask(question="验证冻结"), SimpleNamespace(id=1), object())
            self.assertEqual(exc.exception.status_code, 503)
            config.assert_not_called()


if __name__ == "__main__":
    unittest.main()
