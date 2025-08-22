"""
基于官方文档(https://www.volcengine.com/docs/82379/1494384) 的豆包原生 API 演示。

用法示例：
1) 非流式：
   python doubao_native_demo.py --model ep-xxxxxxxxxxxx --question "用三点概括 LangChain 的价值"

2) 流式：
   python doubao_native_demo.py --model ep-xxxxxxxxxxxx --question "写一首七言绝句，题为春来" --stream

注意：大多数情况下，这里的 --model 需要 Ark 控制台创建的 Endpoint ID（以 ep- 开头）。
仅填 doubao-xxx 等原始模型名通常会 404（无发布/权限）。
API Key 可用环境变量 OPENAI_API_KEY 指定，或通过 --api-key 传入。
"""

import argparse
import json
import os
import sys
from typing import Optional

import requests


BASE_URL = "https://ark.cn-beijing.volces.com/api/v3/chat/completions"


def call_non_stream(api_key: str, model: str, question: str) -> None:
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "你是一个有帮助的中文助手。"},
            {"role": "user", "content": question},
        ],
        "stream": False,
    }
    resp = requests.post(
        BASE_URL,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        json=payload,
        timeout=120,
    )
    try:
        resp.raise_for_status()
    except Exception:
        print(f"调用失败：HTTP {resp.status_code}: {resp.text}", file=sys.stderr)
        raise

    data = resp.json()
    content = data["choices"][0]["message"]["content"]
    print("\n【非流式输出】\n" + (content or ""))


def call_stream(api_key: str, model: str, question: str) -> None:
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "你是一个有帮助的中文助手。"},
            {"role": "user", "content": question},
        ],
        "stream": True,
    }
    with requests.post(
        BASE_URL,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        json=payload,
        stream=True,
        timeout=300,
    ) as r:
        try:
            r.raise_for_status()
        except Exception:
            body = None
            try:
                body = r.text
            except Exception:
                pass
            print(f"调用失败：HTTP {r.status_code}: {body}", file=sys.stderr)
            raise

        print("\n【流式输出】")
        for line in r.iter_lines(decode_unicode=True):
            if not line:
                continue
            if not line.startswith("data: "):
                continue
            payload = line[6:]
            if payload == "[DONE]":
                break
            try:
                obj = json.loads(payload)
                delta = obj["choices"][0]["delta"].get("content", "")
                if delta:
                    print(delta, end="", flush=True)
            except Exception:
                # 忽略非 JSON 行
                pass
        print()


def parse_args(argv: Optional[list] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Doubao 原生 API Demo")
    parser.add_argument("--model", required=True, help="Ark Endpoint ID（推荐，ep-...）或可用模型名")
    parser.add_argument("--question", required=True, help="要询问模型的问题")
    parser.add_argument("--stream", action="store_true", help="使用流式返回(SSE)")
    parser.add_argument("--api-key", help="可选：直接传入 API Key；不传则读 OPENAI_API_KEY")
    return parser.parse_args(argv)


def main() -> int:
    args = parse_args()
    api_key = args.api_key or os.getenv("OPENAI_API_KEY") or "2c2e0793-4bfd-4d8d-8909-8e87558fc8c3"

    try:
        if args.stream:
            call_stream(api_key=api_key, model=args.model, question=args.question)
        else:
            call_non_stream(api_key=api_key, model=args.model, question=args.question)
    except Exception:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())



