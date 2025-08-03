#!/usr/bin/env python3
"""
超简单的AI代码生成服务器 - 直接启动版本
"""
import json
import os
from dotenv import load_dotenv
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse

# 加载环境变量
load_dotenv()

class SimpleCodeGenHandler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        """处理CORS预检请求"""
        self.send_response(200)
        self._set_cors_headers()
        self.end_headers()
    
    def do_GET(self):
        """处理GET请求"""
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self._set_cors_headers()
        self.end_headers()
        
        if self.path == '/':
            response = {
                "message": "🤖 AI Code Generator - Simple Server",
                "status": "running",
                "port": 8001,
                "endpoints": {
                    "health": "/health",
                    "generate": "POST /api/v1/code/generate"
                }
            }
        elif self.path == '/health':
            response = {"status": "healthy", "server": "simple"}
        else:
            response = {"error": "Not found"}
        
        self.wfile.write(json.dumps(response, ensure_ascii=False).encode('utf-8'))
    
    def do_POST(self):
        """处理POST请求"""
        if self.path == '/api/v1/code/generate':
            try:
                # 读取请求数据
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                request_data = json.loads(post_data.decode('utf-8'))
                
                requirement = request_data.get('requirement', '')
                language = request_data.get('language', 'python')
                
                if not requirement:
                    self._send_error(400, "Requirement is required")
                    return
                
                # 生成代码
                result = self._generate_code(requirement, language)
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self._set_cors_headers()
                self.end_headers()
                
                self.wfile.write(json.dumps(result, ensure_ascii=False).encode('utf-8'))
                
            except Exception as e:
                self._send_error(500, f"Server error: {str(e)}")
        else:
            self._send_error(404, "Not found")
    
    def _set_cors_headers(self):
        """设置CORS头部"""
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
    
    def _send_error(self, code, message):
        """发送错误响应"""
        self.send_response(code)
        self.send_header('Content-type', 'application/json')
        self._set_cors_headers()
        self.end_headers()
        
        error = {"error": message}
        self.wfile.write(json.dumps(error).encode('utf-8'))
    
    def _generate_code(self, requirement, language):
        """生成代码"""
        try:
            # 调试信息
            import sys
            python_path = sys.executable
            # print(f"DEBUG: Python path: {python_path}")
            
            import anthropic
            # print(f"DEBUG: Anthropic imported from: {anthropic.__file__}")
            
            api_key = os.getenv('ANTHROPIC_API_KEY')
            if not api_key:
                return {"error": "❌ ANTHROPIC_API_KEY not configured in .env file"}
            
            client = anthropic.Anthropic(api_key=api_key)
            
            # 使用新版API调用方式 (anthropic 0.60.0)
            prompt = f"Generate {language} code for the following requirement:\n{requirement}\n\nPlease provide clean, working code with a brief explanation.\n\nFormat your response as:\nCODE:\n[your code here]\n\nEXPLANATION:\n[brief explanation here]"
            
            response = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            response_text = response.content[0].text
            
            # 解析响应
            if "CODE:" in response_text and "EXPLANATION:" in response_text:
                parts = response_text.split("EXPLANATION:")
                code = parts[0].replace("CODE:", "").strip()
                explanation = parts[1].strip()
            else:
                code = response_text
                explanation = "Code generated successfully"
            
            return {
                "code": code,
                "explanation": explanation,
                "language": language,
                "server": "simple-python-server"
            }
            
        except ImportError:
            return {"error": "❌ Anthropic library not installed. Run: pip install anthropic"}
        except Exception as e:
            return {"error": f"❌ Generation failed: {str(e)}"}
    
    def log_message(self, format, *args):
        """自定义日志格式"""
        print(f"[{self.date_time_string()}] {format % args}")

def main():
    """启动服务器"""
    port = 8001
    server_address = ('', port)
    
    print(f"🚀 Starting AI Code Generator Simple Server...")
    print(f"📡 Server: http://localhost:{port}")
    print(f"🏥 Health: http://localhost:{port}/health")
    print(f"🤖 API: POST http://localhost:{port}/api/v1/code/generate")
    print(f"⚠️  Make sure ANTHROPIC_API_KEY is set in .env file")
    print(f"🛑 Press Ctrl+C to stop")
    print("-" * 50)
    
    httpd = HTTPServer(server_address, SimpleCodeGenHandler)
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
    finally:
        httpd.server_close()

if __name__ == "__main__":
    main()