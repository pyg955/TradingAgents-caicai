import unittest
from unittest.mock import patch

from tradingagents.graph.trading_graph import create_llm_by_provider


class MgtvLlmParameterTests(unittest.TestCase):
    def test_mgtv_compatible_llm_omits_temperature(self):
        with patch("tradingagents.graph.trading_graph.create_llm_client") as factory:
            create_llm_by_provider(
                provider="custom_openai",
                model="g-5.5",
                backend_url="https://aigc-llm.mgtv.com/v1",
                temperature=0.7,
                max_tokens=4000,
                timeout=180,
                api_key="test-key",
                omit_temperature=True,
            )

        kwargs = factory.call_args.kwargs
        self.assertEqual(kwargs["max_tokens"], 4000)
        self.assertNotIn("temperature", kwargs)


if __name__ == "__main__":
    unittest.main()
