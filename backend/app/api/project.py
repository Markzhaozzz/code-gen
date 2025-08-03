"""
项目生成API端点
"""
import os
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field

from ..core.database import get_db
from ..services.auth_service import auth_service
from ..services.langgraph_project_service import langgraph_project_service
from ..services.security_service import security_service
from ..core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api/projects", tags=["项目生成"])


class ProjectGenerationRequest(BaseModel):
    """项目生成请求"""
    requirement: str = Field(..., description="项目需求描述", min_length=10, max_length=5000)
    project_type: Optional[str] = Field("web_app", description="项目类型")
    project_name: Optional[str] = Field(None, description="项目名称")
    include_tests: bool = Field(True, description="是否包含测试")
    include_docs: bool = Field(True, description="是否包含文档")
    tech_preferences: Optional[List[str]] = Field([], description="技术栈偏好")


class ProjectResponse(BaseModel):
    """项目响应"""
    success: bool
    project_id: str
    project_name: Optional[str] = None
    progress: int
    current_step: str
    errors: List[str]
    warnings: List[str]
    file_count: int
    project_type: str
    tech_stack: List[str]
    estimated_completion_time: Optional[int] = None  # 预估完成时间(秒)


class ProjectListResponse(BaseModel):
    """项目列表响应"""
    projects: List[Dict[str, Any]]
    total: int
    page: int
    page_size: int


class ProjectFileResponse(BaseModel):
    """项目文件响应"""
    file_path: str
    content: str
    file_type: str
    size: int
    last_modified: str


@router.post("/generate", response_model=ProjectResponse)
async def generate_project(
    request: ProjectGenerationRequest,
    background_tasks: BackgroundTasks,
    current_user = Depends(auth_service.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """生成大型项目"""
    
    logger.info(f"🚀 收到项目生成请求 - 用户: {current_user.id}")
    
    try:
        # 安全检查
        if security_service:
            is_safe, risk_level, issues = await security_service.check_input_security(
                request.requirement
            )
            
            if not is_safe:
                logger.warning(f"⚠️ 项目生成请求被安全检查拦截: {issues}")
                raise HTTPException(
                    status_code=400,
                    detail={
                        "message": "请求内容存在安全风险",
                        "issues": issues,
                        "risk_level": risk_level
                    }
                )
        
        # 验证项目名称
        if request.project_name:
            is_valid, message = security_service.validate_project_name(request.project_name)
            if not is_valid:
                raise HTTPException(status_code=400, detail=message)
        
        # 检查用户项目配额
        user_projects = await get_user_project_count(current_user.id)
        if user_projects >= 10:  # settings.MAX_PROJECTS_PER_USER
            raise HTTPException(
                status_code=429,
                detail="已达到项目生成上限，请删除旧项目后再试"
            )
        
        # 开始项目生成
        logger.info(f"✅ 安全检查通过，开始生成项目")
        
        result = await langgraph_project_service.generate_project(
            user_id=current_user.id,
            requirement=request.requirement,
            project_type=request.project_type
        )
        
        # 记录审计日志
        await security_service.audit_log(
            user_id=current_user.id,
            action="project_generation",
            details={
                "project_id": result["project_id"],
                "project_type": request.project_type,
                "requirement_length": len(request.requirement),
                "success": result["success"]
            }
        )
        
        logger.info(f"🎉 项目生成完成 - ID: {result['project_id']}")
        
        return ProjectResponse(
            success=result["success"],
            project_id=result["project_id"],
            project_name=request.project_name,
            progress=result["progress"],
            current_step=result["current_step"],
            errors=result["errors"],
            warnings=result["warnings"],
            file_count=result["file_count"],
            project_type=result["project_type"],
            tech_stack=result["tech_stack"],
            estimated_completion_time=30 if result["success"] else None
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 项目生成失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"项目生成失败: {str(e)}"
        )


@router.get("/", response_model=ProjectListResponse)
async def list_projects(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(10, ge=1, le=50, description="每页数量"),
    current_user = Depends(auth_service.get_current_user)
):
    """获取用户项目列表"""
    
    logger.info(f"📋 获取用户项目列表 - 用户: {current_user.id}")
    
    try:
        projects = await get_user_projects(
            user_id=current_user.id,
            page=page,
            page_size=page_size
        )
        
        return ProjectListResponse(
            projects=projects["items"],
            total=projects["total"],
            page=page,
            page_size=page_size
        )
        
    except Exception as e:
        logger.error(f"❌ 获取项目列表失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"获取项目列表失败: {str(e)}"
        )


@router.get("/{project_id}")
async def get_project_detail(
    project_id: str,
    current_user = Depends(auth_service.get_current_user)
):
    """获取项目详情"""
    
    logger.info(f"🔍 获取项目详情 - 项目ID: {project_id}")
    
    try:
        # 验证项目所有权
        project_path = langgraph_project_service.get_project_path(current_user.id, project_id)
        
        if not project_path.exists():
            raise HTTPException(status_code=404, detail="项目不存在")
        
        # 读取项目元数据
        metadata_file = project_path / "project_metadata.json"
        if metadata_file.exists():
            import json
            with open(metadata_file, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
        else:
            metadata = {"project_id": project_id, "status": "unknown"}
        
        # 获取文件列表
        files = []
        for file_path in project_path.rglob("*"):
            if file_path.is_file() and not file_path.name.startswith('.'):
                rel_path = file_path.relative_to(project_path)
                files.append({
                    "path": str(rel_path),
                    "name": file_path.name,
                    "size": file_path.stat().st_size,
                    "type": file_path.suffix,
                    "is_text": file_path.suffix in ['.py', '.js', '.html', '.css', '.md', '.txt', '.json']
                })
        
        return {
            "project_id": project_id,
            "metadata": metadata,
            "files": files,
            "file_count": len(files)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 获取项目详情失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"获取项目详情失败: {str(e)}"
        )


@router.get("/{project_id}/files/{file_path:path}")
async def get_project_file(
    project_id: str,
    file_path: str,
    current_user = Depends(auth_service.get_current_user)
):
    """获取项目文件内容"""
    
    logger.info(f"📄 获取项目文件 - 项目: {project_id}, 文件: {file_path}")
    
    try:
        # 验证项目所有权
        project_path = langgraph_project_service.get_project_path(current_user.id, project_id)
        
        if not project_path.exists():
            raise HTTPException(status_code=404, detail="项目不存在")
        
        # 验证文件路径安全性
        full_file_path = project_path / file_path
        
        # 防止路径遍历攻击
        try:
            full_file_path.resolve().relative_to(project_path.resolve())
        except ValueError:
            raise HTTPException(status_code=400, detail="非法文件路径")
        
        if not full_file_path.exists():
            raise HTTPException(status_code=404, detail="文件不存在")
        
        # 检查文件大小
        file_size = full_file_path.stat().st_size
        if file_size > 1024 * 1024:  # 1MB
            raise HTTPException(status_code=413, detail="文件过大，无法预览")
        
        # 读取文件内容
        try:
            with open(full_file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except UnicodeDecodeError:
            # 尝试二进制读取
            with open(full_file_path, 'rb') as f:
                content = f.read().decode('utf-8', errors='ignore')
        
        return ProjectFileResponse(
            file_path=file_path,
            content=content,
            file_type=full_file_path.suffix,
            size=file_size,
            last_modified=str(full_file_path.stat().st_mtime)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 获取项目文件失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"获取项目文件失败: {str(e)}"
        )


@router.get("/{project_id}/download")
async def download_project(
    project_id: str,
    current_user = Depends(auth_service.get_current_user)
):
    """下载项目ZIP包"""
    
    logger.info(f"📦 下载项目 - 项目ID: {project_id}")
    
    try:
        # 验证项目所有权
        project_path = langgraph_project_service.get_project_path(current_user.id, project_id)
        
        if not project_path.exists():
            raise HTTPException(status_code=404, detail="项目不存在")
        
        # 创建ZIP文件
        zip_path = await langgraph_project_service.create_project_zip(current_user.id, project_id)
        
        if not zip_path or not os.path.exists(zip_path):
            raise HTTPException(status_code=500, detail="ZIP文件创建失败")
        
        # 记录下载审计日志
        await security_service.audit_log(
            user_id=current_user.id,
            action="project_download",
            details={
                "project_id": project_id,
                "file_size": os.path.getsize(zip_path)
            }
        )
        
        logger.info(f"✅ 项目下载准备完成 - ZIP: {zip_path}")
        
        # 返回文件
        return FileResponse(
            path=zip_path,
            filename=f"project_{project_id}.zip",
            media_type="application/zip"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 项目下载失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"项目下载失败: {str(e)}"
        )


@router.delete("/{project_id}")
async def delete_project(
    project_id: str,
    current_user = Depends(auth_service.get_current_user)
):
    """删除项目"""
    
    logger.info(f"🗑️ 删除项目 - 项目ID: {project_id}")
    
    try:
        # 验证项目所有权
        project_path = langgraph_project_service.get_project_path(current_user.id, project_id)
        
        if not project_path.exists():
            raise HTTPException(status_code=404, detail="项目不存在")
        
        # 删除项目目录
        import shutil
        shutil.rmtree(project_path)
        
        # 记录删除审计日志
        await security_service.audit_log(
            user_id=current_user.id,
            action="project_deletion",
            details={"project_id": project_id}
        )
        
        logger.info(f"✅ 项目删除成功 - 项目ID: {project_id}")
        
        return {"message": "项目删除成功", "project_id": project_id}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 项目删除失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"项目删除失败: {str(e)}"
        )


# 辅助函数
async def get_user_project_count(user_id: int) -> int:
    """获取用户项目数量"""
    from pathlib import Path
    from ..core.config import settings
    
    user_projects_dir = Path(settings.PROJECTS_DIR) / str(user_id)
    
    if not user_projects_dir.exists():
        return 0
    
    return len([d for d in user_projects_dir.iterdir() if d.is_dir()])


async def get_user_projects(user_id: int, page: int = 1, page_size: int = 10) -> Dict[str, Any]:
    """获取用户项目列表"""
    from pathlib import Path
    import json
    from ..core.config import settings
    
    user_projects_dir = Path(settings.PROJECTS_DIR) / str(user_id)
    
    if not user_projects_dir.exists():
        return {"items": [], "total": 0}
    
    # 获取所有项目目录
    project_dirs = [d for d in user_projects_dir.iterdir() if d.is_dir()]
    project_dirs.sort(key=lambda x: x.stat().st_mtime, reverse=True)  # 按修改时间排序
    
    total = len(project_dirs)
    
    # 分页
    start = (page - 1) * page_size
    end = start + page_size
    paged_dirs = project_dirs[start:end]
    
    projects = []
    for project_dir in paged_dirs:
        metadata_file = project_dir / "project_metadata.json"
        
        if metadata_file.exists():
            try:
                with open(metadata_file, 'r', encoding='utf-8') as f:
                    metadata = json.load(f)
                projects.append(metadata)
            except Exception as e:
                logger.warning(f"⚠️ 读取项目元数据失败: {project_dir.name}")
                projects.append({
                    "project_id": project_dir.name,
                    "status": "unknown",
                    "created_at": str(project_dir.stat().st_ctime)
                })
        else:
            projects.append({
                "project_id": project_dir.name,
                "status": "unknown",
                "created_at": str(project_dir.stat().st_ctime)
            })
    
    return {"items": projects, "total": total}