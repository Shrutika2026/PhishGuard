import unittest

from phishguard.detection import analyze_url


class AnalyzeUrlTests(unittest.TestCase):
    def test_normalizes_domain_without_scheme_and_finds_no_signals(self):
        result = analyze_url("example.com")

        self.assertEqual(result["url"], "https://example.com/")
        self.assertEqual(result["hostname"], "example.com")
        self.assertEqual(result["risk_level"], "safe")
        self.assertEqual(result["score"], 0)

    def test_combines_risk_signals(self):
        result = analyze_url("http://192.0.2.10/login?verify=1")

        self.assertEqual(result["risk_level"], "high-risk")
        self.assertGreaterEqual(result["score"], 50)
        self.assertGreaterEqual(len(result["reasons"]), 3)

    def test_recognizes_shortener_as_suspicious(self):
        result = analyze_url("https://bit.ly/abc123")

        self.assertEqual(result["risk_level"], "suspicious")
        self.assertTrue(any("shortening" in reason for reason in result["reasons"]))

    def test_rejects_unsupported_scheme_and_malformed_port(self):
        for value in ("javascript:alert(1)", "https://example.com:invalid"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                analyze_url(value)

    def test_rejects_whitespace_and_invalid_hostname(self):
        for value in ("https://example .com", "https://-bad.example"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                analyze_url(value)


if __name__ == "__main__":
    unittest.main()
