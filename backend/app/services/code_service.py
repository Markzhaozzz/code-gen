"""
代码生成业务服务
"""
import time
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from sqlalchemy.orm import selectinload

from ..models.code import CodeRequest, GeneratedCode
from ..models.user import User
from ..services.langchain_service import langchain_service
from ..services.user_service import user_service


class CodeService:
    """代码生成业务服务类"""
    
    async def generate_code(
        self,
        db: AsyncSession,
        user_id: int,
        requirement: str,
        language: str = "python",
        style: str = "standard",
        include_tests: bool = False,
        include_docs: bool = True,
        model_provider: str = "anthropic",
        model_name: str = "claude-sonnet-4-20250514",
        session_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """生成代码的完整流程"""
        
        # 检查用户API配额
        user = await user_service.get_user_by_id(db, user_id)
        if not user or user.api_quota <= 0:
            raise Exception("API配额不足")
        
        # 创建代码请求记录
        code_request = await self.create_code_request(
            db=db,
            user_id=user_id,
            requirement=requirement,
            language=language,
            style=style,
            include_tests=include_tests,
            include_docs=include_docs,
            model_provider=model_provider,
            model_name=model_name,
            session_id=session_id
        )
        
        try:
            # 更新请求状态为处理中
            code_request.status = "processing"
            await db.commit()
            
            # 调用LangChain服务生成代码
            start_time = time.time()
            
            result = await langchain_service.generate_code(
                requirement=requirement,
                language=language,
                style=style,
                include_tests=include_tests,
                include_docs=include_docs,
                model_provider=model_provider,
                model_name=model_name
            )
            
            generation_time = time.time() - start_time
            
            # 代码质量检查
            is_valid, errors = await self._validate_code(result.code, language)
            
            # 保存生成结果
            generated_code = await self.save_generated_code(
                db=db,
                request_id=code_request.id,
                generated_code=result.code,
                explanation=result.explanation,
                suggestions=result.suggestions,
                generation_time=generation_time,
                is_valid=is_valid,
                syntax_errors=errors
            )
            
            # 减少用户API配额
            await user_service.decrease_api_quota(db, user_id, 1)
            
            # 更新请求状态为完成
            code_request.status = "completed"
            await db.commit()
            
            return {
                "request_id": code_request.id,
                "code": result.code,
                "explanation": result.explanation,
                "suggestions": result.suggestions,
                "generation_time": generation_time,
                "is_valid": is_valid,
                "errors": errors
            }
            
        except Exception as e:
            # 更新请求状态为失败
            code_request.status = "failed"
            code_request.error_message = str(e)
            await db.commit()
            raise e
    
    async def create_code_request(
        self,
        db: AsyncSession,
        user_id: int,
        requirement: str,
        language: str = "python",
        style: str = "standard",
        include_tests: bool = False,
        include_docs: bool = True,
        model_provider: str = "anthropic",
        model_name: str = "claude-sonnet-4-20250514",
        session_id: Optional[int] = None
    ) -> CodeRequest:
        """创建代码请求记录"""
        
        code_request = CodeRequest(
            user_id=user_id,
            session_id=session_id,
            requirement=requirement,
            programming_language=language,
            code_style=style,
            include_tests=include_tests,
            include_docs=include_docs,
            model_provider=model_provider,
            model_name=model_name,
            status="pending"
        )
        
        db.add(code_request)
        await db.commit()
        await db.refresh(code_request)
        
        return code_request
    
    async def save_generated_code(
        self,
        db: AsyncSession,
        request_id: int,
        generated_code: str,
        explanation: str,
        suggestions: List[str],
        generation_time: float,
        is_valid: bool = True,
        syntax_errors: Optional[List[str]] = None,
        security_warnings: Optional[List[str]] = None
    ) -> GeneratedCode:
        """保存生成的代码"""
        
        generated_code_obj = GeneratedCode(
            request_id=request_id,
            generated_code=generated_code,
            explanation=explanation,
            suggestions=suggestions,
            generation_time=generation_time,
            is_valid=is_valid,
            syntax_errors=syntax_errors or [],
            security_warnings=security_warnings or []
        )
        
        db.add(generated_code_obj)
        await db.commit()
        await db.refresh(generated_code_obj)
        
        return generated_code_obj
    
    async def get_user_code_history(
        self,
        db: AsyncSession,
        user_id: int,
        limit: int = 20,
        offset: int = 0
    ) -> List[CodeRequest]:
        """获取用户代码生成历史"""
        
        result = await db.execute(
            select(CodeRequest)
            .options(selectinload(CodeRequest.generated_codes))
            .where(CodeRequest.user_id == user_id)
            .order_by(CodeRequest.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        
        return result.scalars().all()
    
    async def get_code_request_by_id(
        self,
        db: AsyncSession,
        request_id: int,
        user_id: Optional[int] = None
    ) -> Optional[CodeRequest]:
        """根据ID获取代码请求"""
        
        query = select(CodeRequest).options(selectinload(CodeRequest.generated_codes))
        
        if user_id:
            query = query.where(
                and_(CodeRequest.id == request_id, CodeRequest.user_id == user_id)
            )
        else:
            query = query.where(CodeRequest.id == request_id)
        
        result = await db.execute(query)
        return result.scalar_one_or_none()
    
    async def rate_generated_code(
        self,
        db: AsyncSession,
        request_id: int,
        user_id: int,
        rating: int,
        feedback: Optional[str] = None
    ):
        """为生成的代码评分"""
        
        # 验证请求是否属于该用户
        code_request = await self.get_code_request_by_id(db, request_id, user_id)
        if not code_request or not code_request.generated_codes:
            raise Exception("找不到对应的代码生成记录")
        
        # 更新评分
        generated_code = code_request.generated_codes[0]
        generated_code.user_rating = rating
        generated_code.user_feedback = feedback
        
        await db.commit()
    
    async def _validate_code(self, code: str, language: str) -> tuple[bool, List[str]]:
        """验证代码质量"""
        errors = []
        
        # 基础检查
        if not code.strip():
            errors.append("生成的代码为空")
            return False, errors
        
        # 语法检查 (这里可以集成具体的语法检查工具)
        if language == "python":
            try:
                compile(code, '<string>', 'exec')
            except SyntaxError as e:
                errors.append(f"Python语法错误: {str(e)}")
        
        # 安全检查 - 检查危险函数
        dangerous_patterns = [
            'exec(', 'eval(', '__import__(',
            'os.system(', 'subprocess.', 'open('
        ]
        
        for pattern in dangerous_patterns:
            if pattern in code:
                errors.append(f"检测到潜在危险操作: {pattern}")
        
        is_valid = len(errors) == 0
        return is_valid, errors


# 全局代码服务实例
code_service = CodeService() 