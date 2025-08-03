"""
用户服务
"""
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.sql import func

from ..models.user import User, UserSession
from ..services.auth_service import auth_service


class UserService:
    """用户服务类"""
    
    async def get_user_by_username(self, db: AsyncSession, username: str) -> Optional[User]:
        """根据用户名获取用户"""
        result = await db.execute(select(User).where(User.username == username))
        return result.scalar_one_or_none()
    
    async def get_user_by_email(self, db: AsyncSession, email: str) -> Optional[User]:
        """根据邮箱获取用户"""
        result = await db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()
    
    async def get_user_by_id(self, db: AsyncSession, user_id: int) -> Optional[User]:
        """根据ID获取用户"""
        result = await db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()
    
    async def create_user(
        self, 
        db: AsyncSession, 
        username: str, 
        email: str, 
        password: str
    ) -> User:
        """创建新用户"""
        password_hash = auth_service.get_password_hash(password)
        
        user = User(
            username=username,
            email=email,
            password_hash=password_hash,
            is_active=True,
            is_superuser=False,
            preferred_language="python",
            default_model="claude-sonnet-4-20250514",
            api_quota=100
        )
        
        db.add(user)
        await db.commit()
        await db.refresh(user)
        
        return user
    
    async def update_user_preferences(
        self,
        db: AsyncSession,
        user_id: int,
        preferred_language: Optional[str] = None,
        default_model: Optional[str] = None
    ) -> Optional[User]:
        """更新用户偏好设置"""
        user = await self.get_user_by_id(db, user_id)
        if not user:
            return None
        
        if preferred_language:
            user.preferred_language = preferred_language
        if default_model:
            user.default_model = default_model
        
        user.updated_at = func.now()
        await db.commit()
        await db.refresh(user)
        
        return user
    
    async def create_user_session(
        self,
        db: AsyncSession,
        user_id: int,
        session_name: str = "新会话"
    ) -> UserSession:
        """创建用户会话"""
        session = UserSession(
            user_id=user_id,
            session_name=session_name
        )
        
        db.add(session)
        await db.commit()
        await db.refresh(session)
        
        return session
    
    async def get_user_sessions(
        self,
        db: AsyncSession,
        user_id: int,
        limit: int = 10
    ) -> list[UserSession]:
        """获取用户会话列表"""
        result = await db.execute(
            select(UserSession)
            .where(UserSession.user_id == user_id)
            .order_by(UserSession.created_at.desc())
            .limit(limit)
        )
        return result.scalars().all()
    
    async def decrease_api_quota(
        self,
        db: AsyncSession,
        user_id: int,
        amount: int = 1
    ) -> bool:
        """减少用户API配额"""
        user = await self.get_user_by_id(db, user_id)
        if not user or user.api_quota < amount:
            return False
        
        user.api_quota -= amount
        await db.commit()
        return True
    
    async def reset_daily_quota(self, db: AsyncSession, user_id: int):
        """重置每日配额"""
        user = await self.get_user_by_id(db, user_id)
        if user:
            user.api_quota = 100  # 重置为默认值
            await db.commit()


# 全局用户服务实例
user_service = UserService() 