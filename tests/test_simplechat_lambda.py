"""第7回 simplechat Lambda（simplechat/lambda/index.py）のオフライン単体テスト。"""

import importlib.util
import json
import sys
import types
from pathlib import Path
from types import SimpleNamespace


def _load_lambda_module():
    """boto3 / botocore 未導入環境でも simplechat/lambda/index.py を安全に読み込む。"""
    if "boto3" not in sys.modules:
        boto3_stub = types.ModuleType("boto3")
        boto3_stub.client = lambda *args, **kwargs: None
        sys.modules["boto3"] = boto3_stub

    if "botocore" not in sys.modules:
        botocore_mod = types.ModuleType("botocore")
        config_mod = types.ModuleType("botocore.config")
        exceptions_mod = types.ModuleType("botocore.exceptions")

        class Config:
            def __init__(self, **kwargs):
                self.kwargs = kwargs

        class ClientError(Exception):
            def __init__(self, error_response, operation_name="InvokeModel"):
                super().__init__(str(error_response))
                self.response = error_response
                self.operation_name = operation_name

        config_mod.Config = Config
        exceptions_mod.ClientError = ClientError
        botocore_mod.config = config_mod
        botocore_mod.exceptions = exceptions_mod
        sys.modules["botocore"] = botocore_mod
        sys.modules["botocore.config"] = config_mod
        sys.modules["botocore.exceptions"] = exceptions_mod

    module_path = Path(__file__).resolve().parent.parent / "simplechat" / "lambda" / "index.py"
    spec = importlib.util.spec_from_file_location("simplechat_lambda_index", module_path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_parse_request_valid_and_strips_leading_assistant():
    mod = _load_lambda_module()
    event = {
        "body": json.dumps(
            {
                "message": "こんにちは",
                "conversationHistory": [
                    {"role": "assistant", "content": "先頭のassistantは除外される"},
                    {"role": "user", "content": "前の質問"},
                    {"role": "assistant", "content": "前の回答"},
                ],
            }
        )
    }
    msg, history = mod.parse_request(event)
    assert msg == "こんにちは"
    assert history == [
        {"role": "user", "content": "前の質問"},
        {"role": "assistant", "content": "前の回答"},
    ]


def test_parse_request_rejects_invalid_inputs():
    mod = _load_lambda_module()
    bad_events = [
        {"body": "not json"},
        {"body": json.dumps({"message": "   "})},
        {"body": json.dumps({"message": "a" * (mod.MAX_MESSAGE_CHARS + 1)})},
        {"body": json.dumps({"message": "ok", "conversationHistory": "bad"})},
        {"body": json.dumps({"message": "ok", "conversationHistory": [{"role": "system", "content": "hi"}]})},
    ]
    for ev in bad_events:
        try:
            mod.parse_request(ev)
            raise AssertionError(f"Expected BadRequest for {ev}")
        except mod.BadRequest:
            pass


def test_cannot_use_own_bedrock_detection():
    mod = _load_lambda_module()
    ClientError = sys.modules["botocore.exceptions"].ClientError

    verifying = ClientError({"Error": {"Code": "AccessDeniedException", "Message": "Your account is currently being verified"}})
    zero_quota = ClientError({"Error": {"Code": "ThrottlingException", "Message": "Too many tokens per day"}})
    other_err = ClientError({"Error": {"Code": "ValidationException", "Message": "bad model"}})

    assert mod.cannot_use_own_bedrock(verifying) is True
    assert mod.cannot_use_own_bedrock(zero_quota) is True
    assert mod.cannot_use_own_bedrock(other_err) is False


def test_lambda_handler_success_and_shared_fallback(monkeypatch):
    mod = _load_lambda_module()
    ClientError = sys.modules["botocore.exceptions"].ClientError

    class FakeBody:
        def __init__(self, payload):
            self._payload = payload

        def read(self):
            return json.dumps(self._payload).encode("utf-8")

    class OwnClient:
        def invoke_model(self, **kwargs):
            raise ClientError({"Error": {"Code": "AccessDeniedException", "Message": "Your account is currently being verified"}})

    class SharedClient:
        def invoke_model(self, **kwargs):
            return {
                "body": FakeBody(
                    {
                        "output": {"message": {"content": [{"text": "共有Bedrockからの応答です"}]}},
                        "usage": {"inputTokens": 12, "outputTokens": 8},
                    }
                )
            }

    monkeypatch.setattr(mod, "bedrock_client", OwnClient())
    monkeypatch.setattr(mod, "bedrock_region", "us-east-1")
    monkeypatch.setattr(mod, "SHARED_BEDROCK_ROLE_ARN", "arn:aws:iam::123456789012:role/shared")
    monkeypatch.setattr(mod, "use_shared_bedrock", False)
    monkeypatch.setattr(mod, "get_shared_bedrock_client", lambda: SharedClient())

    ctx = SimpleNamespace(invoked_function_arn="arn:aws:lambda:us-east-1:123456789012:function:simplechat-chat")
    resp = mod.lambda_handler({"body": json.dumps({"message": "Hello", "conversationHistory": []})}, ctx)

    assert resp["statusCode"] == 200
    data = json.loads(resp["body"])
    assert data["success"] is True
    assert data["response"] == "共有Bedrockからの応答です"
    assert len(data["conversationHistory"]) == 2
    assert mod.use_shared_bedrock is True


def test_lambda_handler_bad_request_returns_400():
    mod = _load_lambda_module()
    monkeypatch_client = SimpleNamespace(invoke_model=lambda **kwargs: None)
    mod.bedrock_client = monkeypatch_client
    ctx = SimpleNamespace(invoked_function_arn="arn:aws:lambda:us-east-1:123456789012:function:simplechat-chat")
    resp = mod.lambda_handler({"body": json.dumps({"message": ""})}, ctx)
    assert resp["statusCode"] == 400
    assert json.loads(resp["body"])["success"] is False
