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
from ..core.logging import get_code_generation_logger, get_logger

# 初始化日志记录器
logger = get_logger(__name__)
code_gen_logger = get_code_generation_logger()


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
        
        # 记录代码生成请求
        code_gen_logger.info(
            f"🎯 开始代码生成任务",
            extra={
                "user_id": user_id,
                "language": language,
                "style": style,
                "model_provider": model_provider,
                "model_name": model_name,
                "requirement_length": len(requirement),
                "include_tests": include_tests,
                "include_docs": include_docs,
                "session_id": session_id
            }
        )
        
        # 检查用户API配额
        logger.info(f"🔍 检查用户 {user_id} API配额")
        user = await user_service.get_user_by_id(db, user_id)
        if not user:
            logger.error(f"❌ 用户 {user_id} 不存在")
            raise Exception("用户不存在")
        
        if user.api_quota <= 0:
            logger.warning(f"⚠️ 用户 {user_id} API配额不足: {user.api_quota}")
            raise Exception("API配额不足")
        
        logger.info(f"✅ 用户 {user_id} 配额检查通过，剩余: {user.api_quota}")
        
        # 创建代码请求记录
        logger.info(f"📝 创建代码请求记录 (用户: {user_id})")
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
        logger.info(f"✅ 代码请求记录创建成功，请求ID: {code_request.id}")
        
        try:
            # 更新请求状态为处理中
            logger.info(f"⚙️ 更新请求 {code_request.id} 状态为处理中")
            code_request.status = "processing"
            await db.commit()
            
            # 调用LangChain服务生成代码
            logger.info(f"🤖 开始调用 {model_provider} 模型生成代码")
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
            code_gen_logger.info(
                f"🎉 代码生成完成，耗时: {generation_time:.2f}秒",
                extra={
                    "request_id": code_request.id,
                    "generation_time": generation_time,
                    "code_length": len(result.code),
                    "model_provider": model_provider,
                    "model_name": model_name
                }
            )
            
            # 代码质量检查
            logger.info(f"🔍 开始代码质量检查 (请求: {code_request.id})")
            is_valid, errors = await self._validate_code(result.code, language)
            
            if is_valid:
                logger.info(f"✅ 代码质量检查通过 (请求: {code_request.id})")
            else:
                logger.warning(f"⚠️ 代码质量检查发现问题 (请求: {code_request.id}): {errors}")
            
            # 保存生成结果
            logger.info(f"💾 保存生成结果 (请求: {code_request.id})")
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
            logger.info(f"🔢 减少用户 {user_id} API配额")
            await user_service.decrease_api_quota(db, user_id, 1)
            
            # 更新请求状态为完成
            logger.info(f"✅ 更新请求 {code_request.id} 状态为完成")
            code_request.status = "completed"
            await db.commit()
            
            code_gen_logger.info(
                f"🎊 代码生成任务完成",
                extra={
                    "request_id": code_request.id,
                    "user_id": user_id,
                    "success": True,
                    "is_valid": is_valid,
                    "total_time": generation_time,
                    "code_length": len(result.code)
                }
            )
            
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
            # 记录错误
            logger.error(
                f"❌ 代码生成任务失败 (请求: {code_request.id}): {str(e)}",
                extra={
                    "request_id": code_request.id,
                    "user_id": user_id,
                    "error": str(e),
                    "exception_type": type(e).__name__
                }
            )
            
            # 更新请求状态为失败
            code_request.status = "failed"
            code_request.error_message = str(e)
            await db.commit()
            
            code_gen_logger.error(
                f"💥 代码生成任务失败",
                extra={
                    "request_id": code_request.id,
                    "user_id": user_id,
                    "success": False,
                    "error": str(e)
                }
            )
            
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
        
        logger.info(
            f"📝 创建代码请求记录",
            extra={
                "user_id": user_id,
                "language": language,
                "style": style,
                "model_provider": model_provider,
                "session_id": session_id
            }
        )
        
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
        
        logger.info(f"✅ 代码请求记录已创建，ID: {code_request.id}")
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
        
        logger.info(
            f"💾 保存生成的代码",
            extra={
                "request_id": request_id,
                "code_length": len(generated_code),
                "generation_time": generation_time,
                "is_valid": is_valid,
                "has_errors": bool(syntax_errors),
                "has_warnings": bool(security_warnings)
            }
        )
        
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
        
        logger.info(f"✅ 生成的代码已保存，记录ID: {generated_code_obj.id}")
        return generated_code_obj
    
    async def get_user_code_history(
        self,
        db: AsyncSession,
        user_id: int,
        limit: int = 20,
        offset: int = 0
    ) -> List[CodeRequest]:
        """获取用户代码生成历史"""
        
        logger.info(
            f"📋 获取用户 {user_id} 代码生成历史",
            extra={
                "user_id": user_id,
                "limit": limit,
                "offset": offset
            }
        )
        
        result = await db.execute(
            select(CodeRequest)
            .options(selectinload(CodeRequest.generated_codes))
            .where(CodeRequest.user_id == user_id)
            .order_by(CodeRequest.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        
        history = result.scalars().all()
        logger.info(f"✅ 获取到 {len(history)} 条历史记录 (用户: {user_id})")
        return history
    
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