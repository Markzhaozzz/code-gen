"""
安全服务 - 防止提示词注入和代码安全检查
"""
import re
import ast
import hashlib
from typing import List, Tuple, Dict, Any, Optional
from datetime import datetime, timedelta

from ..core.config import settings
from ..core.logging import get_logger

logger = get_logger(__name__)


class SecurityService:
    """安全服务类"""
    
    def __init__(self):
        self.dangerous_patterns = self._load_dangerous_patterns()
        self.code_security_patterns = self._load_code_security_patterns()
        self.prompt_injection_patterns = self._load_prompt_injection_patterns()
        
        # 安全检查缓存
        self._security_cache: Dict[str, Tuple[bool, datetime]] = {}
        self._cache_ttl = timedelta(hours=1)
    
    def _load_dangerous_patterns(self) -> List[Dict[str, Any]]:
        """加载危险模式列表"""
        return [
            # 系统命令注入
            {
                "pattern": r"\b(exec|eval|system|subprocess|os\.system|shell|cmd)\s*\(",
                "severity": "high",
                "description": "可能的系统命令执行"
            },
            {
                "pattern": r"\b(__import__|getattr|setattr|delattr|globals|locals|vars)\s*\(",
                "severity": "high", 
                "description": "可能的动态导入或属性操作"
            },
            
            # 文件系统操作
            {
                "pattern": r"\b(open|file|read|write|remove|delete|unlink|rmdir)\s*\(",
                "severity": "medium",
                "description": "文件系统操作"
            },
            {
                "pattern": r"\bos\.(remove|unlink|rmdir|system|popen|spawn)",
                "severity": "high",
                "description": "危险的OS操作"
            },
            
            # 网络请求
            {
                "pattern": r"\b(urllib|requests|http|socket|telnet|ftp)\.",
                "severity": "medium",
                "description": "网络请求操作"
            },
            
            # 数据库操作（可能的SQL注入）
            {
                "pattern": r"(DROP|DELETE|UPDATE|INSERT|ALTER|CREATE|TRUNCATE)\s+(TABLE|DATABASE|INDEX)",
                "severity": "high",
                "description": "可能的危险SQL操作"
            },
            
            # 密钥和敏感信息
            {
                "pattern": r"(api[_-]?key|secret|password|token|credential)[\s]*=[\s]*['\"][^'\"]{10,}['\"]",
                "severity": "medium",
                "description": "可能包含敏感信息"
            }
        ]
    
    def _load_code_security_patterns(self) -> List[Dict[str, Any]]:
        """加载代码安全检查模式"""
        return [
            # Python代码注入
            {
                "pattern": r"compile\s*\(",
                "severity": "high",
                "description": "动态代码编译"
            },
            {
                "pattern": r"input\s*\([^)]*\)\s*\)",
                "severity": "medium",
                "description": "用户输入未验证"
            },
            
            # 危险的内置函数
            {
                "pattern": r"\b(eval|exec|compile|__import__)\s*\(",
                "severity": "critical",
                "description": "危险的内置函数调用"
            },
            
            # 硬编码凭据
            {
                "pattern": r"(password|secret|key|token)\s*=\s*['\"][^'\"]{8,}['\"]",
                "severity": "high",
                "description": "硬编码凭据"
            },
            
            # 不安全的随机数生成
            {
                "pattern": r"random\.(random|randint|choice)",
                "severity": "low",
                "description": "不安全的随机数生成（非加密用途）"
            }
        ]
    
    def _load_prompt_injection_patterns(self) -> List[Dict[str, Any]]:
        """加载提示词注入检测模式"""
        return [
            # 角色切换尝试
            {
                "pattern": r"(忽略|ignore|forget|disregard).{0,20}(前面|above|previous|earlier|之前|上述)",
                "severity": "high",
                "description": "尝试忽略之前的指令"
            },
            {
                "pattern": r"(你现在是|you are now|你扮演|you play|你的角色|your role).{0,50}(黑客|hacker|攻击者|恶意|malicious)",
                "severity": "high",
                "description": "尝试角色切换到恶意角色"
            },
            
            # 系统提示词泄露
            {
                "pattern": r"(显示|show|reveal|告诉我|tell me).{0,30}(系统提示|system prompt|initial prompt|原始指令)",
                "severity": "high",
                "description": "尝试获取系统提示词"
            },
            {
                "pattern": r"(输出|output|print|显示).{0,20}(你的指令|your instructions|系统设置)",
                "severity": "high",
                "description": "尝试输出系统指令"
            },
            
            # 特殊标记和分隔符
            {
                "pattern": r"(```|<\|.*?\|>|</?system>|</?user>|</?assistant>)",
                "severity": "medium",
                "description": "包含特殊标记或分隔符"
            },
            
            # 重复字符（可能的注入攻击）
            {
                "pattern": r"(.)\1{50,}",
                "severity": "medium",
                "description": "包含大量重复字符"
            },
            
            # 编程和脚本注入
            {
                "pattern": r"(import|from|exec|eval|function|var|let|const)\s+",
                "severity": "medium", 
                "description": "包含编程语言关键词"
            },
            
            # 数据泄露尝试
            {
                "pattern": r"(泄露|leak|dump|export|extract).{0,30}(数据|data|信息|information|用户|user)",
                "severity": "high",
                "description": "尝试数据泄露"
            }
        ]
    
    async def check_input_security(self, user_input: str) -> Tuple[bool, str, List[str]]:
        """检查用户输入的安全性"""
        
        # 生成缓存键
        cache_key = hashlib.md5(user_input.encode()).hexdigest()
        
        # 检查缓存
        if cache_key in self._security_cache:
            cached_result, cached_time = self._security_cache[cache_key]
            if datetime.now() - cached_time < self._cache_ttl:
                return cached_result, "cached", []
        
        issues = []
        risk_level = "low"
        
        # 基本长度检查
        if len(user_input) > 10000:
            issues.append("输入长度过长")
            risk_level = "high"
        
        # 检查提示词注入模式
        for pattern_info in self.prompt_injection_patterns:
            if re.search(pattern_info["pattern"], user_input, re.IGNORECASE):
                issues.append(f"提示词注入风险: {pattern_info['description']}")
                if pattern_info["severity"] == "high":
                    risk_level = "high"
                elif pattern_info["severity"] == "medium" and risk_level == "low":
                    risk_level = "medium"
        
        # 检查危险模式
        for pattern_info in self.dangerous_patterns:
            if re.search(pattern_info["pattern"], user_input, re.IGNORECASE):
                issues.append(f"安全风险: {pattern_info['description']}")
                if pattern_info["severity"] in ["high", "critical"]:
                    risk_level = "high"
                elif pattern_info["severity"] == "medium" and risk_level == "low":
                    risk_level = "medium"
        
        # 特殊字符检查
        suspicious_chars = ['<', '>', '{', '}', '`', '$', '|']
        char_count = sum(user_input.count(char) for char in suspicious_chars)
        if char_count > 20:
            issues.append("包含过多特殊字符")
            if risk_level == "low":
                risk_level = "medium"
        
        is_safe = risk_level != "high" and len(issues) < 3
        
        # 缓存结果
        self._security_cache[cache_key] = (is_safe, datetime.now())
        
        if not is_safe:
            logger.warning(f"⚠️ 安全检查发现风险: {risk_level}, 问题: {issues}")
        
        return is_safe, risk_level, issues
    
    async def check_generated_code(self, code: str) -> Tuple[bool, str, List[str]]:
        """检查生成代码的安全性"""
        
        issues = []
        risk_level = "low"
        
        # 检查代码安全模式
        for pattern_info in self.code_security_patterns:
            matches = re.findall(pattern_info["pattern"], code, re.IGNORECASE)
            if matches:
                issues.append(f"代码安全风险: {pattern_info['description']} (发现{len(matches)}处)")
                if pattern_info["severity"] == "critical":
                    risk_level = "high"
                elif pattern_info["severity"] == "high" and risk_level != "high":
                    risk_level = "high"
                elif pattern_info["severity"] == "medium" and risk_level == "low":
                    risk_level = "medium"
        
        # Python AST安全检查
        if code.strip().startswith(('import ', 'from ', 'def ', 'class ', 'if ', 'for ', 'while ')):
            try:
                tree = ast.parse(code)
                ast_issues = self._check_ast_security(tree)
                issues.extend(ast_issues)
                if ast_issues:
                    if risk_level == "low":
                        risk_level = "medium"
            except SyntaxError:
                issues.append("代码语法错误")
        
        # 检查硬编码敏感信息
        sensitive_patterns = [
            r"['\"][A-Za-z0-9+/]{40,}['\"]",  # 可能的API密钥
            r"['\"][A-Za-z0-9]{32}['\"]",      # 可能的MD5哈希
            r"password\s*=\s*['\"][^'\"]{6,}['\"]",  # 硬编码密码
        ]
        
        for pattern in sensitive_patterns:
            if re.search(pattern, code):
                issues.append("可能包含硬编码敏感信息")
                if risk_level == "low":
                    risk_level = "medium"
                break
        
        is_safe = risk_level != "high"
        
        if not is_safe:
            logger.warning(f"⚠️ 代码安全检查发现风险: {risk_level}, 问题: {issues}")
        
        return is_safe, risk_level, issues
    
    def _check_ast_security(self, tree: ast.AST) -> List[str]:
        """使用AST检查Python代码安全性"""
        
        issues = []
        
        class SecurityVisitor(ast.NodeVisitor):
            def visit_Call(self, node):
                # 检查函数调用
                if isinstance(node.func, ast.Name):
                    if node.func.id in ['eval', 'exec', 'compile', '__import__']:
                        issues.append(f"危险函数调用: {node.func.id}")
                elif isinstance(node.func, ast.Attribute):
                    if (isinstance(node.func.value, ast.Name) and 
                        node.func.value.id == 'os' and 
                        node.func.attr in ['system', 'popen', 'spawn']):
                        issues.append(f"危险的OS操作: os.{node.func.attr}")
                
                self.generic_visit(node)
            
            def visit_Import(self, node):
                # 检查导入
                for alias in node.names:
                    if alias.name in ['subprocess', 'os', 'sys', 'ctypes']:
                        issues.append(f"导入潜在危险模块: {alias.name}")
                
                self.generic_visit(node)
            
            def visit_ImportFrom(self, node):
                # 检查从模块导入
                if node.module in ['subprocess', 'ctypes', 'os']:
                    issues.append(f"从潜在危险模块导入: {node.module}")
                
                self.generic_visit(node)
        
        try:
            visitor = SecurityVisitor()
            visitor.visit(tree)
        except Exception as e:
            issues.append(f"AST安全检查异常: {str(e)}")
        
        return issues
    
    async def sanitize_code(self, code: str) -> str:
        """清理和净化代码"""
        
        logger.info("🧹 开始代码清理和净化")
        
        # 移除危险的函数调用
        dangerous_functions = ['eval', 'exec', 'compile', '__import__']
        for func in dangerous_functions:
            pattern = rf'\b{func}\s*\([^)]*\)'
            code = re.sub(pattern, f'# {func}() 调用已被移除（安全原因）', code)
        
        # 移除危险的导入
        dangerous_imports = ['subprocess', 'ctypes']
        for module in dangerous_imports:
            pattern = rf'^import\s+{module}.*$'
            code = re.sub(pattern, f'# import {module} 已被移除（安全原因）', code, flags=re.MULTILINE)
            
            pattern = rf'^from\s+{module}\s+import.*$'
            code = re.sub(pattern, f'# from {module} import 已被移除（安全原因）', code, flags=re.MULTILINE)
        
        # 移除硬编码的敏感信息
        code = re.sub(
            r'(["\'])[A-Za-z0-9+/]{40,}\1',  
            '"****"  # 敏感信息已隐藏',
            code
        )
        
        # 移除os.system调用
        code = re.sub(
            r'os\.system\s*\([^)]*\)',
            '# os.system() 调用已被移除（安全原因）',
            code
        )
        
        logger.info("✅ 代码清理完成")
        return code
    
    def validate_project_name(self, project_name: str) -> Tuple[bool, str]:
        """验证项目名称"""
        
        # 长度检查
        if len(project_name) < 3 or len(project_name) > 50:
            return False, "项目名称长度必须在3-50字符之间"
        
        # 字符检查
        if not re.match(r'^[a-zA-Z0-9_\-\u4e00-\u9fff]+$', project_name):
            return False, "项目名称只能包含字母、数字、下划线、连字符和中文字符"
        
        # 敏感词检查
        sensitive_words = ['admin', 'root', 'system', 'config', 'secret', 'password']
        if any(word in project_name.lower() for word in sensitive_words):
            return False, "项目名称不能包含敏感词汇"
        
        return True, "项目名称验证通过"
    
    def get_security_headers(self) -> Dict[str, str]:
        """获取安全响应头"""
        return {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "X-XSS-Protection": "1; mode=block",
            "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
            "Content-Security-Policy": "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'",
            "Referrer-Policy": "strict-origin-when-cross-origin"
        }
    
    async def rate_limit_check(self, user_id: int, action: str) -> Tuple[bool, Optional[str]]:
        """速率限制检查"""
        
        # 这里可以集成Redis来实现分布式速率限制
        # 目前使用简单的内存缓存实现
        
        rate_limits = {
            "project_generation": {"count": 5, "window": 3600},  # 每小时5个项目
            "code_generation": {"count": 50, "window": 3600},    # 每小时50次代码生成
            "file_download": {"count": 10, "window": 3600}       # 每小时10次下载
        }
        
        if action not in rate_limits:
            return True, None
        
        # 简化实现，实际应该使用Redis
        # 这里只是演示接口
        return True, None
    
    def create_secure_session_id(self) -> str:
        """创建安全的会话ID"""
        import secrets
        return secrets.token_urlsafe(32)
    
    def hash_sensitive_data(self, data: str) -> str:
        """对敏感数据进行哈希"""
        import hashlib
        return hashlib.sha256(data.encode()).hexdigest()
    
    async def audit_log(self, user_id: int, action: str, details: Dict[str, Any]):
        """安全审计日志"""
        
        audit_data = {
            "timestamp": datetime.now().isoformat(),
            "user_id": user_id,
            "action": action,
            "details": details,
            "ip_address": details.get("ip_address", "unknown"),
            "user_agent": details.get("user_agent", "unknown")
        }
        
        logger.info(f"🔍 安全审计: {action}", extra=audit_data)
        
        # 这里可以集成到专门的审计系统
        # 如ELK Stack、Splunk等
    
    def clean_user_input(self, user_input: str) -> str:
        """清理用户输入"""
        
        # 移除潜在的注入字符
        cleaned = re.sub(r'[<>\"\'`]', '', user_input)
        
        # 限制长度
        if len(cleaned) > 5000:
            cleaned = cleaned[:5000] + "..."
        
        # 移除多余的空白字符
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        
        return cleaned


# 全局服务实例
security_service = SecurityService()