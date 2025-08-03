"""
基于最新LangGraph v0.3的项目生成服务
"""
import os
import json
import uuid
import asyncio
from datetime import datetime
from typing import Dict, List, Optional, Any, TypedDict, Annotated
from pathlib import Path

try:
    from langgraph.graph import StateGraph, END
    from langgraph.graph.message import add_messages
    from langgraph.checkpoint.memory import MemorySaver
    from langchain_core.messages import HumanMessage, SystemMessage, BaseMessage
    from langchain_anthropic import ChatAnthropic
    from langchain_core.prompts import ChatPromptTemplate
    LANGGRAPH_AVAILABLE = True
except ImportError as e:
    print(f"LangGraph导入失败: {e}")
    StateGraph = None
    END = "END"
    add_messages = None
    MemorySaver = None
    HumanMessage = None
    SystemMessage = None
    BaseMessage = None
    ChatAnthropic = None
    ChatPromptTemplate = None
    LANGGRAPH_AVAILABLE = False

from pydantic import BaseModel, Field

from ..core.config import settings
from ..core.logging import get_logger
from .security_service import SecurityService

logger = get_logger(__name__)


class ProjectState(TypedDict):
    """项目生成状态 - 使用最新的TypedDict语法"""
    user_id: int
    project_id: str
    requirement: str
    project_type: str
    
    # 消息列表，使用add_messages进行累加
    messages: Annotated[List[BaseMessage], add_messages]
    
    # 生成步骤状态
    current_step: str
    progress: int
    
    # 分析结果
    analyzed_requirements: Optional[Dict[str, Any]]
    project_structure: Optional[Dict[str, Any]]
    tech_stack: List[str]
    
    # 生成的文件内容
    generated_files: Dict[str, str]
    
    # 错误和警告
    errors: List[str]
    warnings: List[str]


class LangGraphProjectService:
    """基于最新LangGraph的项目生成服务"""
    
    def __init__(self):
        self.security_service = SecurityService()
        
        if not LANGGRAPH_AVAILABLE:
            logger.error("❌ LangGraph不可用，请安装最新版本的LangGraph")
            self.model = None
            self.graph = None
            return
        
        # 初始化Claude模型
        try:
            self.model = ChatAnthropic(
                model="claude-3-5-sonnet-20241022",
                api_key=settings.ANTHROPIC_API_KEY,
                temperature=0.1,
                max_tokens=4000
            )
            logger.info("✅ Claude模型初始化成功")
        except Exception as e:
            logger.error(f"❌ Claude模型初始化失败: {e}")
            self.model = None
        
        # 项目存储目录
        self.projects_dir = Path(settings.PROJECTS_DIR)
        self.projects_dir.mkdir(exist_ok=True)
        
        # 创建检查点存储器
        self.checkpointer = MemorySaver()
        
        # 构建工作流
        self.graph = self._build_workflow()
    
    def _build_workflow(self) -> Optional[Any]:
        """构建LangGraph工作流"""
        
        if not LANGGRAPH_AVAILABLE or not self.model:
            return None
        
        try:
            # 创建状态图
            workflow = StateGraph(ProjectState)
            
            # 添加节点
            workflow.add_node("analyze_requirements", self._analyze_requirements)
            workflow.add_node("design_structure", self._design_structure)
            workflow.add_node("generate_files", self._generate_files)
            workflow.add_node("finalize_project", self._finalize_project)
            
            # 设置边
            workflow.set_entry_point("analyze_requirements")
            workflow.add_edge("analyze_requirements", "design_structure")
            workflow.add_edge("design_structure", "generate_files")
            workflow.add_edge("generate_files", "finalize_project")
            workflow.add_edge("finalize_project", END)
            
            # 编译图
            graph = workflow.compile(checkpointer=self.checkpointer)
            
            logger.info("✅ LangGraph工作流构建成功")
            return graph
            
        except Exception as e:
            logger.error(f"❌ LangGraph工作流构建失败: {e}")
            return None
    
    async def _analyze_requirements(self, state: ProjectState) -> Dict[str, Any]:
        """分析需求节点"""
        logger.info(f"🔍 开始需求分析 - 项目: {state['project_id']}")
        
        # 安全检查
        is_safe, _, issues = await self.security_service.check_input_security(
            state["requirement"]
        )
        
        if not is_safe:
            return {
                "errors": state["errors"] + [f"安全检查失败: {', '.join(issues)}"],
                "current_step": "failed",
                "progress": 0
            }
        
        # 构建提示词
        prompt = ChatPromptTemplate.from_messages([
            SystemMessage(content="""你是一个专业的软件项目分析师。
分析用户的项目需求，返回结构化的分析结果。

请返回JSON格式的分析结果：
{
    "project_type": "项目类型(web_app/desktop_app/api_service/data_analysis)",
    "core_features": ["核心功能列表"],
    "complexity": "复杂度(simple/medium/complex)",
    "estimated_files": 预估文件数量,
    "tech_recommendations": ["技术栈推荐"],
    "key_components": ["主要组件"]
}"""),
            HumanMessage(content=f"请分析以下项目需求：\n\n{state['requirement']}")
        ])
        
        try:
            # 调用模型
            messages = prompt.format_messages()
            response = await self.model.ainvoke(messages)
            
            # 解析响应
            try:
                analysis = json.loads(response.content)
            except json.JSONDecodeError:
                # 如果JSON解析失败，使用简化分析
                analysis = {
                    "project_type": "web_app",
                    "core_features": ["基础功能"],
                    "complexity": "medium",
                    "estimated_files": 10,
                    "tech_recommendations": ["Python", "FastAPI"],
                    "key_components": ["API", "前端"]
                }
            
            return {
                "analyzed_requirements": analysis,
                "project_type": analysis.get("project_type", "web_app"),
                "tech_stack": analysis.get("tech_recommendations", ["Python"]),
                "current_step": "requirements_analyzed",
                "progress": 25,
                "messages": [HumanMessage(content=f"需求分析完成：{analysis}")]
            }
            
        except Exception as e:
            logger.error(f"❌ 需求分析失败: {e}")
            return {
                "errors": state["errors"] + [f"需求分析失败: {str(e)}"],
                "current_step": "failed",
                "progress": 0
            }
    
    async def _design_structure(self, state: ProjectState) -> Dict[str, Any]:
        """设计项目结构节点"""
        logger.info(f"🏗️ 开始结构设计 - 项目: {state['project_id']}")
        
        if not state.get("analyzed_requirements"):
            return {
                "errors": state["errors"] + ["需求分析结果不存在"],
                "current_step": "failed"
            }
        
        analysis = state["analyzed_requirements"]
        project_type = state["project_type"]
        
        # 构建提示词
        prompt = ChatPromptTemplate.from_messages([
            SystemMessage(content="""你是一个项目架构师。
基于需求分析结果，设计详细的项目文件结构。

返回JSON格式的项目结构：
{
    "directories": {
        "目录名": ["文件1.py", "文件2.js"],
        "static": ["style.css", "script.js"]
    },
    "root_files": ["main.py", "requirements.txt", "README.md"],
    "entry_point": "main.py",
    "dependencies": ["package1", "package2"]
}"""),
            HumanMessage(content=f"""基于以下分析结果设计项目结构：
项目类型：{project_type}
需求分析：{analysis}
技术栈：{state['tech_stack']}""")
        ])
        
        try:
            messages = prompt.format_messages()
            response = await self.model.ainvoke(messages)
            
            try:
                structure = json.loads(response.content)
            except json.JSONDecodeError:
                # 默认结构
                structure = {
                    "directories": {
                        "src": ["main.py", "utils.py"],
                        "static": ["style.css", "script.js"],
                        "templates": ["index.html"]
                    },
                    "root_files": ["main.py", "requirements.txt", "README.md"],
                    "entry_point": "main.py",
                    "dependencies": ["fastapi", "uvicorn"]
                }
            
            return {
                "project_structure": structure,
                "current_step": "structure_designed",
                "progress": 50,
                "messages": [HumanMessage(content=f"项目结构设计完成：{structure}")]
            }
            
        except Exception as e:
            logger.error(f"❌ 结构设计失败: {e}")
            return {
                "errors": state["errors"] + [f"结构设计失败: {str(e)}"],
                "current_step": "failed"
            }
    
    async def _generate_files(self, state: ProjectState) -> Dict[str, Any]:
        """生成文件内容节点"""
        logger.info(f"💻 开始文件生成 - 项目: {state['project_id']}")
        
        if not state.get("project_structure"):
            return {
                "errors": state["errors"] + ["项目结构不存在"],
                "current_step": "failed"
            }
        
        structure = state["project_structure"]
        generated_files = {}
        
        # 生成根目录文件
        for filename in structure.get("root_files", []):
            content = await self._generate_file_content(
                filename, state["requirement"], state["project_type"]
            )
            generated_files[filename] = content
        
        # 生成目录文件
        for dirname, files in structure.get("directories", {}).items():
            for filename in files:
                content = await self._generate_file_content(
                    filename, state["requirement"], state["project_type"], dirname
                )
                generated_files[f"{dirname}/{filename}"] = content
        
        return {
            "generated_files": generated_files,
            "current_step": "files_generated",
            "progress": 75,
            "messages": [HumanMessage(content=f"文件生成完成，共{len(generated_files)}个文件")]
        }
    
    async def _generate_file_content(self, filename: str, requirement: str, 
                                   project_type: str, dirname: str = "") -> str:
        """生成单个文件内容"""
        
        file_path = f"{dirname}/{filename}" if dirname else filename
        
        # 根据文件类型生成不同的内容
        if filename.endswith('.py'):
            return self._generate_python_file(filename, requirement, project_type)
        elif filename.endswith('.html'):
            return self._generate_html_file(filename, requirement)
        elif filename.endswith('.css'):
            return self._generate_css_file(filename, requirement)
        elif filename.endswith('.js'):
            return self._generate_js_file(filename, requirement)
        elif filename == 'README.md':
            return self._generate_readme(requirement, project_type)
        elif filename == 'requirements.txt':
            return self._generate_requirements(project_type)
        else:
            return f"# {filename}\n# 基于需求生成的文件\n# 需求：{requirement[:100]}...\n"
    
    def _generate_python_file(self, filename: str, requirement: str, project_type: str) -> str:
        """生成Python文件内容"""
        if filename == 'main.py':
            return f'''"""
{filename} - 项目主入口
基于需求：{requirement[:100]}...
"""

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

app = FastAPI(title="AI生成的项目", description="基于自然语言需求生成")

# 静态文件和模板
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    """主页"""
    return templates.TemplateResponse("index.html", {{"request": request}})

@app.get("/api/health")
async def health_check():
    """健康检查"""
    return {{"status": "healthy", "message": "服务运行正常"}}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
'''
        else:
            return f'''"""
{filename} - 项目模块
"""

class {filename.replace('.py', '').title()}Service:
    """业务服务类"""
    
    def __init__(self):
        self.initialized = True
    
    async def process(self, data):
        """处理业务逻辑"""
        return {{"result": "处理成功", "data": data}}
    
    def validate(self, data):
        """数据验证"""
        return True, "验证通过"

# 服务实例
{filename.replace('.py', '_service')} = {filename.replace('.py', '').title()}Service()
'''
    
    def _generate_html_file(self, filename: str, requirement: str) -> str:
        """生成HTML文件内容"""
        return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI生成的项目</title>
    <link rel="stylesheet" href="/static/style.css">
</head>
<body>
    <div class="container">
        <header>
            <h1>🚀 AI生成的项目</h1>
            <p>基于需求自动生成：{requirement[:100]}...</p>
        </header>
        
        <main>
            <section class="feature-section">
                <h2>主要功能</h2>
                <div class="features">
                    <div class="feature-card">
                        <h3>功能模块1</h3>
                        <p>核心业务功能实现</p>
                    </div>
                    <div class="feature-card">
                        <h3>功能模块2</h3>
                        <p>用户交互界面</p>
                    </div>
                </div>
            </section>
        </main>
        
        <footer>
            <p>© 2025 AI项目生成器</p>
        </footer>
    </div>
    
    <script src="/static/script.js"></script>
</body>
</html>'''
    
    def _generate_css_file(self, filename: str, requirement: str) -> str:
        """生成CSS文件内容"""
        return '''/* AI生成的样式文件 */

* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: 'Microsoft YaHei', 'PingFang SC', Arial, sans-serif;
    line-height: 1.6;
    color: #333;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    min-height: 100vh;
}

.container {
    max-width: 1200px;
    margin: 0 auto;
    padding: 20px;
    background: white;
    min-height: 100vh;
    box-shadow: 0 0 20px rgba(0,0,0,0.1);
}

header {
    text-align: center;
    margin-bottom: 40px;
    padding: 40px 0;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    border-radius: 10px;
}

header h1 {
    font-size: 2.5em;
    margin-bottom: 10px;
}

.feature-section {
    margin: 40px 0;
}

.features {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
    gap: 20px;
    margin-top: 20px;
}

.feature-card {
    padding: 20px;
    background: #f8f9fa;
    border-radius: 8px;
    border-left: 4px solid #667eea;
    transition: transform 0.3s ease;
}

.feature-card:hover {
    transform: translateY(-5px);
}

footer {
    text-align: center;
    margin-top: 40px;
    padding: 20px;
    border-top: 1px solid #eee;
    color: #666;
}'''
    
    def _generate_js_file(self, filename: str, requirement: str) -> str:
        """生成JavaScript文件内容"""
        return '''// AI生成的JavaScript文件

document.addEventListener('DOMContentLoaded', function() {
    console.log('🚀 AI生成的项目已加载');
    
    // 初始化应用
    initializeApp();
    
    // 添加交互功能
    addInteractionHandlers();
});

function initializeApp() {
    // 检查API健康状态
    checkApiHealth();
    
    // 初始化UI组件
    initializeUI();
}

async function checkApiHealth() {
    try {
        const response = await fetch('/api/health');
        const data = await response.json();
        
        if (data.status === 'healthy') {
            console.log('✅ API服务正常');
        }
    } catch (error) {
        console.error('❌ API连接失败:', error);
    }
}

function initializeUI() {
    // 添加动画效果
    const cards = document.querySelectorAll('.feature-card');
    cards.forEach((card, index) => {
        card.style.animationDelay = `${index * 0.2}s`;
        card.classList.add('fade-in');
    });
}

function addInteractionHandlers() {
    // 为功能卡片添加点击事件
    const cards = document.querySelectorAll('.feature-card');
    cards.forEach(card => {
        card.addEventListener('click', function() {
            console.log('功能卡片被点击:', this.querySelector('h3').textContent);
        });
    });
}

// 工具函数
function showMessage(message, type = 'info') {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message message-${type}`;
    messageDiv.textContent = message;
    
    document.body.appendChild(messageDiv);
    
    setTimeout(() => {
        messageDiv.remove();
    }, 3000);
}'''
    
    def _generate_readme(self, requirement: str, project_type: str) -> str:
        """生成README文件"""
        return f'''# 🚀 AI生成的项目

> 基于自然语言需求自动生成的{project_type}项目

## 📋 项目需求

{requirement}

## 🏗️ 项目结构

```
├── main.py              # 主应用入口
├── src/                 # 源代码目录
├── static/             # 静态文件
│   ├── style.css       # 样式文件
│   └── script.js       # 脚本文件
├── templates/          # 模板文件
│   └── index.html      # 主页模板
├── requirements.txt    # 依赖包列表
└── README.md          # 项目文档
```

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 运行应用

```bash
python main.py
```

### 3. 访问应用

打开浏览器访问：http://localhost:8000

## 📚 主要功能

- ✅ Web界面
- ✅ API接口
- ✅ 响应式设计
- ✅ 模块化架构

## 🛠️ 技术栈

- **后端**: FastAPI
- **前端**: HTML + CSS + JavaScript
- **部署**: Uvicorn

## 📝 API文档

启动应用后访问：http://localhost:8000/docs

## 🤝 贡献

欢迎提交Issue和Pull Request！

## 📄 许可证

MIT License

---

*本项目由AI自动生成 - {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}*
'''
    
    def _generate_requirements(self, project_type: str) -> str:
        """生成requirements.txt文件"""
        base_requirements = [
            "fastapi>=0.104.0",
            "uvicorn[standard]>=0.24.0",
            "jinja2>=3.1.0",
            "python-multipart>=0.0.6"
        ]
        
        if project_type == "data_analysis":
            base_requirements.extend([
                "pandas>=2.0.0",
                "numpy>=1.24.0",
                "matplotlib>=3.7.0"
            ])
        elif project_type == "machine_learning":
            base_requirements.extend([
                "scikit-learn>=1.3.0",
                "torch>=2.0.0",
                "transformers>=4.30.0"
            ])
        
        return "\n".join(base_requirements)
    
    async def _finalize_project(self, state: ProjectState) -> Dict[str, Any]:
        """完成项目节点"""
        logger.info(f"✅ 完成项目 - 项目: {state['project_id']}")
        
        try:
            # 创建项目目录
            project_path = self.projects_dir / str(state["user_id"]) / state["project_id"]
            project_path.mkdir(parents=True, exist_ok=True)
            
            # 保存所有文件
            for file_path, content in state["generated_files"].items():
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
                "created_at": datetime.now().isoformat(),
                "file_count": len(state["generated_files"]),
                "status": "completed"
            }
            
            with open(project_path / "project_metadata.json", 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)
            
            return {
                "current_step": "completed",
                "progress": 100,
                "messages": [HumanMessage(content=f"项目生成完成！文件保存在: {project_path}")]
            }
            
        except Exception as e:
            logger.error(f"❌ 项目完成失败: {e}")
            return {
                "errors": state["errors"] + [f"项目完成失败: {str(e)}"],
                "current_step": "failed"
            }
    
    async def generate_project(self, user_id: int, requirement: str, 
                             project_type: str = "web_app") -> Dict[str, Any]:
        """生成项目的主方法"""
        
        if not self.graph:
            return {
                "success": False,
                "error": "LangGraph不可用",
                "project_id": None
            }
        
        project_id = str(uuid.uuid4())
        
        # 初始化状态
        initial_state = {
            "user_id": user_id,
            "project_id": project_id,
            "requirement": requirement,
            "project_type": project_type,
            "messages": [],
            "current_step": "initialized",
            "progress": 0,
            "analyzed_requirements": None,
            "project_structure": None,
            "tech_stack": [],
            "generated_files": {},
            "errors": [],
            "warnings": []
        }
        
        # 创建配置
        config = {"configurable": {"thread_id": f"project_{project_id}"}}
        
        try:
            # 运行工作流
            logger.info(f"🚀 开始生成项目: {project_id}")
            final_state = await self.graph.ainvoke(initial_state, config)
            
            return {
                "success": len(final_state.get("errors", [])) == 0,
                "project_id": project_id,
                "progress": final_state.get("progress", 0),
                "current_step": final_state.get("current_step", "unknown"),
                "errors": final_state.get("errors", []),
                "warnings": final_state.get("warnings", []),
                "file_count": len(final_state.get("generated_files", {})),
                "project_type": final_state.get("project_type", project_type),
                "tech_stack": final_state.get("tech_stack", [])
            }
            
        except Exception as e:
            logger.error(f"❌ 项目生成失败: {e}")
            return {
                "success": False,
                "project_id": project_id,
                "error": f"项目生成失败: {str(e)}",
                "progress": 0,
                "current_step": "failed",
                "errors": [str(e)],
                "warnings": [],
                "file_count": 0
            }
    
    def get_project_path(self, user_id: int, project_id: str) -> Path:
        """获取项目路径"""
        return self.projects_dir / str(user_id) / project_id


# 全局服务实例
langgraph_project_service = LangGraphProjectService()