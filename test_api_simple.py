#!/usr/bin/env python3
"""
简单的API测试脚本
"""
import requests
import json

# 测试健康检查
print("🏥 测试健康检查...")
try:
    response = requests.get("http://localhost:8001/health")
    print(f"状态码: {response.status_code}")
    print(f"响应: {response.text}")
    print()
except Exception as e:
    print(f"❌ 健康检查失败: {e}")
    exit(1)

# 测试代码生成
print("🤖 测试代码生成...")
try:
    data = {
        "requirement": "Create a simple Python calculator",
        "language": "python",
        "style": "standard"
    }
    
    response = requests.post(
        "http://localhost:8001/api/v1/code/generate",
        json=data,
        headers={"Content-Type": "application/json"}
    )
    
    print(f"状态码: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print("✅ 代码生成成功!")
        if "code" in result:
            print(f"代码长度: {len(result['code'])} 字符")
            print("生成的代码预览:")
            print("-" * 50)
            print(result['code'][:200] + "..." if len(result['code']) > 200 else result['code'])
            print("-" * 50)
        if "explanation" in result:
            print(f"说明: {result['explanation']}")
    else:
        print(f"❌ 请求失败: {response.text}")
        
except Exception as e:
    print(f"❌ 代码生成测试失败: {e}")

print("\n🎯 测试完成!")