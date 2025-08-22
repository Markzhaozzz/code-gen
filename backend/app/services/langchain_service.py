"""
LangChain集成服务 - 大模型调用管理
"""
import hashlib
import time
from typing import Dict, List, Optional, Any
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate, PromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field

from ..core.config import settings
try:
    from ..core.database import get_redis
except ImportError:
    from ..core.database_simple import get_cache as get_redis


class CodeGenerationOutput(BaseModel):
    """代码生成输出模型"""
    code: str = Field(description="生成的代码")
    explanation: str = Field(description="代码解释")
    suggestions: List[str] = Field(default=[], description="改进建议")


class LangChainService:
    """LangChain服务管理器"""
    
    def __init__(self):
        self.models: Dict[str, Any] = {}
        self.prompt_templates = self._load_prompt_templates()
        self.output_parser = PydanticOutputParser(pydantic_object=CodeGenerationOutput)
        
    def _load_prompt_templates(self) -> Dict[str, ChatPromptTemplate]:
        """加载提示词模板"""
        
        # 代码生成模板
        code_generation_template = ChatPromptTemplate.from_messages([
            SystemMessage(content="""你是一个专业的代码生成助手。请根据用户需求生成高质量、可执行的代码。

要求：
1. 代码要符合最佳实践和编程规范
2. 包含必要的注释和文档
3. 考虑错误处理和边界情况
4. 如果需要，提供使用示例

请按照以下JSON格式回复：
{format_instructions}"""),
            HumanMessage(content="""
用户需求：{requirement}
编程语言：{language}
代码风格：{style}
是否包含测试：{include_tests}
是否包含文档：{include_docs}

请生成相应的代码。
""")
        ])
        
        # 代码解释模板
        code_explanation_template = ChatPromptTemplate.from_messages([
            SystemMessage(content="""你是一个专业的代码分析师。请详细分析给定的代码，提供清晰的解释。

请说明：
1. 代码的主要功能和用途
2. 关键算法和逻辑流程
3. 重要的数据结构和变量
4. 可能的改进点和优化建议
5. 潜在的问题或风险"""),
            HumanMessage(content="""
请分析以下代码：

```{language}
{code}
```

请提供详细的代码解释。
""")
        ])
        
        # 代码优化模板
        code_optimization_template = ChatPromptTemplate.from_messages([
            SystemMessage(content="""你是一个代码优化专家。请分析给定代码并提供优化建议。

优化方向：
1. 性能优化（时间复杂度、空间复杂度）
2. 代码可读性和维护性
3. 安全性改进
4. 最佳实践应用

请按照以下JSON格式回复：
{format_instructions}"""),
            HumanMessage(content="""
原始代码：
```{language}
{original_code}
```

优化目标：{optimization_target}

请提供优化后的代码和详细说明。
""")
        ])
        
        return {
            'code_generation': code_generation_template,
            'code_explanation': code_explanation_template, 
            'code_optimization': code_optimization_template
        }
    
    def get_model(self, provider: str = "anthropic", model_name: str = "claude-sonnet-4-20250514"):
        """获取指定的模型实例"""
        model_key = f"{provider}:{model_name}"
        
        if model_key not in self.models:
            if provider == "openai":
                self.models[model_key] = ChatOpenAI(
                    model=model_name,
                    api_key=settings.OPENAI_API_KEY,
                    temperature=0.1,
                    max_tokens=2048
                )
            elif provider == "anthropic":
                self.models[model_key] = ChatAnthropic(
                    model=model_name,
                    api_key=settings.ANTHROPIC_API_KEY,
                    temperature=0.1,
                    max_tokens=2048
                )
            elif provider == "doubao":
                # 使用 OpenAI 兼容接口（ChatOpenAI），但指向 Ark v3
                self.models[model_key] = ChatOpenAI(
                    model=model_name,
                    api_key=(settings.ARK_API_KEY or settings.OPENAI_API_KEY),
                    base_url=getattr(settings, "ARK_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3"),
                    temperature=0.1,
                    max_tokens=2048,
                )
            else:
                raise ValueError(f"不支持的模型提供商: {provider}")
        
        return self.models[model_key]
    
    async def generate_code(
        self,
        requirement: str,
        language: str = "python",
        style: str = "standard",
        include_tests: bool = False,
        include_docs: bool = True,
        model_provider: str = "anthropic",
        model_name: str = "claude-sonnet-4-20250514"
    ) -> CodeGenerationOutput:
        """生成代码"""
        
        # 检查缓存
        cache_key = self._generate_cache_key(
            requirement, language, model_name, style, include_tests, include_docs
        )
        
        cached_result = await self._get_from_cache(cache_key)
        if cached_result:
            return cached_result
        
        # 获取模型
        model = self.get_model(provider=model_provider, model_name=model_name)
        
        # 构建提示词
        prompt = self.prompt_templates['code_generation'].partial(
            format_instructions=self.output_parser.get_format_instructions()
        )
        
        # 生成代码
        start_time = time.time()
        
        messages = prompt.format_messages(
            requirement=requirement,
            language=language,
            style=style,
            include_tests="是" if include_tests else "否",
            include_docs="是" if include_docs else "否"
        )
        
        response = await model.agenerate([messages])
        
        generation_time = time.time() - start_time
        
        # 解析输出
        try:
            result = self.output_parser.parse(response.generations[0][0].text)
        except Exception as e:
            # 如果解析失败，返回原始文本
            result = CodeGenerationOutput(
                code=response.generations[0][0].text,
                explanation="代码生成完成",
                suggestions=[]
            )
        
        # 缓存结果
        await self._cache_result(cache_key, result)
        
        return result
    
    async def explain_code(
        self,
        code: str,
        language: str = "python",
        model_provider: str = "anthropic",
        model_name: str = "claude-sonnet-4-20250514"
    ) -> str:
        """解释代码"""
        
        model = self.get_model(provider=model_provider, model_name=model_name)
        prompt = self.prompt_templates['code_explanation']
        
        messages = prompt.format_messages(
            code=code,
            language=language
        )
        
        response = await model.agenerate([messages])
        return response.generations[0][0].text
    
    async def optimize_code(
        self,
        original_code: str,
        language: str = "python",
        optimization_target: str = "性能和可读性",
        model_provider: str = "anthropic", 
        model_name: str = "claude-sonnet-4-20250514"
    ) -> CodeGenerationOutput:
        """优化代码"""
        
        model = self.get_model(provider=model_provider, model_name=model_name)
        prompt = self.prompt_templates['code_optimization'].partial(
            format_instructions=self.output_parser.get_format_instructions()
        )
        
        messages = prompt.format_messages(
            original_code=original_code,
            language=language,
            optimization_target=optimization_target
        )
        
        response = await model.agenerate([messages])
        
        try:
            result = self.output_parser.parse(response.generations[0][0].text)
        except Exception as e:
            result = CodeGenerationOutput(
                code=original_code,
                explanation="代码优化失败",
                suggestions=["请检查输入代码格式"]
            )
        
        return result
    
    def _generate_cache_key(self, *args) -> str:
        """生成缓存键"""
        content = "|".join(str(arg) for arg in args)
        return hashlib.md5(content.encode()).hexdigest()
    
    async def _get_from_cache(self, cache_key: str) -> Optional[CodeGenerationOutput]:
        """从缓存获取结果"""
        if not settings.ENABLE_CACHE:
            return None
            
        redis_client = await get_redis()
        cached_data = await redis_client.get(f"codegen:{cache_key}")
        
        if cached_data:
            import json
            data = json.loads(cached_data)
            return CodeGenerationOutput(**data)
        
        return None
    
    async def _cache_result(self, cache_key: str, result: CodeGenerationOutput):
        """缓存结果"""
        if not settings.ENABLE_CACHE:
            return
            
        redis_client = await get_redis()
        import json
        
        await redis_client.setex(
            f"codegen:{cache_key}",
            settings.CACHE_TTL,
            json.dumps(result.dict())
        )


# 全局服务实例
langchain_service = LangChainService() 