"""
LangChain 调用豆包(Volcengine Ark) OpenAI 兼容接口的完整示例。

运行方式：
1) 临时环境变量(安全)：
   Windows PowerShell:
       $env:OPENAI_API_KEY="2c2e0793-4bfd-4d8d-8909-8e87558fc8c3"

   然后：
       python doubao_langchain_demo.py --model ep-xxxxxxxxxxxx

2) 直接在代码里写入(仅演示，不推荐生产)：
       python doubao_langchain_demo.py --model ep-xxxxxxxxxxxx --use-inline-key

提示：ep-xxxxxxxxxxxx 为你在火山引擎 Ark 平台创建的豆包 Endpoint ID。
"""

import argparse
import os
import sys
from typing import Optional

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate


BASE_URL = "https://ark.cn-beijing.volces.com/api/v3"


def build_llm(api_key: str, model: str, temperature: float = 0.7) -> ChatOpenAI:
    """构建 ChatOpenAI 实例，指向豆包(OpenAI兼容)接口。"""
    return ChatOpenAI(
        api_key=api_key,
        base_url=BASE_URL,
        model=model,
        temperature=temperature,
    )


def run_once(llm: ChatOpenAI) -> None:
    """执行一次性调用与一次流式示例。"""
    prompt = ChatPromptTemplate.from_messages([
        ("system", "你是一个有用的中文助手。"),
        ("human", "{question}"),
    ])

    chain = prompt | llm

    # 一次性调用
    resp = chain.invoke({"question": "用三点概括一下 LangChain 的核心价值。"})
    print("\n【一次性输出】\n" + (resp.content or ""))

    # 流式输出
    print("\n【流式输出】")
    for chunk in llm.stream(
        prompt.format_messages(question="写一首四句七言绝句，题为“春来”。")
    ):
        if chunk.content:
            print(chunk.content, end="", flush=True)
    print("\n")


def parse_args(argv: Optional[list] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="LangChain + 豆包 Demo")
    parser.add_argument(
        "--model",
        required=True,
        help="豆包 Ark Endpoint ID，例如 ep-xxxxxxxxxxxx",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=0.7,
        help="采样温度，默认 0.7",
    )
    parser.add_argument(
        "--use-inline-key",
        action="store_true",
        help="演示用：直接使用内联 API Key，仅在本地临时测试使用。",
    )
    return parser.parse_args(argv)


def main() -> int:
    args = parse_args()

    if args.use_inline_key:
        api_key = "2c2e0793-4bfd-4d8d-8909-8e87558fc8c3"
    else:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            print(
                "未检测到 OPENAI_API_KEY 环境变量。可使用 --use-inline-key 仅作演示，"
                "或先设置环境变量：$env:OPENAI_API_KEY=\"your-key\"",
                file=sys.stderr,
            )
            return 2

    llm = build_llm(api_key=api_key, model=args.model, temperature=args.temperature)
    try:
        run_once(llm)
    except Exception as exc:
        print(f"调用失败：{exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())



