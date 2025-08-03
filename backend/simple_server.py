#!/usr/bin/env python3
"""
超简单的AI代码生成服务器 - 直接启动版本
"""
import json
import os
import subprocess
import tempfile
import sys
import io
import contextlib
import ast
import re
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
                    "generate": "POST /api/v1/code/generate",
                    "execute": "POST /api/v1/code/execute"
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
        
        elif self.path == '/api/v1/code/execute':
            try:
                # 读取请求数据
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                request_data = json.loads(post_data.decode('utf-8'))
                
                code = request_data.get('code', '')
                language = request_data.get('language', 'python')
                
                if not code:
                    self._send_error(400, "Code is required")
                    return
                
                # 执行代码
                result = self._execute_code(code, language)
                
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
    
    def _execute_code(self, code, language):
        """执行代码并返回结果"""
        try:
            if language == 'python':
                return self._execute_python_code(code)
            elif language == 'javascript':
                return self._execute_javascript_code(code)
            else:
                return {
                    "output": f"暂不支持 {language} 语言的代码执行。\n支持的语言：Python, JavaScript",
                    "language": language,
                    "server": "simple-python-server"
                }
        except Exception as e:
            return {"error": f"❌ 执行失败: {str(e)}"}
    
    def _clean_and_fix_python_code(self, code):
        """智能清理和修复Python代码"""
        try:
            # 第1步：去除Markdown格式
            code = re.sub(r'```python\s*\n?', '', code)
            code = re.sub(r'```\s*$', '', code)
            code = re.sub(r'^```.*\n', '', code, flags=re.MULTILINE)
            
            # 第2步：清理多余的空行和缩进
            lines = code.split('\n')
            cleaned_lines = []
            for line in lines:
                stripped = line.strip()
                if stripped:  # 只保留非空行
                    cleaned_lines.append(stripped)
            
            # 第3步：智能缩进修复
            if cleaned_lines:
                # 检查是否需要缩进（如函数定义、类定义等）
                result_lines = []
                indent_level = 0
                
                for line in cleaned_lines:
                    if line.endswith(':'):
                        result_lines.append('    ' * indent_level + line)
                        indent_level += 1
                    elif line.startswith(('return', 'break', 'continue', 'pass')):
                        result_lines.append('    ' * indent_level + line)
                        if line in ['return', 'break', 'continue']:
                            indent_level = max(0, indent_level - 1)
                    elif line.startswith(('def ', 'class ', 'if ', 'for ', 'while ', 'try:')):
                        if line.startswith(('def ', 'class ')):
                            indent_level = 0
                        result_lines.append('    ' * indent_level + line)
                        indent_level += 1
                    elif line.startswith(('except', 'finally', 'else')):
                        indent_level = max(0, indent_level - 1)
                        result_lines.append('    ' * indent_level + line)
                        indent_level += 1
                    else:
                        result_lines.append('    ' * max(0, indent_level) + line)
                
                code = '\n'.join(result_lines)
            
            # 第4步：修复常见语法错误
            code = re.sub(r'print\s+([^(])', r'print(\1)', code)  # print语句转函数
            code = re.sub(r'(\w+)\s*=\s*input\s*$', r'\1 = input()', code, flags=re.MULTILINE)  # input函数
            
            # 第5步：语法验证
            try:
                ast.parse(code)
                return code, None
            except SyntaxError as e:
                # 尝试简单修复
                if 'invalid syntax' in str(e):
                    # 尝试去除特殊字符
                    fixed_code = re.sub(r'[^\w\s\(\)\[\]\{\}:;,\.\+\-\*/=<>!"\'\\]', '', code)
                    try:
                        ast.parse(fixed_code)
                        return fixed_code, f"🔧 自动修复：去除了特殊字符"
                    except:
                        pass
                
                return code, f"⚠️ 语法警告：{str(e)}"
                
        except Exception as e:
            return code, f"⚠️ 代码清理警告：{str(e)}"

    def _execute_python_code(self, code):
        """执行Python代码（带智能错误修复）"""
        try:
            # 第1步：智能代码清理和修复
            cleaned_code, warning = self._clean_and_fix_python_code(code)
            
            if warning and "语法警告" in warning:
                # 如果仍有语法错误，尝试请求Claude重新生成更简单的代码
                return {
                    "error": f"❌ 代码语法错误，正在尝试自动修复...\n\n原始错误：{warning}\n\n💡 建议：请尝试请求生成更简单的代码",
                    "auto_fix_suggestion": True
                }
            
            # 第2步：创建安全的执行环境
            output_buffer = io.StringIO()
            
            # 重定向stdout到缓冲区
            with contextlib.redirect_stdout(output_buffer):
                # 创建执行环境
                exec_globals = {
                    '__builtins__': __builtins__,
                    'print': print,
                    'input': lambda prompt='': f"[模拟输入] {prompt}",
                    'range': range,
                    'len': len,
                    'str': str,
                    'int': int,
                    'float': float,
                    'list': list,
                    'dict': dict,
                    'tuple': tuple,
                    'set': set,
                    # 添加常用数学和工具函数
                    'abs': abs,
                    'max': max,
                    'min': min,
                    'sum': sum,
                    'sorted': sorted,
                    'reversed': reversed,
                    'enumerate': enumerate,
                    'zip': zip,
                }
                
                # 执行清理后的代码
                exec(cleaned_code, exec_globals)
            
            # 获取输出
            output = output_buffer.getvalue()
            
            result = output if output else "✅ 代码执行完成，无输出内容。"
            if warning:
                result = f"🔧 {warning}\n\n{result}"
            
            return {
                "output": result,
                "language": "python",
                "server": "simple-python-server",
                "auto_fixed": bool(warning)
            }
            
        except Exception as e:
            # 如果执行仍然失败，提供详细的错误信息和建议
            error_msg = str(e)
            if "invalid syntax" in error_msg:
                return {
                    "error": f"❌ Python语法错误：{error_msg}\n\n🤖 自动修复建议：\n1. 请尝试生成更简单的代码\n2. 确保代码语法正确\n3. 避免使用复杂的语法结构",
                    "auto_fix_suggestion": True
                }
            else:
                return {
                    "error": f"❌ Python执行错误：{error_msg}\n\n💡 这可能是运行时错误，代码语法是正确的",
                    "runtime_error": True
                }
    
    def _execute_javascript_code(self, code):
        """执行JavaScript代码（使用Node.js）"""
        try:
            # 检查是否安装了Node.js
            try:
                subprocess.run(['node', '--version'], 
                             capture_output=True, check=True, timeout=5)
            except (subprocess.CalledProcessError, FileNotFoundError):
                return {"error": "❌ Node.js未安装，无法执行JavaScript代码"}
            
            # 创建临时文件
            with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
                f.write(code)
                temp_file = f.name
            
            try:
                # 执行JavaScript代码
                result = subprocess.run(
                    ['node', temp_file],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                
                if result.returncode == 0:
                    output = result.stdout
                    return {
                        "output": output if output else "✅ JavaScript代码执行完成，无输出内容。",
                        "language": "javascript",
                        "server": "simple-python-server"
                    }
                else:
                    return {"error": f"JavaScript执行错误: {result.stderr}"}
                    
            finally:
                # 清理临时文件
                os.unlink(temp_file)
                
        except subprocess.TimeoutExpired:
            return {"error": "❌ 代码执行超时（10秒）"}
        except Exception as e:
            return {"error": f"JavaScript执行失败: {str(e)}"}
    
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
    print(f"⚡ Execute: POST http://localhost:{port}/api/v1/code/execute")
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