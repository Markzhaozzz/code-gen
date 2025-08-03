"""
代码生成API路由
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field

from ..core.database import get_db
from ..services.auth_service import auth_service
from ..services.code_service import code_service
from ..services.langchain_service import langchain_service

router = APIRouter(prefix="/code", tags=["代码生成"])


class CodeGenerationRequest(BaseModel):
    """代码生成请求"""
    requirement: str = Field(..., description="用户需求描述", min_length=1, max_length=2000)
    language: str = Field("python", description="编程语言")
    style: str = Field("standard", description="代码风格")
    include_tests: bool = Field(False, description="是否包含测试")
    include_docs: bool = Field(True, description="是否包含文档")
    model_provider: str = Field("anthropic", description="模型提供商")
    model_name: str = Field("claude-sonnet-4-20250514", description="模型名称")
    session_id: Optional[int] = Field(None, description="会话ID")


class CodeGenerationResponse(BaseModel):
    """代码生成响应"""
    request_id: int = Field(..., description="请求ID")
    code: str = Field(..., description="生成的代码")
    explanation: str = Field(..., description="代码解释")
    suggestions: List[str] = Field(default=[], description="改进建议")
    language: str = Field(..., description="编程语言")
    generation_time: float = Field(..., description="生成时间(秒)")
    is_valid: bool = Field(..., description="代码是否有效")


class CodeExplanationRequest(BaseModel):
    """代码解释请求"""
    code: str = Field(..., description="待解释的代码", max_length=10000)
    language: str = Field("python", description="编程语言")
    model_provider: str = Field("anthropic", description="模型提供商")
    model_name: str = Field("claude-sonnet-4-20250514", description="模型名称")


class CodeOptimizationRequest(BaseModel):
    """代码优化请求"""
    original_code: str = Field(..., description="原始代码", max_length=10000)
    language: str = Field("python", description="编程语言")
    optimization_target: str = Field("性能和可读性", description="优化目标")
    model_provider: str = Field("anthropic", description="模型提供商")
    model_name: str = Field("claude-sonnet-4-20250514", description="模型名称")


class CodeHistoryResponse(BaseModel):
    """代码历史响应"""
    id: int
    requirement: str
    language: str
    generated_code: str
    explanation: str
    created_at: str
    user_rating: Optional[int]


@router.post("/generate", response_model=CodeGenerationResponse)
async def generate_code(
    request: CodeGenerationRequest,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(auth_service.get_current_user)
):
    """生成代码"""
    
    try:
        # 调用代码生成服务
        result = await code_service.generate_code(
            db=db,
            user_id=current_user.id,
            requirement=request.requirement,
            language=request.language,
            style=request.style,
            include_tests=request.include_tests,
            include_docs=request.include_docs,
            model_provider=request.model_provider,
            model_name=request.model_name,
            session_id=request.session_id
        )
        
        return CodeGenerationResponse(
            request_id=result["request_id"],
            code=result["code"],
            explanation=result["explanation"],
            suggestions=result["suggestions"],
            language=request.language,
            generation_time=result["generation_time"],
            is_valid=result["is_valid"]
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"代码生成失败: {str(e)}"
        )


@router.post("/explain")
async def explain_code(
    request: CodeExplanationRequest,
    current_user = Depends(auth_service.get_current_user)
):
    """解释代码"""
    
    try:
        explanation = await langchain_service.explain_code(
            code=request.code,
            language=request.language,
            model_provider=request.model_provider,
            model_name=request.model_name
        )
        
        return {"explanation": explanation}
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"代码解释失败: {str(e)}"
        )


@router.post("/optimize", response_model=CodeGenerationResponse)
async def optimize_code(
    request: CodeOptimizationRequest,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(auth_service.get_current_user)
):
    """优化代码"""
    
    try:
        result = await langchain_service.optimize_code(
            original_code=request.original_code,
            language=request.language,
            optimization_target=request.optimization_target,
            model_provider=request.model_provider,
            model_name=request.model_name
        )
        
        # 保存优化记录到数据库
        optimization_request = await code_service.create_code_request(
            db=db,
            user_id=current_user.id,
            requirement=f"优化代码: {request.optimization_target}",
            language=request.language,
            model_provider=request.model_provider,
            model_name=request.model_name
        )
        
        generated_code = await code_service.save_generated_code(
            db=db,
            request_id=optimization_request.id,
            generated_code=result.code,
            explanation=result.explanation,
            suggestions=result.suggestions,
            generation_time=0.0,
            is_valid=True
        )
        
        return CodeGenerationResponse(
            request_id=optimization_request.id,
            code=result.code,
            explanation=result.explanation,
            suggestions=result.suggestions,
            language=request.language,
            generation_time=0.0,
            is_valid=True
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"代码优化失败: {str(e)}"
        )


@router.get("/history", response_model=List[CodeHistoryResponse])
async def get_code_history(
    limit: int = 20,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(auth_service.get_current_user)
):
    """获取代码生成历史"""
    
    try:
        history = await code_service.get_user_code_history(
            db=db,
            user_id=current_user.id,
            limit=limit,
            offset=offset
        )
        
        return [
            CodeHistoryResponse(
                id=item.id,
                requirement=item.requirement,
                language=item.programming_language,
                generated_code=item.generated_codes[0].generated_code if item.generated_codes else "",
                explanation=item.generated_codes[0].explanation if item.generated_codes else "",
                created_at=item.created_at.isoformat(),
                user_rating=item.generated_codes[0].user_rating if item.generated_codes else None
            )
            for item in history
        ]
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取历史记录失败: {str(e)}"
        )


@router.post("/rate/{request_id}")
async def rate_generated_code(
    request_id: int,
    rating: int = Field(..., ge=1, le=5, description="评分 1-5"),
    feedback: Optional[str] = Field(None, description="用户反馈"),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(auth_service.get_current_user)
):
    """为生成的代码评分"""
    
    try:
        await code_service.rate_generated_code(
            db=db,
            request_id=request_id,
            user_id=current_user.id,
            rating=rating,
            feedback=feedback
        )
        
        return {"message": "评分成功"}
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"评分失败: {str(e)}"
        ) 