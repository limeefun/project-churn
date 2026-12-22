"""Offline regression tests for auth status (issue #10)."""

import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from click.testing import CliRunner

from churn_cli import config
from churn_cli.main import cli


class AuthStatusTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self._start_patch(patch.object(config, "CONFIG_DIR", base))
        self._start_patch(patch.object(config, "CONFIG_FILE", base / "config.json"))
        self._start_patch(patch.dict(os.environ, {
            "GEMINI_API_KEY": "",
            "GROQ_API_KEY": "",
            "OPENAI_API_KEY": "",
            "GITHUB_TOKEN": "",
        }))

    def _start_patch(self, patcher):
        patcher.start()
        self.addCleanup(patcher.stop)

    def status(self):
        result = CliRunner().invoke(cli, ["auth", "status"])
        self.assertEqual(result.exit_code, 0, result.output)
        return result.output

    def test_environment_only(self):
        os.environ.update(GEMINI_API_KEY="synthetic-env-gem-1234",
                          OPENAI_API_KEY="synthetic-env-open-5678",
                          GITHUB_TOKEN="synthetic-env-gh-9012")
        output = self.status()
        self.assertIn(f"Gemini   : {config.mask_key(os.environ['GEMINI_API_KEY'])} (environment) (active)", output)
        self.assertIn("Openai", output)
        self.assertIn("5678 (environment)", output)
        self.assertIn("9012 (environment)", output)
        self.assertNotIn("synthetic-env", output)
        self.assertIn("Groq     : (not set)", output)

    def test_config_only_and_empty_environment(self):
        config.set_api_key("groq", "synthetic-config-1234")
        config.set_github_token("synthetic-config-gh-5678")
        config.set_active_provider("groq")
        output = self.status()
        self.assertIn("1234 (config) (active)", output)
        self.assertIn("5678 (config)", output)
        self.assertNotIn("synthetic-config", output)

    def test_environment_overrides_config(self):
        config.set_api_key("openai", "synthetic-stored-1111")
        config.set_github_token("synthetic-stored-2222")
        os.environ.update(OPENAI_API_KEY="synthetic-env-3333",
                          GITHUB_TOKEN="synthetic-env-4444")
        output = self.status()
        self.assertIn("3333 (environment)", output)
        self.assertIn("4444 (environment)", output)
        self.assertNotIn("1111", output)
        self.assertNotIn("2222", output)
        self.assertNotIn("synthetic", output)
        self.assertEqual(config.get_api_key("openai"), "synthetic-env-3333")
        self.assertEqual(config.get_github_token(), "synthetic-env-4444")

    def test_unset_and_short_values(self):
        output = self.status()
        self.assertEqual(output.count("(not set)"), 4)
        self.assertNotIn("(environment)", output)
        self.assertNotIn("(config)", output)
        os.environ["GEMINI_API_KEY"] = "ab!"
        output = self.status()
        self.assertIn("*** (environment)", output)
        self.assertNotIn("ab!", output)


if __name__ == "__main__":
    unittest.main()
