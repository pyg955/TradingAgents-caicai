import ast
from pathlib import Path


def test_chanlun_rawbar_includes_required_czsc_fields():
    source_path = Path(__file__).parents[1] / "tradingagents" / "agents" / "utils" / "agent_utils.py"
    tree = ast.parse(source_path.read_text(encoding="utf-8"))

    rawbar_calls = [
        node for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "RawBar"
    ]

    assert len(rawbar_calls) == 1
    keyword_names = {keyword.arg for keyword in rawbar_calls[0].keywords}
    assert {"id", "freq", "amount"} <= keyword_names
