"""
大型项目生成服务 - 基于LangGraph的工作流引擎
"""
import os
import json
import uuid
import shutil
import zipfile
from datetime import datetime
from typing import Dict, List, Optional, Any, TypedDict, Annotated
from pathlib import Path

try:
    from langgraph.graph import StateGraph, END
    from langgraph.graph.message import add_messages
    from langchain_core.messages import HumanMessage, SystemMessage
    from langchain_anthropic import ChatAnthropic
    LANGGRAPH_AVAILABLE = True
except ImportError:
    # 如果LangGraph不可用，提供备用方案
    StateGraph = None
    END = "END"
    HumanMessage = None
    SystemMessage = None
    ChatAnthropic = None
    LANGGRAPH_AVAILABLE = False
from pydantic import BaseModel, Field

from ..core.config import settings
from ..core.logging import get_logger
from .security_service import SecurityService

logger = get_logger(__name__)

# 项目状态定义
class ProjectState(TypedDict):
    """项目生成状态"""
    user_id: int
    project_id: str
    requirement: str
    project_type: str
    tech_stack: List[str]
    
    # 分析结果
    analyzed_requirements: Optional[Dict[str, Any]]
    project_structure: Optional[Dict[str, Any]]
    architecture_design: Optional[Dict[str, Any]]
    
    # 生成内容
    generated_files: Dict[str, str]  # 文件路径 -> 文件内容
    generated_tests: Dict[str, str]
    generated_docs: Dict[str, str]
    config_files: Dict[str, str]
    
    # 状态管理
    current_step: str
    progress: int
    errors: List[str]
    warnings: List[str]
    
    # 项目元数据
    created_at: datetime
    updated_at: datetime


class ProjectTemplate(BaseModel):
    """项目模板定义"""
    name: str = Field(description="模板名称")
    description: str = Field(description="模板描述")
    tech_stack: List[str] = Field(description="技术栈")
    file_structure: Dict[str, Any] = Field(description="文件结构")
    dependencies: List[str] = Field(description="依赖包")
    setup_commands: List[str] = Field(description="初始化命令")


class ProjectGenerationService:
    """项目生成服务"""
    
    def __init__(self):
        self.security_service = SecurityService()
        
        # 检查LangGraph是否可用
        if not LANGGRAPH_AVAILABLE or ChatAnthropic is None:
            logger.warning("⚠️ LangGraph/LangChain依赖未安装，使用简化模式")
            self.model = None
        else:
            self.model = ChatAnthropic(
                model="claude-3-5-sonnet-20241022",
                anthropic_api_key=settings.ANTHROPIC_API_KEY,
                temperature=0.1
            )
        
        self.projects_dir = Path(settings.PROJECTS_DIR)
        self.projects_dir.mkdir(exist_ok=True)
        
    def create_workflow(self):
        """创建LangGraph工作流"""
        
        if not LANGGRAPH_AVAILABLE or StateGraph is None:
            logger.warning("⚠️ StateGraph不可用，返回简化工作流")
            return None
            
        workflow = StateGraph(ProjectState)
        
        # 添加节点
        workflow.add_node("analyze_requirements", self.analyze_requirements)
        workflow.add_node("design_architecture", self.design_architecture)
        workflow.add_node("select_tech_stack", self.select_tech_stack)
        workflow.add_node("generate_structure", self.generate_structure)
        workflow.add_node("generate_code", self.generate_code)
        workflow.add_node("generate_tests", self.generate_tests)
        workflow.add_node("generate_docs", self.generate_docs)
        workflow.add_node("generate_configs", self.generate_configs)
        workflow.add_node("validate_project", self.validate_project)
        workflow.add_node("save_project", self.save_project)
        
        # 定义流程
        workflow.set_entry_point("analyze_requirements")
        workflow.add_edge("analyze_requirements", "design_architecture")
        workflow.add_edge("design_architecture", "select_tech_stack")
        workflow.add_edge("select_tech_stack", "generate_structure")
        workflow.add_edge("generate_structure", "generate_code")
        workflow.add_edge("generate_code", "generate_tests")
        workflow.add_edge("generate_tests", "generate_docs")
        workflow.add_edge("generate_docs", "generate_configs")
        workflow.add_edge("generate_configs", "validate_project")
        workflow.add_edge("validate_project", "save_project")
        workflow.add_edge("save_project", END)
        
        return workflow.compile()
    
    async def analyze_requirements(self, state: ProjectState) -> ProjectState:
        """需求分析节点"""
        logger.info(f"🔍 开始需求分析 - 项目ID: {state['project_id']}")
        
        # 安全检查
        is_safe, risk_level, issues = await self.security_service.check_input_security(
            state["requirement"]
        )
        
        if not is_safe:
            state["errors"].append(f"安全检查失败: {', '.join(issues)}")
            return state
        
        prompt = f"""
        作为专业的项目分析师，请分析以下用户需求：

        用户需求：{state["requirement"]}

        请分析并返回JSON格式结果：
        {{
            "project_type": "项目类型(web_app/desktop_app/data_analysis/machine_learning/game/api_service/mobile_app)",
            "core_features": ["核心功能1", "核心功能2"],
            "complexity": "复杂度(simple/medium/complex)",
            "estimated_files": 预估文件数量,
            "key_components": ["主要组件1", "主要组件2"],
            "user_interactions": ["用户交互1", "用户交互2"],
            "business_logic": "核心业务逻辑描述",
            "data_requirements": "数据需求",
            "integration_needs": ["第三方集成需求"]
        }}
        """
        
        try:
            if self.model is None:
                # 使用简化的分析逻辑
                analysis = self._simple_requirement_analysis(state["requirement"])
            else:
                response = await self.model.ainvoke([HumanMessage(content=prompt)])
                analysis = json.loads(response.content)
            
            state["analyzed_requirements"] = analysis
            state["project_type"] = analysis.get("project_type", "web_app")
            state["current_step"] = "requirements_analyzed"
            state["progress"] = 15
            
            logger.info(f"✅ 需求分析完成 - 项目类型: {state['project_type']}")
            
        except Exception as e:
            logger.error(f"❌ 需求分析失败: {str(e)}")
            state["errors"].append(f"需求分析失败: {str(e)}")
        
        return state
    
    def _simple_requirement_analysis(self, requirement: str) -> Dict[str, Any]:
        """简化的需求分析（当AI模型不可用时）"""
        
        # 基于关键词判断项目类型
        requirement_lower = requirement.lower()
        
        if any(word in requirement_lower for word in ['web', '网站', '网页', 'html', 'css', 'javascript']):
            project_type = "web_app"
        elif any(word in requirement_lower for word in ['api', '接口', 'rest', 'graphql']):
            project_type = "api_service"  
        elif any(word in requirement_lower for word in ['desktop', '桌面', 'gui', 'tkinter', 'pyqt']):
            project_type = "desktop_app"
        elif any(word in requirement_lower for word in ['data', '数据', 'pandas', 'numpy', 'analysis']):
            project_type = "data_analysis"
        elif any(word in requirement_lower for word in ['ml', 'machine learning', '机器学习', 'ai', '模型']):
            project_type = "machine_learning"
        elif any(word in requirement_lower for word in ['game', '游戏', 'pygame']):
            project_type = "game"
        else:
            project_type = "web_app"  # 默认
        
        # 提取基本特性
        core_features = []
        if '登录' in requirement or 'login' in requirement_lower:
            core_features.append("用户认证")
        if '数据库' in requirement or 'database' in requirement_lower:
            core_features.append("数据管理")
        if '搜索' in requirement or 'search' in requirement_lower:
            core_features.append("搜索功能")
        if '管理' in requirement or 'admin' in requirement_lower:
            core_features.append("管理界面")
        
        return {
            "project_type": project_type,
            "core_features": core_features or ["基础功能"],
            "complexity": "medium" if len(requirement) > 100 else "simple",
            "estimated_files": max(5, len(requirement) // 50),
            "key_components": ["主要组件1", "主要组件2"],
            "user_interactions": ["用户交互"],
            "business_logic": "核心业务逻辑",
            "data_requirements": "基础数据需求",
            "integration_needs": []
        }
    
    async def design_architecture(self, state: ProjectState) -> ProjectState:
        """架构设计节点"""
        logger.info(f"🏗️ 开始架构设计 - 项目ID: {state['project_id']}")
        
        if not state.get("analyzed_requirements"):
            state["errors"].append("需求分析结果不存在")
            return state
        
        analysis = state["analyzed_requirements"]
        
        prompt = f"""
        基于需求分析结果，设计项目架构：

        项目类型：{state["project_type"]}
        核心功能：{analysis.get("core_features", [])}
        复杂度：{analysis.get("complexity", "medium")}
        主要组件：{analysis.get("key_components", [])}

        请设计架构并返回JSON格式：
        {{
            "architecture_pattern": "架构模式(MVC/MVVM/微服务/分层)",
            "modules": [
                {{
                    "name": "模块名",
                    "description": "模块描述",
                    "responsibilities": ["职责1", "职责2"],
                    "dependencies": ["依赖模块"]
                }}
            ],
            "data_flow": "数据流描述",
            "security_considerations": ["安全考虑"],
            "scalability_features": ["可扩展性特性"],
            "deployment_strategy": "部署策略"
        }}
        """
        
        try:
            if self.model is None:
                # 使用简化的架构设计
                architecture = self._simple_architecture_design(state["project_type"], analysis)
            else:
                response = await self.model.ainvoke([HumanMessage(content=prompt)])
                architecture = json.loads(response.content)
            
            state["architecture_design"] = architecture
            state["current_step"] = "architecture_designed"
            state["progress"] = 25
            
            logger.info(f"✅ 架构设计完成 - 模式: {architecture.get('architecture_pattern')}")
            
        except Exception as e:
            logger.error(f"❌ 架构设计失败: {str(e)}")
            state["errors"].append(f"架构设计失败: {str(e)}")
        
        return state
    
    def _simple_architecture_design(self, project_type: str, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """简化的架构设计（当AI模型不可用时）"""
        
        # 基于项目类型设计基础架构
        architectures = {
            "web_app": {
                "architecture_pattern": "MVC",
                "modules": [
                    {
                        "name": "前端模块",
                        "description": "用户界面和交互",
                        "responsibilities": ["页面渲染", "用户交互"],
                        "dependencies": ["后端API"]
                    },
                    {
                        "name": "后端模块", 
                        "description": "业务逻辑处理",
                        "responsibilities": ["API接口", "数据处理"],
                        "dependencies": ["数据库"]
                    },
                    {
                        "name": "数据模块",
                        "description": "数据存储和管理",
                        "responsibilities": ["数据持久化", "数据查询"],
                        "dependencies": []
                    }
                ]
            },
            "api_service": {
                "architecture_pattern": "RESTful",
                "modules": [
                    {
                        "name": "API网关",
                        "description": "请求路由和认证",
                        "responsibilities": ["请求验证", "路由分发"],
                        "dependencies": ["服务层"]
                    },
                    {
                        "name": "服务层",
                        "description": "业务逻辑实现",
                        "responsibilities": ["业务处理", "数据操作"],
                        "dependencies": ["数据层"]
                    }
                ]
            },
            "desktop_app": {
                "architecture_pattern": "MVVM",
                "modules": [
                    {
                        "name": "视图模块",
                        "description": "用户界面",
                        "responsibilities": ["界面显示", "用户输入"],
                        "dependencies": ["视图模型"]
                    },
                    {
                        "name": "业务模块",
                        "description": "核心逻辑",
                        "responsibilities": ["业务处理", "数据管理"],
                        "dependencies": ["数据模块"]
                    }
                ]
            }
        }
        
        default_arch = {
            "architecture_pattern": "分层架构",
            "modules": [
                {
                    "name": "核心模块",
                    "description": "主要功能实现",
                    "responsibilities": ["核心功能"],
                    "dependencies": []
                }
            ]
        }
        
        base_arch = architectures.get(project_type, default_arch)
        
        # 添加通用属性
        base_arch.update({
            "data_flow": "标准数据流程",
            "security_considerations": ["输入验证", "权限控制"],
            "scalability_features": ["模块化设计"],
            "deployment_strategy": "容器化部署"
        })
        
        return base_arch
    
    async def select_tech_stack(self, state: ProjectState) -> ProjectState:
        """技术栈选择节点"""
        logger.info(f"⚙️ 开始技术栈选择 - 项目ID: {state['project_id']}")
        
        project_type = state["project_type"]
        complexity = state["analyzed_requirements"].get("complexity", "medium")
        
        # 根据项目类型选择合适的技术栈
        tech_stacks = {
            "web_app": {
                "simple": ["FastAPI", "SQLite", "HTML", "CSS", "JavaScript"],
                "medium": ["FastAPI", "PostgreSQL", "Vue.js", "Redis", "Docker"],
                "complex": ["FastAPI", "PostgreSQL", "Vue.js", "Redis", "Celery", "Docker", "Nginx"]
            },
            "desktop_app": {
                "simple": ["Tkinter", "SQLite"],
                "medium": ["PyQt6", "SQLAlchemy", "SQLite"],
                "complex": ["PyQt6", "SQLAlchemy", "PostgreSQL", "asyncio"]
            },
            "data_analysis": {
                "simple": ["Pandas", "Matplotlib", "Jupyter"],
                "medium": ["Pandas", "NumPy", "Matplotlib", "Seaborn", "Jupyter"],
                "complex": ["Pandas", "NumPy", "Matplotlib", "Seaborn", "Plotly", "Streamlit", "Apache Airflow"]
            },
            "machine_learning": {
                "simple": ["scikit-learn", "Pandas", "Matplotlib"],
                "medium": ["scikit-learn", "TensorFlow", "Pandas", "NumPy", "Jupyter", "MLflow"],
                "complex": ["TensorFlow", "PyTorch", "scikit-learn", "MLflow", "Apache Airflow", "Docker", "Kubernetes"]
            },
            "api_service": {
                "simple": ["FastAPI", "SQLite"],
                "medium": ["FastAPI", "PostgreSQL", "Redis", "Docker"],
                "complex": ["FastAPI", "PostgreSQL", "Redis", "Celery", "Docker", "Kubernetes", "API Gateway"]
            }
        }
        
        selected_stack = tech_stacks.get(project_type, {}).get(complexity, ["Python"])
        state["tech_stack"] = selected_stack
        state["current_step"] = "tech_stack_selected"
        state["progress"] = 35
        
        logger.info(f"✅ 技术栈选择完成: {', '.join(selected_stack)}")
        
        return state
    
    async def generate_structure(self, state: ProjectState) -> ProjectState:
        """生成项目结构节点"""
        logger.info(f"📁 开始生成项目结构 - 项目ID: {state['project_id']}")
        
        project_type = state["project_type"]
        tech_stack = state["tech_stack"]
        modules = state["architecture_design"].get("modules", [])
        
        prompt = f"""
        基于以下信息生成详细的项目文件结构：

        项目类型：{project_type}
        技术栈：{tech_stack}
        模块设计：{modules}

        请生成完整的文件结构，返回JSON格式：
        {{
            "root_files": [
                {{
                    "name": "文件名",
                    "type": "file/directory",
                    "description": "文件描述",
                    "content_type": "代码类型(python/html/css/js/config/docs)"
                }}
            ],
            "directories": {{
                "目录名": [
                    {{
                        "name": "文件名",
                        "type": "file",
                        "description": "文件描述",
                        "content_type": "代码类型"
                    }}
                ]
            }},
            "dependencies": ["依赖包"],
            "setup_instructions": ["设置说明"]
        }}
        
        确保包含：
        - 主入口文件
        - 配置文件
        - 需求文件
        - README文档
        - 测试目录
        - 合理的目录结构
        """
        
        try:
            if self.model is None:
                # 使用简化的项目结构生成
                structure = self._simple_project_structure(project_type, tech_stack, modules)
            else:
                response = await self.model.ainvoke([HumanMessage(content=prompt)])
                structure = json.loads(response.content)
            
            state["project_structure"] = structure
            state["current_step"] = "structure_generated"
            state["progress"] = 45
            
            total_files = len(structure.get("root_files", []))
            for dir_files in structure.get("directories", {}).values():
                total_files += len(dir_files)
            
            logger.info(f"✅ 项目结构生成完成 - 总文件数: {total_files}")
            
        except Exception as e:
            logger.error(f"❌ 项目结构生成失败: {str(e)}")
            state["errors"].append(f"项目结构生成失败: {str(e)}")
        
        return state
    
    def _simple_project_structure(self, project_type: str, tech_stack: List[str], modules: List[Dict]) -> Dict[str, Any]:
        """简化的项目结构生成（当AI模型不可用时）"""
        
        # 基础项目结构模板
        if project_type == "web_app":
            return {
                "root_files": [
                    {"name": "main.py", "type": "file", "description": "应用入口文件", "content_type": "python"},
                    {"name": "requirements.txt", "type": "file", "description": "依赖文件", "content_type": "config"},
                    {"name": "README.md", "type": "file", "description": "项目说明", "content_type": "docs"}
                ],
                "directories": {
                    "templates": [
                        {"name": "index.html", "type": "file", "description": "主页模板", "content_type": "html"},
                        {"name": "base.html", "type": "file", "description": "基础模板", "content_type": "html"}
                    ],
                    "static": [
                        {"name": "style.css", "type": "file", "description": "样式文件", "content_type": "css"},
                        {"name": "script.js", "type": "file", "description": "脚本文件", "content_type": "js"}
                    ],
                    "models": [
                        {"name": "database.py", "type": "file", "description": "数据模型", "content_type": "python"}
                    ]
                },
                "dependencies": ["Flask", "SQLAlchemy", "Jinja2"],
                "setup_instructions": ["pip install -r requirements.txt", "python main.py"]
            }
        elif project_type == "api_service":
            return {
                "root_files": [
                    {"name": "main.py", "type": "file", "description": "API服务入口", "content_type": "python"},
                    {"name": "requirements.txt", "type": "file", "description": "依赖文件", "content_type": "config"},
                    {"name": "README.md", "type": "file", "description": "API文档", "content_type": "docs"}
                ],
                "directories": {
                    "api": [
                        {"name": "routes.py", "type": "file", "description": "路由定义", "content_type": "python"},
                        {"name": "models.py", "type": "file", "description": "数据模型", "content_type": "python"}
                    ],
                    "config": [
                        {"name": "settings.py", "type": "file", "description": "配置文件", "content_type": "python"}
                    ]
                },
                "dependencies": ["FastAPI", "uvicorn", "pydantic"],
                "setup_instructions": ["pip install -r requirements.txt", "uvicorn main:app --reload"]
            }
        else:
            # 默认结构
            return {
                "root_files": [
                    {"name": "main.py", "type": "file", "description": "主程序", "content_type": "python"},
                    {"name": "requirements.txt", "type": "file", "description": "依赖文件", "content_type": "config"},
                    {"name": "README.md", "type": "file", "description": "说明文档", "content_type": "docs"}
                ],
                "directories": {
                    "src": [
                        {"name": "core.py", "type": "file", "description": "核心功能", "content_type": "python"}
                    ]
                },
                "dependencies": ["python>=3.8"],
                "setup_instructions": ["pip install -r requirements.txt", "python main.py"]
            }
    
    async def generate_code(self, state: ProjectState) -> ProjectState:
        """代码生成节点"""
        logger.info(f"💻 开始代码生成 - 项目ID: {state['project_id']}")
        
        if not state.get("project_structure"):
            state["errors"].append("项目结构不存在")
            return state
        
        structure = state["project_structure"]
        requirement = state["requirement"]
        architecture = state["architecture_design"]
        
        generated_files = {}
        
        # 生成根目录文件
        for file_info in structure.get("root_files", []):
            if file_info["type"] == "file" and file_info["content_type"] in ["python", "html", "css", "js"]:
                file_content = await self._generate_file_content(
                    file_info, requirement, architecture, state["tech_stack"]
                )
                generated_files[file_info["name"]] = file_content
        
        # 生成子目录文件
        for dir_name, files in structure.get("directories", {}).items():
            for file_info in files:
                if file_info["type"] == "file" and file_info["content_type"] in ["python", "html", "css", "js"]:
                    file_content = await self._generate_file_content(
                        file_info, requirement, architecture, state["tech_stack"], dir_name
                    )
                    file_path = f"{dir_name}/{file_info['name']}"
                    generated_files[file_path] = file_content
        
        state["generated_files"] = generated_files
        state["current_step"] = "code_generated"
        state["progress"] = 65
        
        logger.info(f"✅ 代码生成完成 - 生成文件数: {len(generated_files)}")
        
        return state
    
    async def _generate_file_content(
        self, 
        file_info: Dict[str, Any], 
        requirement: str, 
        architecture: Dict[str, Any],
        tech_stack: List[str],
        directory: str = ""
    ) -> str:
        """生成单个文件内容"""
        
        file_path = f"{directory}/{file_info['name']}" if directory else file_info['name']
        
        prompt = f"""
        生成以下文件的完整代码：

        文件路径：{file_path}
        文件描述：{file_info['description']}
        代码类型：{file_info['content_type']}
        技术栈：{tech_stack}
        
        项目需求：{requirement}
        架构设计：{architecture}
        
        要求：
        1. 生成完整、可执行的代码
        2. 遵循最佳实践和编程规范
        3. 包含必要的注释和文档字符串
        4. 考虑错误处理和边界情况
        5. 确保代码安全，不包含恶意内容
        6. 不要包含Markdown格式，直接返回纯代码
        
        请生成完整的文件内容：
        """
        
        try:
            if self.model is None:
                # 使用简化的代码生成
                code_content = self._simple_code_generation(file_info, requirement, directory)
            else:
                response = await self.model.ainvoke([HumanMessage(content=prompt)])
                code_content = response.content
            
            # 安全检查生成的代码
            is_safe, _, security_issues = await self.security_service.check_generated_code(code_content)
            
            if not is_safe:
                logger.warning(f"⚠️ 生成的代码存在安全风险: {file_path}")
                # 尝试清理代码
                code_content = await self.security_service.sanitize_code(code_content)
            
            return code_content
            
        except Exception as e:
            logger.error(f"❌ 文件生成失败 {file_path}: {str(e)}")
            return f"# {file_info['description']}\n# 生成失败: {str(e)}\n"
    
    def _simple_code_generation(self, file_info: Dict[str, Any], requirement: str, directory: str = "") -> str:
        """简化的代码生成（当AI模型不可用时）"""
        
        file_name = file_info["name"]
        description = file_info["description"]
        content_type = file_info["content_type"]
        
        # 基于文件类型生成基础代码
        if file_name == "main.py":
            return f'''"""
{description}
基于需求生成的主应用文件
需求：{requirement[:100]}...
"""

from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

@app.route('/')
def index():
    """主页"""
    return render_template('index.html')

@app.route('/api/data')
def get_data():
    """API接口示例"""
    return jsonify({{"message": "Hello from API", "status": "success"}})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
'''
        
        elif file_name.endswith('.html'):
            return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{description}</title>
    <link rel="stylesheet" href="/static/style.css">
</head>
<body>
    <div class="container">
        <h1>欢迎使用项目</h1>
        <p>这是基于需求自动生成的页面</p>
        <div id="content">
            <!-- 内容区域 -->
        </div>
    </div>
    <script src="/static/script.js"></script>
</body>
</html>
'''
        
        elif file_name.endswith('.css'):
            return f'''/* {description} */
/* 基于需求自动生成的样式文件 */

* {{
    margin: 0;
    padding: 0; 
    box-sizing: border-box;
}}

body {{
    font-family: 'Microsoft YaHei', Arial, sans-serif;
    line-height: 1.6;
    color: #333;
    background-color: #f4f4f4;
}}

.container {{
    max-width: 1200px;
    margin: 0 auto;
    padding: 20px;
    background: white;
    border-radius: 8px;
    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
}}

h1 {{
    color: #2c3e50;
    margin-bottom: 20px;
    text-align: center;
}}

.btn {{
    display: inline-block;
    padding: 10px 20px;
    background: #3498db;
    color: white;
    text-decoration: none;
    border-radius: 5px;
    transition: background 0.3s;
}}

.btn:hover {{
    background: #2980b9;
}}
'''
        
        elif file_name.endswith('.js'):
            return f'''// {description}
// 基于需求自动生成的JavaScript文件

document.addEventListener('DOMContentLoaded', function() {{
    console.log('应用已加载');
    
    // 初始化应用
    initApp();
}});

function initApp() {{
    // 应用初始化逻辑
    setupEventListeners();
    loadData();
}}

function setupEventListeners() {{
    // 设置事件监听器
    const buttons = document.querySelectorAll('.btn');
    buttons.forEach(btn => {{
        btn.addEventListener('click', handleButtonClick);
    }});
}}

function handleButtonClick(event) {{
    event.preventDefault();
    console.log('按钮被点击', event.target);
}}

async function loadData() {{
    try {{
        const response = await fetch('/api/data');
        const data = await response.json();
        console.log('数据加载成功', data);
    }} catch (error) {{
        console.error('数据加载失败', error);
    }}
}}
'''
        
        elif file_name == "README.md":
            return f'''# 项目说明

## 概述
{description}

基于以下需求自动生成：
{requirement}

## 安装说明

1. 安装依赖
```bash
pip install -r requirements.txt
```

2. 运行应用
```bash
python main.py
```

## 项目结构

```
{directory or "."}/
├── main.py          # 主应用文件
├── requirements.txt # 依赖文件
├── README.md       # 说明文档
├── templates/      # 模板文件
└── static/         # 静态文件
```

## 功能特性

- 基础Web应用框架
- 响应式设计
- API接口支持
- 模块化结构

## 使用说明

1. 启动应用后访问 http://localhost:5000
2. 查看API接口：http://localhost:5000/api/data

## 开发指南

### 添加新功能
1. 在main.py中添加路由
2. 创建对应模板文件
3. 更新样式和脚本

### 自定义配置
根据实际需求修改配置参数

## 许可证

MIT License
'''
        
        elif file_name == "requirements.txt":
            return '''Flask==2.3.3
Jinja2==3.1.2
Werkzeug==2.3.7
requests==2.31.0
python-dotenv==1.0.0
'''
        
        else:
            # 默认Python文件
            return f'''"""
{description}
自动生成的模块文件
"""

class {file_name.replace('.py', '').title()}:
    """
    {description}
    """
    
    def __init__(self):
        """初始化"""
        self.initialized = True
    
    def process(self, data):
        """处理数据"""
        return {{"result": "处理完成", "data": data}}
    
    def validate(self, input_data):
        """验证输入"""
        if not input_data:
            return False, "输入数据为空"
        return True, "验证通过"

# 使用示例
if __name__ == "__main__":
    instance = {file_name.replace('.py', '').title()}()
    result = instance.process({{"test": "data"}})
    print(result)
'''
    
    async def generate_tests(self, state: ProjectState) -> ProjectState:
        """生成测试节点"""
        logger.info(f"🧪 开始测试生成 - 项目ID: {state['project_id']}")
        
        generated_tests = {}
        
        # 为主要Python文件生成测试
        for file_path, file_content in state["generated_files"].items():
            if file_path.endswith(".py") and not file_path.startswith("test_"):
                test_content = await self._generate_test_file(file_path, file_content)
                test_path = f"tests/test_{file_path.replace('/', '_')}"
                generated_tests[test_path] = test_content
        
        state["generated_tests"] = generated_tests
        state["current_step"] = "tests_generated"
        state["progress"] = 75
        
        logger.info(f"✅ 测试生成完成 - 测试文件数: {len(generated_tests)}")
        
        return state
    
    async def _generate_test_file(self, file_path: str, file_content: str) -> str:
        """生成测试文件内容"""
        
        prompt = f"""
        为以下Python文件生成单元测试：

        文件路径：{file_path}
        文件内容：
        ```python
        {file_content}
        ```

        要求：
        1. 使用pytest框架
        2. 测试所有公共方法和函数
        3. 包含边界情况和异常处理测试
        4. 确保测试覆盖率高
        5. 使用合适的测试数据和mock
        
        生成完整的测试文件：
        """
        
        try:
            response = await self.model.ainvoke([HumanMessage(content=prompt)])
            return response.content
        except Exception as e:
            logger.error(f"❌ 测试文件生成失败 {file_path}: {str(e)}")
            return f"# 测试文件生成失败: {str(e)}\n"
    
    async def generate_docs(self, state: ProjectState) -> ProjectState:
        """生成文档节点"""
        logger.info(f"📚 开始文档生成 - 项目ID: {state['project_id']}")
        
        generated_docs = {}
        
        # 生成README.md
        readme_content = await self._generate_readme(state)
        generated_docs["README.md"] = readme_content
        
        # 生成API文档（如果是web应用或API服务）
        if state["project_type"] in ["web_app", "api_service"]:
            api_docs = await self._generate_api_docs(state)
            generated_docs["docs/API.md"] = api_docs
        
        # 生成用户指南
        user_guide = await self._generate_user_guide(state)
        generated_docs["docs/USER_GUIDE.md"] = user_guide
        
        state["generated_docs"] = generated_docs
        state["current_step"] = "docs_generated"
        state["progress"] = 85
        
        logger.info(f"✅ 文档生成完成 - 文档文件数: {len(generated_docs)}")
        
        return state
    
    async def _generate_readme(self, state: ProjectState) -> str:
        """生成README文件"""
        
        prompt = f"""
        为以下项目生成专业的README.md文档：

        项目需求：{state["requirement"]}
        项目类型：{state["project_type"]}
        技术栈：{state["tech_stack"]}
        架构设计：{state["architecture_design"]}

        README应包含：
        1. 项目标题和简介
        2. 功能特性
        3. 技术栈
        4. 安装说明
        5. 使用指南
        6. 项目结构
        7. 开发说明
        8. 贡献指南
        9. 许可证信息

        生成Markdown格式的README：
        """
        
        try:
            response = await self.model.ainvoke([HumanMessage(content=prompt)])
            return response.content
        except Exception as e:
            logger.error(f"❌ README生成失败: {str(e)}")
            return f"# 项目文档\n\n生成失败: {str(e)}\n"
    
    async def _generate_api_docs(self, state: ProjectState) -> str:
        """生成API文档"""
        
        prompt = f"""
        为以下项目生成API文档：

        项目需求：{state["requirement"]}
        架构设计：{state["architecture_design"]}
        生成的代码文件：{list(state["generated_files"].keys())}

        API文档应包含：
        1. API概述
        2. 认证说明
        3. 端点列表和详细说明
        4. 请求/响应示例
        5. 错误代码说明
        6. 限制和最佳实践

        生成Markdown格式的API文档：
        """
        
        try:
            response = await self.model.ainvoke([HumanMessage(content=prompt)])
            return response.content
        except Exception as e:
            logger.error(f"❌ API文档生成失败: {str(e)}")
            return f"# API文档\n\n生成失败: {str(e)}\n"
    
    async def _generate_user_guide(self, state: ProjectState) -> str:
        """生成用户指南"""
        
        prompt = f"""
        为以下项目生成用户使用指南：

        项目需求：{state["requirement"]}
        项目类型：{state["project_type"]}
        核心功能：{state["analyzed_requirements"].get("core_features", [])}

        用户指南应包含：
        1. 快速开始
        2. 主要功能介绍
        3. 操作步骤和截图说明
        4. 常见问题FAQ
        5. 故障排除
        6. 联系支持

        生成Markdown格式的用户指南：
        """
        
        try:
            response = await self.model.ainvoke([HumanMessage(content=prompt)])
            return response.content
        except Exception as e:
            logger.error(f"❌ 用户指南生成失败: {str(e)}")
            return f"# 用户指南\n\n生成失败: {str(e)}\n"
    
    async def generate_configs(self, state: ProjectState) -> ProjectState:
        """生成配置文件节点"""
        logger.info(f"⚙️ 开始配置文件生成 - 项目ID: {state['project_id']}")
        
        config_files = {}
        
        # 生成依赖文件
        dependencies = state["project_structure"].get("dependencies", [])
        config_files["requirements.txt"] = "\n".join(dependencies)
        
        # 生成环境配置
        if state["project_type"] in ["web_app", "api_service"]:
            config_files[".env.example"] = await self._generate_env_config(state)
            config_files["config.py"] = await self._generate_app_config(state)
        
        # 生成Docker配置
        if "Docker" in state["tech_stack"]:
            config_files["Dockerfile"] = await self._generate_dockerfile(state)
            config_files["docker-compose.yml"] = await self._generate_docker_compose(state)
        
        # 生成其他配置文件
        config_files[".gitignore"] = await self._generate_gitignore(state)
        
        state["config_files"] = config_files
        state["current_step"] = "configs_generated"
        state["progress"] = 90
        
        logger.info(f"✅ 配置文件生成完成 - 配置文件数: {len(config_files)}")
        
        return state
    
    async def _generate_env_config(self, state: ProjectState) -> str:
        """生成环境配置文件"""
        
        config_template = f"""# {state["project_type"].upper()} Configuration
DEBUG=True
SECRET_KEY=your-secret-key-here
DATABASE_URL=sqlite:///./app.db

# API Keys (如果需要)
OPENAI_API_KEY=your-openai-key
ANTHROPIC_API_KEY=your-anthropic-key

# Redis (如果使用)
REDIS_URL=redis://localhost:6379/0

# 其他配置
HOST=0.0.0.0
PORT=8000
"""
        return config_template
    
    async def _generate_app_config(self, state: ProjectState) -> str:
        """生成应用配置文件"""
        
        prompt = f"""
        为以下项目生成Python配置管理代码：

        项目类型：{state["project_type"]}
        技术栈：{state["tech_stack"]}

        生成一个config.py文件，包含：
        1. 环境变量读取
        2. 数据库配置
        3. 日志配置
        4. 安全配置
        5. 其他必要配置

        生成完整的Python配置代码：
        """
        
        try:
            response = await self.model.ainvoke([HumanMessage(content=prompt)])
            return response.content
        except Exception as e:
            logger.error(f"❌ 应用配置生成失败: {str(e)}")
            return f"# 配置文件生成失败: {str(e)}\n"
    
    async def _generate_dockerfile(self, state: ProjectState) -> str:
        """生成Dockerfile"""
        
        dockerfile_template = f"""FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["python", "main.py"]
"""
        return dockerfile_template
    
    async def _generate_docker_compose(self, state: ProjectState) -> str:
        """生成docker-compose.yml"""
        
        compose_template = f"""version: '3.8'

services:
  app:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DEBUG=False
    volumes:
      - .:/app
    depends_on:
      - db

  db:
    image: postgres:13
    environment:
      POSTGRES_DB: appdb
      POSTGRES_USER: user
      POSTGRES_PASSWORD: password
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
"""
        return compose_template
    
    async def _generate_gitignore(self, state: ProjectState) -> str:
        """生成.gitignore文件"""
        
        gitignore_template = """# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Environment
.env
.venv
env/
venv/
ENV/

# IDE
.vscode/
.idea/
*.swp
*.swo

# Database
*.db
*.sqlite3

# Logs
*.log
logs/

# OS
.DS_Store
Thumbs.db

# Docker
.dockerignore
"""
        return gitignore_template
    
    async def validate_project(self, state: ProjectState) -> ProjectState:
        """项目验证节点"""
        logger.info(f"✅ 开始项目验证 - 项目ID: {state['project_id']}")
        
        validation_errors = []
        
        # 检查必要文件是否存在
        required_files = ["README.md"]
        for file_name in required_files:
            if file_name not in state["generated_docs"] and file_name not in state["config_files"]:
                validation_errors.append(f"缺少必要文件: {file_name}")
        
        # 检查代码安全性
        for file_path, content in state["generated_files"].items():
            is_safe, _, issues = await self.security_service.check_generated_code(content)
            if not is_safe:
                validation_errors.append(f"文件 {file_path} 存在安全问题: {', '.join(issues)}")
        
        if validation_errors:
            state["errors"].extend(validation_errors)
            logger.warning(f"⚠️ 项目验证发现问题: {len(validation_errors)}个")
        
        state["current_step"] = "project_validated"
        state["progress"] = 95
        
        return state
    
    async def save_project(self, state: ProjectState) -> ProjectState:
        """保存项目节点"""
        logger.info(f"💾 开始保存项目 - 项目ID: {state['project_id']}")
        
        try:
            # 创建项目目录
            project_path = self.projects_dir / str(state["user_id"]) / state["project_id"]
            project_path.mkdir(parents=True, exist_ok=True)
            
            # 保存所有文件
            all_files = {
                **state["generated_files"],
                **state["generated_tests"],
                **state["generated_docs"],
                **state["config_files"]
            }
            
            for file_path, content in all_files.items():
                full_path = project_path / file_path
                full_path.parent.mkdir(parents=True, exist_ok=True)
                
                with open(full_path, 'w', encoding='utf-8') as f:
                    f.write(content)
            
            # 保存项目元数据
            metadata = {
                "project_id": state["project_id"],
                "user_id": state["user_id"],
                "requirement": state["requirement"],
                "project_type": state["project_type"],
                "tech_stack": state["tech_stack"],
                "created_at": state["created_at"].isoformat(),
                "updated_at": datetime.now().isoformat(),
                "file_count": len(all_files),
                "status": "completed"
            }
            
            with open(project_path / "project_metadata.json", 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)
            
            state["current_step"] = "project_saved"
            state["progress"] = 100
            
            logger.info(f"✅ 项目保存完成 - 路径: {project_path}")
            
        except Exception as e:
            logger.error(f"❌ 项目保存失败: {str(e)}")
            state["errors"].append(f"项目保存失败: {str(e)}")
        
        return state
    
    async def generate_project(
        self,
        user_id: int,
        requirement: str,
        project_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """生成项目的主方法"""
        
        project_id = str(uuid.uuid4())
        
        # 初始化项目状态
        initial_state = ProjectState(
            user_id=user_id,
            project_id=project_id,
            requirement=requirement,
            project_type=project_type or "web_app",
            tech_stack=[],
            analyzed_requirements=None,
            project_structure=None,
            architecture_design=None,
            generated_files={},
            generated_tests={},
            generated_docs={},
            config_files={},
            current_step="initialized",
            progress=0,
            errors=[],
            warnings=[],
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        # 创建并运行工作流
        workflow = self.create_workflow()
        
        try:
            if workflow is None:
                # 简化模式：直接运行简化流程
                final_state = await self._simple_project_generation(initial_state)
            else:
                final_state = await workflow.ainvoke(initial_state)
            
            return {
                "success": len(final_state["errors"]) == 0,
                "project_id": project_id,
                "progress": final_state["progress"],
                "current_step": final_state["current_step"],
                "errors": final_state["errors"],
                "warnings": final_state["warnings"],
                "file_count": len(final_state["generated_files"]) + 
                            len(final_state["generated_tests"]) + 
                            len(final_state["generated_docs"]) + 
                            len(final_state["config_files"]),
                "project_type": final_state["project_type"],
                "tech_stack": final_state["tech_stack"]
            }
            
        except Exception as e:
            logger.error(f"❌ 项目生成失败: {str(e)}")
            return {
                "success": False,
                "project_id": project_id,
                "progress": 0,
                "current_step": "failed",
                "errors": [f"项目生成失败: {str(e)}"],
                "warnings": [],
                "file_count": 0
            }
    
    async def _simple_project_generation(self, state: ProjectState) -> ProjectState:
        """简化的项目生成流程（当LangGraph不可用时）"""
        
        logger.info(f"🔧 使用简化模式生成项目 - ID: {state['project_id']}")
        
        try:
            # 1. 需求分析
            state = await self.analyze_requirements(state)
            if state["errors"]:
                return state
            
            # 2. 架构设计
            state = await self.design_architecture(state)
            if state["errors"]:
                return state
            
            # 3. 技术栈选择
            state = await self.select_tech_stack(state)
            if state["errors"]:
                return state
            
            # 4. 项目结构生成
            state = await self.generate_structure(state)
            if state["errors"]:
                return state
            
            # 5. 代码生成
            state = await self.generate_code(state)
            if state["errors"]:
                return state
            
            # 6. 测试生成
            state = await self.generate_tests(state)
            
            # 7. 文档生成
            state = await self.generate_docs(state)
            
            # 8. 配置文件生成
            state = await self.generate_configs(state)
            
            # 9. 项目验证
            state = await self.validate_project(state)
            
            # 10. 保存项目
            state = await self.save_project(state)
            
            logger.info(f"✅ 简化模式项目生成完成 - ID: {state['project_id']}")
            
        except Exception as e:
            logger.error(f"❌ 简化模式项目生成失败: {str(e)}")
            state["errors"].append(f"项目生成失败: {str(e)}")
            state["progress"] = 0
            state["current_step"] = "failed"
        
        return state
    
    def get_project_path(self, user_id: int, project_id: str) -> Path:
        """获取项目路径"""
        return self.projects_dir / str(user_id) / project_id
    
    async def create_project_zip(self, user_id: int, project_id: str) -> Optional[str]:
        """创建项目ZIP文件"""
        
        project_path = self.get_project_path(user_id, project_id)
        
        if not project_path.exists():
            logger.error(f"❌ 项目不存在: {project_path}")
            return None
        
        try:
            zip_path = f"/tmp/{project_id}.zip"
            
            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for file_path in project_path.rglob("*"):
                    if file_path.is_file() and not file_path.name.startswith('.'):
                        arcname = file_path.relative_to(project_path)
                        zipf.write(file_path, arcname)
            
            logger.info(f"✅ 项目ZIP创建完成: {zip_path}")
            return zip_path
            
        except Exception as e:
            logger.error(f"❌ 项目ZIP创建失败: {str(e)}")
            return None


# 全局服务实例
project_generation_service = ProjectGenerationService()