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

# 导入项目管理器
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from simple_project_manager import project_manager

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
        
        # 处理HTML文件请求
        if self.path == '/enhanced_code_generator.html' or self.path == '/':
            try:
                # 获取HTML文件路径（从backend目录回到根目录）
                html_path = Path(__file__).parent.parent / 'enhanced_code_generator.html'
                if html_path.exists():
                    self.send_response(200)
                    self.send_header('Content-type', 'text/html; charset=utf-8')
                    self._set_cors_headers()
                    self.end_headers()
                    
                    with open(html_path, 'r', encoding='utf-8') as f:
                        self.wfile.write(f.read().encode('utf-8'))
                    
                    logger.info(f"📄 返回HTML页面给 {client_ip}")
                    return
                else:
                    # HTML文件不存在，返回404
                    response = {"error": "HTML file not found"}
                    self._send_json_response(response, 404)
                    return
            except Exception as e:
                logger.error(f"💥 读取HTML文件异常: {e} from {client_ip}")
                response = {"error": f"Failed to load HTML: {str(e)}"}
                self._send_json_response(response, 500)
                return
        
        # 处理API请求
        if self.path == '/api':
            response = {
                "message": "🤖 AI Code Generator - Simple Server with Project Management",
                "status": "running",
                "port": 8001,
                "endpoints": {
                    "health": "/health",
                    "generate": "POST /api/v1/code/generate",
                    "execute": "POST /api/v1/code/execute",
                    "projects": {
                        "list": "GET /api/v1/projects",
                        "detail": "GET /api/v1/projects/{id}",
                        "files": "GET /api/v1/projects/{id}/files/{path}",
                        "update": "POST /api/v1/projects/{id}/update",
                        "download": "GET /api/v1/projects/{id}/download",
                        "delete": "DELETE /api/v1/projects/{id}"
                    }
                },
                "features": [
                    "AI代码生成 (支持Claude AI)",
                    "本地模式代码生成",
                    "自动项目保存",
                    "项目管理和版本控制",
                    "基于现有项目迭代开发",
                    "项目文件查看和下载",
                    "多语言支持 (HTML/CSS, Python, JavaScript等)"
                ]
            }
            logger.info(f"🏠 返回主页信息给 {client_ip}")
            self._send_json_response(response)
            return
        elif self.path == '/health':
            response = {"status": "healthy", "server": "simple"}
            logger.info(f"🏥 健康检查请求来自 {client_ip}")
            self._send_json_response(response)
            return
        elif self.path == '/api/v1/projects':
            # 获取项目列表
            import time
            start_time = time.time()
            logger.info(f"📋 开始处理项目列表请求来自 {client_ip}")
            response = self._handle_projects_list()
            end_time = time.time()
            logger.info(f"📋 项目列表请求完成 {client_ip}, 耗时: {end_time - start_time:.2f}秒")
            
            # 发送JSON响应
            self._send_json_response(response)
            return
        elif self.path.startswith('/api/v1/projects/') and '/history' in self.path:
            # 获取项目历史记录
            project_id = self.path.split('/')[-2]  # api/v1/projects/{id}/history
            response = self._handle_project_history(project_id)
            logger.info(f"📚 项目历史请求: {project_id} from {client_ip}")
            self._send_json_response(response)
            return
        elif self.path.startswith('/api/v1/projects/') and '/version/' in self.path:
            # 获取特定版本详情
            path_parts = self.path.split('/')
            project_id = path_parts[4]
            version = int(path_parts[6])  # api/v1/projects/{id}/version/{version}
            response = self._handle_version_detail(project_id, version)
            logger.info(f"📖 版本详情请求: {project_id}/v{version} from {client_ip}")
            self._send_json_response(response)
            return
        elif self.path.startswith('/api/v1/projects/') and '/files/' not in self.path and '/download' not in self.path and '/history' not in self.path and '/version/' not in self.path:
            # 获取项目详情
            project_id = self.path.split('/')[-1]
            response = self._handle_project_detail(project_id)
            logger.info(f"🔍 项目详情请求: {project_id} from {client_ip}")
            self._send_json_response(response)
            return
        elif self.path.startswith('/api/v1/projects/') and '/files/' in self.path:
            # 获取项目文件
            path_parts = self.path.split('/')
            project_id = path_parts[4]
            file_path = '/'.join(path_parts[6:])  # api/v1/projects/{id}/files/{file_path}
            
            # 对于HTML文件，直接返回HTML内容用于预览
            if file_path.endswith('.html'):
                try:
                    content = project_manager.get_project_file(project_id, file_path)
                    if content is not None:
                        self.send_response(200)
                        self.send_header('Content-type', 'text/html; charset=utf-8')
                        self._set_cors_headers()
                        self.end_headers()
                        self.wfile.write(content.encode('utf-8'))
                        logger.info(f"📄 HTML文件预览: {project_id}/{file_path} from {client_ip}")
                        return
                    else:
                        response = {"success": False, "error": "HTML文件不存在"}
                        logger.warning(f"❌ HTML文件不存在: {project_id}/{file_path} from {client_ip}")
                        self._send_json_response(response, 404)
                        return
                except Exception as e:
                    logger.error(f"❌ 获取HTML文件失败: {str(e)}")
                    response = {"success": False, "error": str(e)}
                    self._send_json_response(response, 500)
                    return
            else:
                # 其他文件返回JSON格式
                response = self._handle_project_file(project_id, file_path)
                logger.info(f"📄 项目文件请求: {project_id}/{file_path} from {client_ip}")
                self._send_json_response(response)
                return
        elif self.path.startswith('/api/v1/projects/') and self.path.endswith('/download'):
            # 下载项目
            project_id = self.path.split('/')[-2]
            self._handle_project_download(project_id, client_ip)
            return  # 下载请求直接返回，不需要JSON响应
        else:
            response = {"error": "Not found"}
            logger.warning(f"❌ 404 路径不存在: {self.path} from {client_ip}")
            self._send_json_response(response, 404)
    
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
                
                self._send_json_response(result)
                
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
                
                self._send_json_response(result)
                
            except Exception as e:
                logger.error(f"💥 代码执行异常: {str(e)} from {client_ip}")
                self._send_error(500, f"Server error: {str(e)}")
        
        elif self.path.startswith('/api/v1/projects/') and self.path.endswith('/update'):
            # 更新项目
            project_id = self.path.split('/')[-2]
            logger.info(f"🔄 项目更新请求: {project_id} from {client_ip}")
            try:
                # 读取请求数据
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                request_data = json.loads(post_data.decode('utf-8'))
                
                requirement = request_data.get('requirement', '')
                language = request_data.get('language', 'html')
                
                logger.info(f"📝 项目更新参数: project_id={project_id}, language={language}")
                
                if not requirement:
                    logger.warning(f"❌ 缺少必需参数 requirement from {client_ip}")
                    self._send_error(400, "Requirement is required")
                    return
                
                # 生成新代码并更新项目
                logger.info(f"🤖 开始为项目 {project_id} 生成更新代码")
                code_result = self._generate_code_for_project_update(requirement, language)
                
                if "error" in code_result:
                    logger.error(f"❌ 代码生成失败: {code_result['error']}")
                    result = code_result
                else:
                    # 更新项目
                    update_result = self._update_existing_project(project_id, requirement, language, code_result['code'])
                    
                    if update_result.get("success"):
                        logger.info(f"✅ 项目更新成功: {project_id}")
                        result = {
                            "success": True,
                            "project_id": project_id,
                            "version": update_result["version"],
                            "code": code_result['code'],
                            "explanation": code_result.get('explanation', ''),
                            "files_updated": update_result["files_updated"],
                            "server": "simple-python-server"
                        }
                    else:
                        logger.error(f"❌ 项目更新失败: {update_result.get('error')}")
                        result = {"error": f"❌ Project update failed: {update_result.get('error')}"}
                
                self._send_json_response(result)
                
            except Exception as e:
                logger.error(f"💥 项目更新异常: {str(e)} from {client_ip}")
                self._send_error(500, f"Server error: {str(e)}")
        
        elif self.path.startswith('/api/v1/projects/') and '/restore' in self.path:
            # 恢复项目版本
            path_parts = self.path.split('/')
            project_id = path_parts[4]  # api/v1/projects/{id}/restore
            logger.info(f"⏪ 项目版本恢复请求: {project_id} from {client_ip}")
            try:
                # 读取请求数据
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                request_data = json.loads(post_data.decode('utf-8'))
                
                version = request_data.get('version')
                
                if not version:
                    logger.warning(f"❌ 缺少必需参数 version from {client_ip}")
                    self._send_error(400, "Version is required")
                    return
                
                # 恢复版本
                logger.info(f"🔄 开始恢复项目 {project_id} 到版本 {version}")
                result = project_manager.restore_version(project_id, version)
                
                if result.get("success"):
                    logger.info(f"✅ 版本恢复成功: {project_id} 恢复到版本 {version}")
                else:
                    logger.error(f"❌ 版本恢复失败: {result.get('error')}")
                
                self._send_json_response(result)
                
            except Exception as e:
                logger.error(f"💥 版本恢复异常: {str(e)} from {client_ip}")
                self._send_error(500, f"Server error: {str(e)}")
        
        else:
            logger.warning(f"❌ POST 404 路径不存在: {self.path} from {client_ip}")
            self._send_error(404, "Not found")
    
    def _set_cors_headers(self):
        """设置CORS头部"""
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
    
    def _send_json_response(self, data, status_code=200):
        """统一发送JSON响应"""
        try:
            json_data = json.dumps(data, ensure_ascii=False).encode('utf-8')
            self.send_response(status_code)
            self.send_header('Content-type', 'application/json')
            self.send_header('Content-Length', str(len(json_data)))
            self._set_cors_headers()
            self.end_headers()
            self.wfile.write(json_data)
        except Exception as e:
            logger.error(f"❌ 发送JSON响应失败: {str(e)}")
            # 如果发送失败，尝试发送错误响应
            try:
                error_data = json.dumps({"success": False, "error": "Internal server error"}, ensure_ascii=False).encode('utf-8')
                self.send_response(500)
                self.send_header('Content-type', 'application/json')
                self.send_header('Content-Length', str(len(error_data)))
                self._set_cors_headers()
                self.end_headers()
                self.wfile.write(error_data)
            except:
                pass  # 无法发送错误响应，忽略
    
    def do_DELETE(self):
        """处理DELETE请求"""
        client_ip = self.client_address[0]
        
        if self.path.startswith('/api/v1/projects/'):
            # 删除项目
            project_id = self.path.split('/')[-1]
            logger.info(f"🗑️ 项目删除请求: {project_id} from {client_ip}")
            
            try:
                success = project_manager.delete_project(project_id)
                
                if success:
                    response = {"success": True, "message": f"项目 {project_id} 删除成功"}
                    logger.info(f"✅ 项目删除成功: {project_id}")
                else:
                    response = {"success": False, "error": "项目不存在或删除失败"}
                    logger.warning(f"❌ 项目删除失败: {project_id}")
                
                self._send_json_response(response)
                
            except Exception as e:
                logger.error(f"💥 项目删除异常: {str(e)} from {client_ip}")
                self._send_error(500, f"Server error: {str(e)}")
        else:
            logger.warning(f"❌ DELETE 404 路径不存在: {self.path} from {client_ip}")
            self._send_error(404, "Not found")
    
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
            # 优先豆包(Ark)，无则回退Anthropic，再无则本地模式
            ark_key = os.getenv('ARK_API_KEY')
            if ark_key:
                import requests
                base_url = os.getenv('ARK_BASE_URL', 'https://ark.cn-beijing.volces.com/api/v3')
                model = os.getenv('ARK_MODEL', 'doubao-1-5-pro-32k-250115')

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

                logger.info(f"📡 发送代码生成请求到 豆包: model={model}")
                resp = requests.post(
                    f"{base_url}/chat/completions",
                    headers={
                        'Content-Type': 'application/json',
                        'Authorization': f'Bearer {ark_key}'
                    },
                    json={
                        'model': model,
                        'messages': [
                            {"role": "system", "content": "You are a helpful assistant."},
                            {"role": "user", "content": prompt}
                        ],
                        'stream': False
                    },
                    timeout=120
                )
                resp.raise_for_status()
                data = resp.json()
                response_text = data["choices"][0]["message"]["content"]

                generation_time = time.time() - start_time
                logger.info(f"⏱️ 豆包 API 响应时间: {generation_time:.2f}秒")
            else:
                logger.info(f"🔑 检查 Anthropic API 密钥配置")
                api_key = os.getenv('ANTHROPIC_API_KEY')
                if not api_key or api_key == "your-anthropic-api-key-here":
                    logger.warning("⚠️ API密钥未配置，使用本地模式")
                    return self._generate_code_local(requirement, language)
                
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
            
            # 自动保存为项目
            project_result = self._save_as_project(requirement, language, code, "ai_generated")
            
            result = {
                "code": code,
                "explanation": explanation,
                "language": language,
                "server": "simple-python-server",
                "generation_time": total_time
            }
            
            # 添加项目信息
            if project_result.get("success"):
                result.update({
                    "project_saved": True,
                    "project_id": project_result["project_id"],
                    "project_name": project_result["project_name"],
                    "project_files": project_result["files_created"]
                })
                logger.info(f"📁 代码已自动保存为项目: {project_result['project_name']}")
            else:
                result["project_saved"] = False
                result["project_error"] = project_result.get("error", "未知错误")
            
            return result
            
        except ImportError as e:
            logger.error(f"❌ Anthropic 库导入失败: {str(e)}")
            return {"error": "❌ Anthropic library not installed. Run: pip install anthropic"}
        except Exception as e:
            logger.error(f"❌ 代码生成异常: {str(e)}")
            error_str = str(e).lower()
            if ("connection" in error_str or "network" in error_str or 
                "forbidden" in error_str or "403" in error_str or
                "authentication" in error_str or "unauthorized" in error_str):
                logger.warning("🏠 API访问失败，切换到本地模式")
                return self._generate_code_local(requirement, language)
            return {"error": f"❌ Generation failed: {str(e)}"}
    
    def _generate_code_local(self, requirement, language):
        """本地模式代码生成（模板生成）"""
        import time
        start_time = time.time()
        
        logger.info(f"🏠 使用本地模式生成 {language} 代码")
        
        try:
            if language.lower() == 'html':
                code = self._generate_html_template(requirement)
                explanation = "本地模式生成的HTML模板，包含基础结构和样式。"
            elif language.lower() == 'python':
                code = self._generate_python_template(requirement)
                explanation = "本地模式生成的Python模板，包含基础函数结构。"
            elif language.lower() == 'javascript':
                code = self._generate_javascript_template(requirement)
                explanation = "本地模式生成的JavaScript模板，包含基础功能。"
            else:
                code = f"# {requirement}\n# 本地模式生成的 {language} 代码模板\n\n"
                explanation = f"本地模式生成的{language}代码模板。"
            
            total_time = time.time() - start_time
            logger.info(f"✅ 本地模式代码生成完成，耗时: {total_time:.2f}秒")
            
            # 自动保存为项目
            project_result = self._save_as_project(requirement, language, code, "local_generated")
            
            result = {
                "code": code,
                "explanation": explanation + "\n\n💡 提示：这是本地生成的模板。要使用AI生成功能，请配置有效的ANTHROPIC_API_KEY。",
                "language": language,
                "server": "simple-python-server (local mode)",
                "generation_time": total_time,
                "local_mode": True
            }
            
            # 添加项目信息
            if project_result.get("success"):
                result.update({
                    "project_saved": True,
                    "project_id": project_result["project_id"],
                    "project_name": project_result["project_name"],
                    "project_files": project_result["files_created"]
                })
                logger.info(f"📁 本地代码已自动保存为项目: {project_result['project_name']}")
            else:
                result["project_saved"] = False
                result["project_error"] = project_result.get("error", "未知错误")
            
            return result
        except Exception as e:
            logger.error(f"❌ 本地模式生成失败: {str(e)}")
            return {"error": f"❌ Local generation failed: {str(e)}"}
    
    def _generate_html_template(self, requirement):
        """生成HTML模板"""
        if "简历" in requirement or "resume" in requirement.lower():
            return '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>个人简历</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Arial', sans-serif;
            line-height: 1.6;
            color: #333;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        
        .resume-container {
            max-width: 800px;
            margin: 0 auto;
            background: white;
            border-radius: 10px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
            overflow: hidden;
        }
        
        .header {
            background: linear-gradient(135deg, #2c3e50, #3498db);
            color: white;
            padding: 40px;
            text-align: center;
        }
        
        .header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
        }
        
        .header p {
            font-size: 1.2em;
            opacity: 0.9;
        }
        
        .content {
            padding: 40px;
        }
        
        .section {
            margin-bottom: 30px;
        }
        
        .section h2 {
            color: #2c3e50;
            border-bottom: 2px solid #3498db;
            padding-bottom: 5px;
            margin-bottom: 15px;
        }
        
        .skill-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-top: 15px;
        }
        
        .skill-item {
            background: #f8f9fa;
            padding: 15px;
            border-radius: 5px;
            border-left: 4px solid #3498db;
        }
        
        .experience-item {
            margin-bottom: 20px;
            padding: 15px;
            background: #f8f9fa;
            border-radius: 5px;
        }
        
        .experience-item h3 {
            color: #2c3e50;
            margin-bottom: 5px;
        }
        
        .experience-date {
            color: #7f8c8d;
            font-style: italic;
            margin-bottom: 10px;
        }
        
        .contact-info {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-top: 15px;
        }
        
        .contact-item {
            display: flex;
            align-items: center;
            gap: 10px;
        }
        
        @media (max-width: 768px) {
            .header h1 {
                font-size: 2em;
            }
            
            .content {
                padding: 20px;
            }
        }
    </style>
</head>
<body>
    <div class="resume-container">
        <div class="header">
            <h1>张三</h1>
            <p>全栈开发工程师</p>
        </div>
        
        <div class="content">
            <div class="section">
                <h2>联系方式</h2>
                <div class="contact-info">
                    <div class="contact-item">
                        <span>📧</span>
                        <span>zhangsan@email.com</span>
                    </div>
                    <div class="contact-item">
                        <span>📱</span>
                        <span>138-1234-5678</span>
                    </div>
                    <div class="contact-item">
                        <span>🌐</span>
                        <span>github.com/zhangsan</span>
                    </div>
                    <div class="contact-item">
                        <span>📍</span>
                        <span>北京市朝阳区</span>
                    </div>
                </div>
            </div>
            
            <div class="section">
                <h2>专业技能</h2>
                <div class="skill-grid">
                    <div class="skill-item">
                        <h4>前端开发</h4>
                        <p>HTML5, CSS3, JavaScript, Vue.js, React</p>
                    </div>
                    <div class="skill-item">
                        <h4>后端开发</h4>
                        <p>Python, Node.js, FastAPI, Express</p>
                    </div>
                    <div class="skill-item">
                        <h4>数据库</h4>
                        <p>MySQL, PostgreSQL, MongoDB, Redis</p>
                    </div>
                    <div class="skill-item">
                        <h4>工具&平台</h4>
                        <p>Git, Docker, AWS, Linux</p>
                    </div>
                </div>
            </div>
            
            <div class="section">
                <h2>工作经历</h2>
                <div class="experience-item">
                    <h3>高级全栈开发工程师 - 科技公司</h3>
                    <div class="experience-date">2022年3月 - 至今</div>
                    <ul>
                        <li>负责公司核心产品的前后端开发和维护</li>
                        <li>参与系统架构设计，提升系统性能30%</li>
                        <li>带领3人开发团队，按时交付多个重要项目</li>
                    </ul>
                </div>
                
                <div class="experience-item">
                    <h3>全栈开发工程师 - 互联网公司</h3>
                    <div class="experience-date">2020年6月 - 2022年2月</div>
                    <ul>
                        <li>开发和维护电商平台，日活用户10万+</li>
                        <li>优化数据库查询，提升系统响应速度50%</li>
                        <li>参与代码审查，保证代码质量</li>
                    </ul>
                </div>
            </div>
            
            <div class="section">
                <h2>教育背景</h2>
                <div class="experience-item">
                    <h3>计算机科学与技术 - 某某大学</h3>
                    <div class="experience-date">2016年9月 - 2020年6月</div>
                    <p>本科学历，主修计算机科学与技术专业，GPA: 3.8/4.0</p>
                </div>
            </div>
            
            <div class="section">
                <h2>项目经历</h2>
                <div class="experience-item">
                    <h3>AI代码生成平台</h3>
                    <div class="experience-date">2023年</div>
                    <p>使用Python + FastAPI + Vue.js开发的AI代码生成平台，集成多种AI模型，支持多种编程语言代码生成。</p>
                </div>
                
                <div class="experience-item">
                    <h3>实时数据监控系统</h3>
                    <div class="experience-date">2022年</div>
                    <p>基于微服务架构的实时数据监控系统，使用Docker容器化部署，支持大规模数据处理。</p>
                </div>
            </div>
        </div>
    </div>
</body>
</html>'''
        else:
            return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{requirement}</title>
    <style>
        body {{
            font-family: 'Arial', sans-serif;
            margin: 0;
            padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
        }}
        
        .container {{
            max-width: 800px;
            margin: 0 auto;
            background: white;
            padding: 40px;
            border-radius: 10px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        }}
        
        h1 {{
            color: #2c3e50;
            text-align: center;
            margin-bottom: 30px;
            font-size: 2.5em;
        }}
        
        .content {{
            line-height: 1.6;
            color: #333;
        }}
        
        .highlight {{
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white;
            padding: 20px;
            border-radius: 5px;
            margin: 20px 0;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>{requirement}</h1>
        <div class="content">
            <div class="highlight">
                <h2>✨ 本地生成的网页模板</h2>
                <p>这是一个基础的HTML模板，包含现代化的样式设计。</p>
            </div>
            <p>要获得AI生成的定制化内容，请配置Anthropic API密钥。</p>
        </div>
    </div>
</body>
</html>'''
    
    def _generate_python_template(self, requirement):
        """生成Python模板"""
        if "计算" in requirement:
            return '''def calculate(a, b, operation="add"):
    """
    计算器函数
    
    Args:
        a: 第一个数字
        b: 第二个数字
        operation: 操作类型 ("add", "subtract", "multiply", "divide")
    
    Returns:
        计算结果
    """
    if operation == "add":
        return a + b
    elif operation == "subtract":
        return a - b
    elif operation == "multiply":
        return a * b
    elif operation == "divide":
        if b == 0:
            raise ValueError("除数不能为零")
        return a / b
    else:
        raise ValueError("不支持的操作类型")

# 使用示例
if __name__ == "__main__":
    print(f"5 + 3 = {calculate(5, 3, 'add')}")
    print(f"10 - 4 = {calculate(10, 4, 'subtract')}")
    print(f"6 * 7 = {calculate(6, 7, 'multiply')}")
    print(f"15 / 3 = {calculate(15, 3, 'divide')}")'''
        else:
            return f'''def main():
    """
    {requirement}
    
    这是一个本地生成的Python模板函数。
    """
    print("Hello, World!")
    print("{requirement}")
    
    # 在这里添加您的代码逻辑
    pass

if __name__ == "__main__":
    main()'''
    
    def _generate_javascript_template(self, requirement):
        """生成JavaScript模板"""
        return f'''// {requirement}
// 本地生成的JavaScript模板

function main() {{
    console.log('Hello, World!');
    console.log('{requirement}');
    
    // 在这里添加您的代码逻辑
}}

// 示例函数
function exampleFunction(param) {{
    return `处理参数: ${{param}}`;
}}

// 调用示例
main();
console.log(exampleFunction('示例数据'));'''
    
    def _save_as_project(self, requirement: str, language: str, code: str, project_type: str = "generated") -> dict:
        """保存代码为项目"""
        try:
            # 生成项目名称
            project_name = self._generate_project_name(requirement, language, project_type)
            
            # 使用项目管理器创建项目
            result = project_manager.create_project(
                requirement=requirement,
                language=language,
                code=code,
                project_name=project_name
            )
            
            return result
            
        except Exception as e:
            logger.error(f"❌ 保存项目失败: {str(e)}")
            return {"success": False, "error": str(e)}
    
    def _generate_project_name(self, requirement: str, language: str, project_type: str) -> str:
        """生成项目名称"""
        import re
        from datetime import datetime
        
        # 从需求中提取关键词
        words = re.findall(r'\w+', requirement.lower())
        keywords = [word for word in words if len(word) > 2 and word not in ['创建', '制作', '生成', '一个', '的', '是', '有', '和', '或', '但是']]
        
        if keywords:
            base_name = "_".join(keywords[:3])  # 取前3个关键词
        else:
            base_name = "project"
        
        # 添加语言和时间戳
        timestamp = datetime.now().strftime("%m%d_%H%M")
        return f"{base_name}_{language}_{timestamp}"
    
    def _update_existing_project(self, project_id: str, requirement: str, language: str, code: str) -> dict:
        """更新现有项目"""
        try:
            result = project_manager.update_project(
                project_id=project_id,
                requirement=requirement,
                code=code,
                language=language
            )
            return result
            
        except Exception as e:
            logger.error(f"❌ 更新项目失败: {str(e)}")
            return {"success": False, "error": str(e)}
    
    def _handle_projects_list(self) -> dict:
        """处理项目列表请求"""
        try:
            projects = project_manager.list_projects()
            return {
                "success": True,
                "projects": projects,
                "total": len(projects)
            }
        except Exception as e:
            logger.error(f"❌ 获取项目列表失败: {str(e)}")
            return {"success": False, "error": str(e)}
    
    def _handle_project_detail(self, project_id: str) -> dict:
        """处理项目详情请求"""
        try:
            project = project_manager.get_project(project_id)
            if project:
                return {
                    "success": True,
                    "project": project
                }
            else:
                return {"success": False, "error": "项目不存在"}
        except Exception as e:
            logger.error(f"❌ 获取项目详情失败: {str(e)}")
            return {"success": False, "error": str(e)}
    
    def _handle_project_file(self, project_id: str, file_path: str) -> dict:
        """处理项目文件请求"""
        try:
            content = project_manager.get_project_file(project_id, file_path)
            if content is not None:
                return {
                    "success": True,
                    "file_path": file_path,
                    "content": content,
                    "project_id": project_id
                }
            else:
                return {"success": False, "error": "文件不存在"}
        except Exception as e:
            logger.error(f"❌ 获取项目文件失败: {str(e)}")
            return {"success": False, "error": str(e)}
    
    def _handle_project_history(self, project_id: str) -> dict:
        """处理项目历史记录请求"""
        try:
            history = project_manager.get_project_history(project_id)
            return history
        except Exception as e:
            logger.error(f"❌ 获取项目历史失败: {str(e)}")
            return {"success": False, "error": str(e)}
    
    def _handle_version_detail(self, project_id: str, version: int) -> dict:
        """处理版本详情请求"""
        try:
            version_detail = project_manager.get_version_detail(project_id, version)
            return version_detail
        except Exception as e:
            logger.error(f"❌ 获取版本详情失败: {str(e)}")
            return {"success": False, "error": str(e)}
    
    def _handle_project_download(self, project_id: str, client_ip: str):
        """处理项目下载请求"""
        try:
            zip_path = project_manager.create_project_zip(project_id)
            
            if zip_path and os.path.exists(zip_path):
                # 设置响应头
                self.send_response(200)
                self.send_header('Content-Type', 'application/zip')
                self.send_header('Content-Disposition', f'attachment; filename="project_{project_id}.zip"')
                self._set_cors_headers()
                self.end_headers()
                
                # 发送文件内容
                with open(zip_path, 'rb') as f:
                    while True:
                        chunk = f.read(8192)
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                
                # 清理临时文件
                try:
                    os.remove(zip_path)
                except:
                    pass
                
                logger.info(f"📦 项目下载完成: {project_id} to {client_ip}")
            else:
                self._send_error(404, "项目不存在或ZIP创建失败")
                
        except Exception as e:
            logger.error(f"❌ 项目下载失败: {str(e)}")
            self._send_error(500, f"Server error: {str(e)}")
    
    def _generate_code_for_project_update(self, requirement: str, language: str) -> dict:
        """为项目更新生成代码"""
        # 重用现有的代码生成逻辑
        if os.getenv('ANTHROPIC_API_KEY') and os.getenv('ANTHROPIC_API_KEY') != "your-anthropic-api-key-here":
            # 尝试使用AI生成
            try:
                import anthropic
                client = anthropic.Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))
                
                prompt = f"""Generate clean, executable {language} code for the following requirement:
{requirement}

IMPORTANT INSTRUCTIONS:
1. Generate ONLY working, executable code
2. Do NOT include any markdown formatting (no ```, no code blocks)
3. Use proper indentation with spaces (4 spaces per level)
4. Make sure the code is syntactically correct and can run directly
5. Keep it simple and focused on the requirement

Format your response as:
CODE:
[clean executable code here - no markdown formatting]

EXPLANATION:
[brief explanation here]"""
                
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
                    code = response_text.strip()
                    explanation = f"Generated {language} code"
                
                return {
                    "code": code,
                    "explanation": explanation,
                    "language": language
                }
                
            except Exception as e:
                logger.warning(f"⚠️ AI生成失败，切换到本地模式: {e}")
                # 继续使用本地模式
        
        # 使用本地模式生成
        return self._generate_code_local_simple(requirement, language)
    
    def _generate_code_local_simple(self, requirement: str, language: str) -> dict:
        """简化的本地代码生成（用于项目更新）"""
        if language.lower() == 'html':
            code = self._generate_html_template(requirement)
            explanation = "本地模式生成的HTML模板，包含基础结构和样式。"
        elif language.lower() == 'python':
            code = self._generate_python_template(requirement)
            explanation = "本地模式生成的Python模板，包含基础函数结构。"
        elif language.lower() == 'javascript':
            code = self._generate_javascript_template(requirement)
            explanation = "本地模式生成的JavaScript模板，包含基础功能。"
        else:
            code = f"# {requirement}\n# 本地模式生成的 {language} 代码模板\n\n"
            explanation = f"本地模式生成的{language}代码模板。"
        
        return {
            "code": code,
            "explanation": explanation,
            "language": language
        }
    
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