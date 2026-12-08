from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Handler(BaseHTTPRequestHandler):
    server_version = "CareerE2EMock/1.0"

    def do_GET(self) -> None:
        if self.path in {"/healthz", "/v1/models", "/models"}:
            self._json({"object": "list", "data": []})
            return
        self.send_error(404)

    def do_POST(self) -> None:
        if not self.path.endswith("/chat/completions"):
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", "0"))
        if length:
            self.rfile.read(length)
        content = json.dumps(
            {
                "polished_text": (
                    "求职意向：AI 产品经理\n"
                    "项目：经问求职助手\n"
                    "本人负责：需求分析、PRD、交互和测试\n"
                    "结果：完成本地测试，真实用户数据尚未收集"
                ),
                "reply": (
                    "请介绍一段与你本人贡献最相关的真实项目经历，"
                    "并说明哪些结果有证据支持。"
                ),
                "jobs": [],
            },
            ensure_ascii=False,
        )
        self._json(
            {
                "id": "chatcmpl-e2e-mock",
                "object": "chat.completion",
                "model": "glm-4.7-flash",
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": content},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1},
            }
        )

    def _json(self, payload: dict[str, object]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        return


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8090), Handler).serve_forever()
