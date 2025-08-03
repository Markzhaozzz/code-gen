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
from pathlib import Path
from dotenv import load_dotenv
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse
from loguru import logger

# 加载环境变量
load_dotenv()

# 设置日志
def setup_simple_logging():
    """为简单服务器设置日志"""
    # 移除默认处理器
    logger.remove()
    
    # 创建日志目录
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    # 控制台输出
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{module}</cyan> | <level>{message}</level>",
        level="INFO",
        colorize=True
    )
    
    # 文件输出
    logger.add(
        log_dir / "simple_server.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {module} | {message}",
        level="INFO",
        rotation="10 MB",
        retention="7 days",
        compression="zip",
        encoding="utf-8"
    )
    
    # 错误日志
    logger.add(
        log_dir / "simple_server_error.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {module} | {message}",
        level="ERROR",
        rotation="10 MB",
        retention="30 days",
        compression="zip",
        encoding="utf-8"
    )
    
    logger.info("📋 简单服务器日志系统初始化完成")

# 初始化日志
setup_simple_logging()

class SimpleCodeGenHandler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        """处理CORS预检请求"""
        self.send_response(200)
        self._set_cors_headers()
        self.end_headers()
    
    def do_GET(self):
        """处理GET请求"""
        client_ip = self.client_address[0]
        logger.info(f"📥 GET {self.path} from {client_ip}")
        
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
            logger.info(f"🏠 返回主页信息给 {client_ip}")
        elif self.path == '/health':
            response = {"status": "healthy", "server": "simple"}
            logger.info(f"🏥 健康检查请求来自 {client_ip}")
        else:
            response = {"error": "Not found"}
            logger.warning(f"❌ 404 路径不存在: {self.path} from {client_ip}")
        
        self.wfile.write(json.dumps(response, ensure_ascii=False).encode('utf-8'))
    
    def do_POST(self):
        """处理POST请求"""
        client_ip = self.client_address[0]
        
        if self.path == '/api/v1/code/generate':
            logger.info(f"🎯 代码生成请求来自 {client_ip}")
            try:
                # 读取请求数据
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                request_data = json.loads(post_data.decode('utf-8'))
                
                requirement = request_data.get('requirement', '')
                language = request_data.get('language', 'python')
                
                logger.info(f"📝 代码生成参数: language={language}, requirement_length={len(requirement)}")
                
                if not requirement:
                    logger.warning(f"❌ 缺少必需参数 requirement from {client_ip}")
                    self._send_error(400, "Requirement is required")
                    return
                
                # 生成代码
                logger.info(f"🤖 开始生成 {language} 代码")
                result = self._generate_code(requirement, language)
                
                if "error" in result:
                    logger.error(f"❌ 代码生成失败: {result['error']}")
                else:
                    logger.info(f"✅ 代码生成成功，代码长度: {len(result.get('code', ''))}")
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self._set_cors_headers()
                self.end_headers()
                
                self.wfile.write(json.dumps(result, ensure_ascii=False).encode('utf-8'))
                
            except Exception as e:
                logger.error(f"💥 代码生成异常: {str(e)} from {client_ip}")
                self._send_error(500, f"Server error: {str(e)}")
        
        elif self.path == '/api/v1/code/execute':
            logger.info(f"⚡ 代码执行请求来自 {client_ip}")
            try:
                # 读取请求数据
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                request_data = json.loads(post_data.decode('utf-8'))
                
                code = request_data.get('code', '')
                language = request_data.get('language', 'python')
                
                logger.info(f"🔧 代码执行参数: language={language}, code_length={len(code)}")
                
                if not code:
                    logger.warning(f"❌ 缺少必需参数 code from {client_ip}")
                    self._send_error(400, "Code is required")
                    return
                
                # 执行代码
                logger.info(f"🚀 开始执行 {language} 代码")
                result = self._execute_code(code, language)
                
                if "error" in result:
                    logger.error(f"❌ 代码执行失败: {result['error']}")
                else:
                    logger.info(f"✅ 代码执行成功")
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self._set_cors_headers()
                self.end_headers()
                
                self.wfile.write(json.dumps(result, ensure_ascii=False).encode('utf-8'))
                
            except Exception as e:
                logger.error(f"💥 代码执行异常: {str(e)} from {client_ip}")
                self._send_error(500, f"Server error: {str(e)}")
        
        else:
            logger.warning(f"❌ POST 404 路径不存在: {self.path} from {client_ip}")
            self._send_error(404, "Not found")
    
    def _set_cors_headers(self):
        """设置CORS头部"""
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
    
    def _send_error(self, code, message):
        """发送错误响应"""
        client_ip = self.client_address[0]
        logger.error(f"❌ 错误响应 {code}: {message} to {client_ip}")
        
        self.send_response(code)
        self.send_header('Content-type', 'application/json')
        self._set_cors_headers()
        self.end_headers()
        
        error = {"error": message}
        self.wfile.write(json.dumps(error).encode('utf-8'))
    
    def _generate_code(self, requirement, language):
        """生成代码"""
        import time
        start_time = time.time()
        
        try:
            logger.info(f"🔑 检查 Anthropic API 密钥配置")
            api_key = os.getenv('ANTHROPIC_API_KEY')
            if not api_key:
                logger.error("❌ ANTHROPIC_API_KEY 未配置")
                return {"error": "❌ ANTHROPIC_API_KEY not configured in .env file"}
            
            logger.info(f"🤖 初始化 Anthropic 客户端")
            import anthropic
            client = anthropic.Anthropic(api_key=api_key)
            
            # 使用新版API调用方式 (anthropic 0.60.0) - 改进的提示词
            prompt = f"""Generate clean, executable {language} code for the following requirement:
{requirement}

IMPORTANT INSTRUCTIONS:
1. Generate ONLY working, executable code
2. Do NOT include any markdown formatting (no ```, no code blocks)
3. Do NOT include comments explaining the code structure
4. Use proper indentation with spaces (4 spaces per level)
5. Make sure the code is syntactically correct and can run directly
6. Keep it simple and focused on the requirement

Format your response as:
CODE:
[clean executable code here - no markdown formatting]

EXPLANATION:
[brief explanation here]"""
            
            logger.info(f"📡 发送代码生成请求到 Claude")
            response = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            generation_time = time.time() - start_time
            logger.info(f"⏱️ Claude API 响应时间: {generation_time:.2f}秒")
            
            response_text = response.content[0].text
            
            # 解析响应
            logger.info(f"📄 解析 Claude 响应内容")
            if "CODE:" in response_text and "EXPLANATION:" in response_text:
                parts = response_text.split("EXPLANATION:")
                code = parts[0].replace("CODE:", "").strip()
                explanation = parts[1].strip()
                logger.info(f"✅ 成功解析代码和说明，代码长度: {len(code)}")
            else:
                # 对于非标准格式，尝试智能提取代码
                logger.warning(f"⚠️ 响应格式不规范，尝试智能提取代码")
                
                # 尝试提取markdown代码块
                code_blocks = re.findall(r'```(?:' + language + r')?\s*\n(.*?)\n```', response_text, re.DOTALL)
                if code_blocks:
                    code = code_blocks[0].strip()
                    # 提取说明文字（代码块之外的内容）
                    explanation = re.sub(r'```(?:' + language + r')?\s*\n.*?\n```', '', response_text, flags=re.DOTALL).strip()
                    logger.info(f"✅ 从markdown代码块提取代码，长度: {len(code)}")
                else:
                    # 如果是HTML，尝试提取完整的HTML文档
                    if language.lower() == 'html' and ('<!DOCTYPE' in response_text or '<html' in response_text):
                        code = response_text.strip()
                        explanation = f"Generated {language} code"
                        logger.info(f"✅ 提取HTML文档，长度: {len(code)}")
                    else:
                        # 最后回退到原始内容
                        code = response_text.strip()
                        explanation = f"Generated {language} code"
                        logger.info(f"⚠️ 使用原始响应内容，长度: {len(code)}")
            
            total_time = time.time() - start_time
            logger.info(f"🎉 代码生成完成，总耗时: {total_time:.2f}秒")
            
            return {
                "code": code,
                "explanation": explanation,
                "language": language,
                "server": "simple-python-server",
                "generation_time": total_time
            }
            
        except ImportError as e:
            logger.error(f"❌ Anthropic 库导入失败: {str(e)}")
            return {"error": "❌ Anthropic library not installed. Run: pip install anthropic"}
        except Exception as e:
            logger.error(f"❌ 代码生成异常: {str(e)}")
            return {"error": f"❌ Generation failed: {str(e)}"}
    
    def _execute_code(self, code, language):
        """执行代码并返回结果"""
        try:
            if language == 'python':
                return self._execute_python_code(code)
            elif language == 'javascript':
                return self._execute_javascript_code(code)
            elif language.lower() == 'html':
                return self._validate_html_code(code)
            else:
                return {
                    "output": f"暂不支持 {language} 语言的代码执行。\n支持的语言：Python, JavaScript, HTML（验证）",
                    "language": language,
                    "server": "simple-python-server"
                }
        except Exception as e:
            return {"error": f"❌ 执行失败: {str(e)}"}
    
    def _clean_and_fix_python_code(self, code):
        """智能清理和修复Python代码"""
        try:
            original_code = code
            
            # 第1步：更完整的Markdown格式清理
            code = re.sub(r'```python\s*\n?', '', code, flags=re.IGNORECASE)
            code = re.sub(r'```\s*\n?$', '', code, flags=re.MULTILINE)
            code = re.sub(r'^```.*?\n', '', code, flags=re.MULTILINE)
            code = re.sub(r'```.*?$', '', code, flags=re.MULTILINE)
            
            # 清理常见的文本格式问题
            code = re.sub(r'^\s*#.*?CODE.*?:\s*$', '', code, flags=re.MULTILINE | re.IGNORECASE)
            code = re.sub(r'^\s*#.*?EXPLANATION.*?:\s*$', '', code, flags=re.MULTILINE | re.IGNORECASE)
            
            # 第2步：温和的清理，保留代码结构
            lines = code.split('\n')
            cleaned_lines = []
            in_multiline_string = False
            string_delimiter = None
            
            for line in lines:
                # 检查多行字符串
                if '"""' in line or "'''" in line:
                    if not in_multiline_string:
                        in_multiline_string = True
                        string_delimiter = '"""' if '"""' in line else "'''"
                    elif string_delimiter in line:
                        in_multiline_string = False
                        string_delimiter = None
                
                # 保留多行字符串中的所有行
                if in_multiline_string:
                    cleaned_lines.append(line)
                else:
                    # 只清理真正空白的行，保留有意义的空行
                    if line.strip() or (cleaned_lines and cleaned_lines[-1].strip()):
                        cleaned_lines.append(line)
            
            # 第3步：修复常见语法错误，但不破坏结构
            code = '\n'.join(cleaned_lines)
            
            # 修复print语句（Python 2 到 Python 3）
            code = re.sub(r'\bprint\s+([^(].*)$', r'print(\1)', code, flags=re.MULTILINE)
            
            # 第4步：尝试语法验证
            try:
                ast.parse(code)
                logger.info("✅ 代码语法验证通过")
                return code, None
            except SyntaxError as e:
                logger.warning(f"⚠️ 语法检查发现问题: {str(e)}")
                
                # 尝试更温和的修复
                try:
                    # 尝试去除可能的问题字符，但保留基本结构
                    lines = code.split('\n')
                    fixed_lines = []
                    for line in lines:
                        # 清理行末的不可见字符
                        line = line.rstrip('\r\n\t ')
                        # 清理可能的编码问题字符
                        line = re.sub(r'[^\x00-\x7F]+', '', line)
                        fixed_lines.append(line)
                    
                    fixed_code = '\n'.join(fixed_lines)
                    ast.parse(fixed_code)
                    logger.info("✅ 代码修复成功")
                    return fixed_code, f"🔧 自动修复：清理了编码问题"
                    
                except SyntaxError:
                    # 如果还是有问题，返回原始代码和警告
                    logger.error(f"❌ 无法修复语法错误，返回原始代码")
                    return original_code, f"⚠️ 语法警告：{str(e)}"
                
        except Exception as e:
            logger.error(f"❌ 代码清理异常: {str(e)}")
            return original_code, f"⚠️ 代码清理警告：{str(e)}"

    def _execute_python_code(self, code):
        """执行Python代码（带智能错误修复）"""
        try:
            # 第1步：智能代码清理和修复
            cleaned_code, warning = self._clean_and_fix_python_code(code)
            
            if warning and "语法警告" in warning:
                # 记录详细的错误信息用于调试
                logger.error(f"❌ 代码语法错误详情: {warning}")
                logger.debug(f"问题代码内容:\n{code[:500]}...")  # 记录前500字符用于调试
                
                # 如果仍有语法错误，尝试请求Claude重新生成更简单的代码
                return {
                    "error": f"❌ 代码语法错误，正在尝试自动修复...\n\n原始错误：{warning}\n\n💡 建议：请尝试请求生成更简单的代码",
                    "auto_fix_suggestion": True,
                    "code_preview": code[:200] + "..." if len(code) > 200 else code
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
    
    def _validate_html_code(self, code):
        """验证HTML代码（不执行，而是检查格式和结构）"""
        try:
            import re
            from html.parser import HTMLParser
            
            logger.info(f"🔍 开始验证HTML代码，长度: {len(code)}")
            
            class HTMLValidator(HTMLParser):
                def __init__(self):
                    super().__init__()
                    self.errors = []
                    self.warnings = []
                    self.tags = []
                    self.has_doctype = False
                    self.has_html_tag = False
                    self.has_head_tag = False
                    self.has_body_tag = False
                    self.has_title = False
                
                def handle_starttag(self, tag, attrs):
                    self.tags.append(tag)
                    if tag == 'html':
                        self.has_html_tag = True
                    elif tag == 'head':
                        self.has_head_tag = True
                    elif tag == 'body':
                        self.has_body_tag = True
                    elif tag == 'title':
                        self.has_title = True
                
                def handle_decl(self, decl):
                    if 'DOCTYPE' in decl.upper():
                        self.has_doctype = True
                
                def error(self, message):
                    self.errors.append(message)
            
            # 创建验证器
            validator = HTMLValidator()
            
            try:
                validator.feed(code)
                logger.info("✅ HTML语法解析成功")
            except Exception as e:
                logger.warning(f"⚠️ HTML解析警告: {str(e)}")
                validator.errors.append(f"解析错误: {str(e)}")
            
            # 检查HTML结构
            structure_info = []
            if validator.has_doctype:
                structure_info.append("✅ 包含DOCTYPE声明")
            else:
                structure_info.append("⚠️ 缺少DOCTYPE声明")
                
            if validator.has_html_tag:
                structure_info.append("✅ 包含HTML标签")
            else:
                structure_info.append("⚠️ 缺少HTML根标签")
                
            if validator.has_head_tag:
                structure_info.append("✅ 包含HEAD部分")
            else:
                structure_info.append("⚠️ 缺少HEAD部分")
                
            if validator.has_body_tag:
                structure_info.append("✅ 包含BODY部分")
            else:
                structure_info.append("⚠️ 缺少BODY部分")
                
            if validator.has_title:
                structure_info.append("✅ 包含TITLE标签")
            else:
                structure_info.append("⚠️ 缺少TITLE标签")
            
            # 统计标签
            unique_tags = list(set(validator.tags))
            tag_count = len(validator.tags)
            unique_tag_count = len(unique_tags)
            
            # 生成验证报告
            report = [
                f"📄 HTML代码验证报告",
                f"代码长度: {len(code)} 字符",
                f"总标签数: {tag_count}",
                f"不同标签类型: {unique_tag_count}",
                f"标签类型: {', '.join(sorted(unique_tags)) if unique_tags else '无'}",
                "",
                "📋 结构检查:",
                *structure_info
            ]
            
            if validator.errors:
                report.extend([
                    "",
                    "❌ 发现的错误:",
                    *[f"  • {error}" for error in validator.errors]
                ])
            
            # 检查是否是完整的HTML文档
            is_complete = (validator.has_doctype and validator.has_html_tag and 
                          validator.has_head_tag and validator.has_body_tag)
            
            if is_complete:
                report.append("\n✅ 这是一个结构完整的HTML文档，可以直接保存为.html文件使用")
                logger.info("✅ HTML代码验证完成，结构完整")
            else:
                report.append("\n⚠️ HTML结构不完整，建议补充缺少的标签")
                logger.info("⚠️ HTML代码结构不完整")
            
            return {
                "output": "\n".join(report),
                "language": "html",
                "server": "simple-python-server",
                "validation": {
                    "is_valid": len(validator.errors) == 0,
                    "is_complete": is_complete,
                    "tag_count": tag_count,
                    "unique_tags": unique_tags,
                    "errors": validator.errors
                }
            }
            
        except Exception as e:
            logger.error(f"❌ HTML验证异常: {str(e)}")
            return {
                "error": f"❌ HTML验证失败: {str(e)}",
                "language": "html",
                "server": "simple-python-server"
            }
    
    def log_message(self, format, *args):
        """自定义日志格式"""
        print(f"[{self.date_time_string()}] {format % args}")

def main():
    """启动服务器"""
    port = 8001
    server_address = ('', port)
    
    logger.info("🚀 启动 AI 代码生成简单服务器...")
    logger.info(f"📡 服务地址: http://localhost:{port}")
    logger.info(f"🏥 健康检查: http://localhost:{port}/health")
    logger.info(f"🤖 代码生成 API: POST http://localhost:{port}/api/v1/code/generate")
    logger.info(f"⚡ 代码执行 API: POST http://localhost:{port}/api/v1/code/execute")
    logger.info(f"⚠️  请确保在 .env 文件中设置了 ANTHROPIC_API_KEY")
    logger.info(f"🛑 按 Ctrl+C 停止服务器")
    logger.info("-" * 50)
    
    # 检查API密钥
    api_key = os.getenv('ANTHROPIC_API_KEY')
    if api_key:
        logger.info("✅ ANTHROPIC_API_KEY 已配置")
    else:
        logger.warning("⚠️ ANTHROPIC_API_KEY 未配置，代码生成功能将不可用")
    
    httpd = HTTPServer(server_address, SimpleCodeGenHandler)
    logger.info(f"🌟 服务器已启动，监听端口 {port}")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        logger.info("\n🛑 收到停止信号，正在关闭服务器...")
    except Exception as e:
        logger.error(f"💥 服务器运行异常: {str(e)}")
    finally:
        httpd.server_close()
        logger.info("✅ 服务器已关闭")

if __name__ == "__main__":
    main()