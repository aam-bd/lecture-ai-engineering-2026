"""第6回宿題の自動テスト（基礎・実装・設定検証、LLM も API キーも使わない）。"""

import json
import sys

from pydantic_ai import Agent
from pydantic_ai.mcp import MCPToolset, StdioTransport
from pydantic_ai.messages import (
    ModelMessage,
    ModelResponse,
    RetryPromptPart,
    TextPart,
    ToolCallPart,
    ToolReturnPart,
)
from pydantic_ai.models.function import AgentInfo, FunctionModel
from pydantic_ai.models.test import TestModel

from app import tools
from app.mcp_agent import MCP_CONFIG, build_mcp_agent, describe_servers, read_config


def _glossary_only_config(tmp_path):
    """設定のうち glossary サーバーだけを使う（外部サーバーは起動しない）。"""
    config = json.loads(MCP_CONFIG.read_text(encoding="utf-8"))
    path = tmp_path / "mcp_servers.json"
    path.write_text(
        json.dumps({"mcpServers": {"glossary": config["mcpServers"]["glossary"]}}),
        encoding="utf-8",
    )
    return path


def _parts(result, kind):
    return [p for m in result.all_messages() for p in m.parts if isinstance(p, kind)]


def _single_tool_model(tool_name: str, args: dict) -> FunctionModel:
    """1回目の応答で指定ツールを呼び、戻り値（またはエラー）を受け取って最終応答を返す偽モデル。"""

    def _fn(messages: list[ModelMessage], _info: AgentInfo) -> ModelResponse:
        has_result = any(
            isinstance(part, (ToolReturnPart, RetryPromptPart))
            for msg in messages
            for part in msg.parts
        )
        if not has_result:
            return ModelResponse(parts=[ToolCallPart(tool_name=tool_name, args=args)])
        last_part = next(
            part
            for msg in reversed(messages)
            for part in reversed(msg.parts)
            if isinstance(part, (ToolReturnPart, RetryPromptPart))
        )
        return ModelResponse(parts=[TextPart(content=f"OBSERVED:{last_part.content}")])

    return FunctionModel(_fn)


def test_basic_get_lecture_summary_exposed_and_returns_summary(tmp_path):
    """基礎: app/mcp_server.py が get_lecture_summary を公開し、第2回の要点が返る。"""
    cfg = _glossary_only_config(tmp_path)
    list_model = TestModel(call_tools=[])
    build_mcp_agent(cfg).run_sync("ツール一覧", model=list_model)
    offered = {t.name for t in list_model.last_model_request_parameters.function_tools}
    assert "glossary_get_lecture_summary" in offered

    result = build_mcp_agent(cfg).run_sync(
        "第2回では何を学びますか？",
        model=_single_tool_model("glossary_get_lecture_summary", {"lecture": 2}),
    )
    returns = _parts(result, ToolReturnPart)
    assert len(returns) == 1
    assert returns[0].tool_name == "glossary_get_lecture_summary"
    assert "LoRA" in str(returns[0].content)


def test_make_quiz_valid_and_out_of_range():
    """実装: make_quiz は有効な回で JSON クイズを返し、範囲外では分かりやすい案内文を返す。"""
    valid = json.loads(tools.make_quiz(2))
    assert valid["lecture"] == 2
    assert "question" in valid and "answer" in valid

    out_of_range = tools.make_quiz(99)
    assert "第99回" in out_of_range
    assert "指定可能な講義回" in out_of_range

    zero_lecture = tools.make_quiz(0)
    assert "第0回" in zero_lecture
    assert "指定可能な講義回" in zero_lecture


def test_implementation_make_quiz_out_of_range_through_mcp(tmp_path):
    """実装: MCP 経由で範囲外の回（99）を渡すと ToolReturnPart としてモデルに届く。"""
    cfg = _glossary_only_config(tmp_path)
    list_model = TestModel(call_tools=[])
    build_mcp_agent(cfg).run_sync("ツール一覧", model=list_model)
    offered = {t.name for t in list_model.last_model_request_parameters.function_tools}
    assert "glossary_make_quiz" in offered

    result = build_mcp_agent(cfg).run_sync(
        "第99回のクイズを作って",
        model=_single_tool_model("glossary_make_quiz", {"lecture": 99}),
    )
    returns = _parts(result, ToolReturnPart)
    errors = _parts(result, RetryPromptPart)
    assert len(returns) == 1
    assert errors == []
    assert "第99回" in str(returns[0].content)
    assert "指定可能な講義回" in str(returns[0].content)
    assert "OBSERVED:第99回" in result.output


def test_mcp_return_vs_raise_propagation(tmp_path):
    """比較: MCP ツールが return した場合（ToolReturnPart）と raise した場合（RetryPromptPart）の伝播差を確認。"""
    server_script = tmp_path / "compare_server.py"
    server_script.write_text(
        """
from mcp.server.mcpserver import MCPServer

server = MCPServer("compare")

@server.tool()
def return_msg(lecture: int) -> str:
    return f"範囲外です: 第{lecture}回はありません"

@server.tool()
def raise_err(lecture: int) -> str:
    raise ValueError(f"第{lecture}回は存在しません")

if __name__ == "__main__":
    server.run()
""".strip(),
        encoding="utf-8",
    )

    transport = StdioTransport(sys.executable, [str(server_script)])
    agent_return = Agent(toolsets=[MCPToolset(transport).prefixed("cmp")])
    res_return = agent_return.run_sync(
        "return比較",
        model=_single_tool_model("cmp_return_msg", {"lecture": 99}),
    )
    assert len(_parts(res_return, ToolReturnPart)) == 1
    assert _parts(res_return, RetryPromptPart) == []

    agent_raise = Agent(toolsets=[MCPToolset(transport).prefixed("cmp")])
    res_raise = agent_raise.run_sync(
        "raise比較",
        model=_single_tool_model("cmp_raise_err", {"lecture": 99}),
    )
    retries = [p for p in _parts(res_raise, RetryPromptPart) if p.tool_name]
    assert len(retries) == 1
    assert retries[0].tool_name == "cmp_raise_err"
    # MCPServer は通常の例外の詳細をマスクし、汎用エラーメッセージのみを RetryPromptPart として返す
    assert "Error executing tool raise_err" in str(retries[0].content)
    assert "第99回は存在しません" not in str(retries[0].content)


def test_exercise_mcp_servers_json_has_all_three_servers():
    """演習 STEP 3-4: app/mcp_servers.json に glossary, fetch, aws が正しく設定されている。"""
    config = read_config(MCP_CONFIG)
    assert set(config.keys()) == {"glossary", "fetch", "aws"}
    assert config["glossary"]["command"] == "uv"
    assert config["fetch"]["command"] == "uvx"
    assert config["aws"]["url"] == "https://knowledge-mcp.global.api.aws"
    lines = describe_servers(MCP_CONFIG)
    assert len(lines) == 3
    assert any("URL に接続" in line for line in lines)
