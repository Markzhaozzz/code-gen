#!/usr/bin/env python3
"""
简化的项目管理器 - 集成到简单服务器
自动保存生成的代码为项目，支持项目管理和迭代开发
"""
import os
import json
import uuid
import shutil
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from loguru import logger

class SimpleProjectManager:
    """简化的项目管理器"""
    
    def __init__(self, projects_root: str = "generated_projects"):
        """初始化项目管理器"""
        self.projects_root = Path(projects_root)
        self.projects_root.mkdir(exist_ok=True)
        logger.info(f"📁 项目管理器初始化，根目录: {self.projects_root}")
    
    def create_project(self, requirement: str, language: str, code: str, 
                      project_name: Optional[str] = None) -> Dict[str, Any]:
        """创建新项目"""
        try:
            # 生成项目ID和名称
            project_id = str(uuid.uuid4())[:8]
            if not project_name:
                project_name = self._generate_project_name(requirement, language)
            
            # 创建项目目录
            project_dir = self.projects_root / project_id
            project_dir.mkdir(exist_ok=True)
            
            # 根据语言创建文件结构
            files_created = self._create_project_files(project_dir, language, code, requirement)
            
            # 创建项目元数据
            metadata = {
                "project_id": project_id,
                "project_name": project_name,
                "requirement": requirement,
                "language": language,
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat(),
                "version": 1,
                "files": files_created,
                "status": "active"
            }
            
            # 保存元数据
            metadata_file = project_dir / "project_metadata.json"
            with open(metadata_file, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)
            
            # 创建README
            self._create_readme(project_dir, project_name, requirement, language)
            
            logger.info(f"✅ 项目创建成功: {project_name} ({project_id})")
            
            return {
                "success": True,
                "project_id": project_id,
                "project_name": project_name,
                "project_dir": str(project_dir),
                "files_created": files_created,
                "metadata": metadata
            }
            
        except Exception as e:
            logger.error(f"❌ 项目创建失败: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def update_project(self, project_id: str, requirement: str, code: str, 
                      language: str = None) -> Dict[str, Any]:
        """更新现有项目"""
        try:
            project_dir = self.projects_root / project_id
            if not project_dir.exists():
                return {"success": False, "error": "项目不存在"}
            
            # 读取现有元数据
            metadata_file = project_dir / "project_metadata.json"
            if metadata_file.exists():
                with open(metadata_file, 'r', encoding='utf-8') as f:
                    metadata = json.load(f)
            else:
                metadata = {"project_id": project_id, "version": 0}
            
            # 备份当前版本
            version = metadata.get("version", 0) + 1
            self._backup_version(project_dir, version - 1)
            
            # 使用现有语言或新语言
            if not language:
                language = metadata.get("language", "html")
            
            # 更新文件
            files_updated = self._update_project_files(project_dir, language, code, requirement)
            
            # 更新元数据
            metadata.update({
                "requirement": requirement,
                "language": language,
                "updated_at": datetime.now().isoformat(),
                "version": version,
                "files": files_updated,
                "last_update_request": requirement
            })
            
            # 保存更新的元数据
            with open(metadata_file, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)
            
            # 更新README
            self._update_readme(project_dir, requirement, version)
            
            logger.info(f"✅ 项目更新成功: {project_id} (版本 {version})")
            
            return {
                "success": True,
                "project_id": project_id,
                "version": version,
                "files_updated": files_updated,
                "metadata": metadata
            }
            
        except Exception as e:
            logger.error(f"❌ 项目更新失败: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def list_projects(self) -> List[Dict[str, Any]]:
        """获取项目列表"""
        try:
            import time
            start_time = time.time()
            logger.info(f"📋 开始扫描项目目录: {self.projects_root}")
            
            projects = []
            
            for project_dir in self.projects_root.iterdir():
                if not project_dir.is_dir():
                    continue
                
                metadata_file = project_dir / "project_metadata.json"
                if metadata_file.exists():
                    try:
                        with open(metadata_file, 'r', encoding='utf-8') as f:
                            metadata = json.load(f)
                        
                        # 优化：延迟加载文件统计，避免扫描备份目录
                        metadata["file_count"] = self._get_project_file_count_fast(project_dir)
                        metadata["size"] = 0  # 暂时不计算大小以提升性能
                        
                        projects.append(metadata)
                    except Exception as e:
                        logger.warning(f"⚠️ 读取项目元数据失败: {project_dir.name} - {e}")
            
            # 按更新时间排序
            projects.sort(key=lambda x: x.get("updated_at", ""), reverse=True)
            
            end_time = time.time()
            logger.info(f"📋 获取项目列表成功，共 {len(projects)} 个项目, 总耗时: {end_time - start_time:.2f}秒")
            return projects
            
        except Exception as e:
            logger.error(f"❌ 获取项目列表失败: {str(e)}")
            return []
    
    def get_project(self, project_id: str) -> Optional[Dict[str, Any]]:
        """获取项目详情"""
        try:
            project_dir = self.projects_root / project_id
            if not project_dir.exists():
                return None
            
            metadata_file = project_dir / "project_metadata.json"
            if not metadata_file.exists():
                return None
            
            with open(metadata_file, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
            
            # 添加文件列表
            files = []
            for file_path in project_dir.rglob("*"):
                if file_path.is_file() and not file_path.name.startswith('.'):
                    rel_path = file_path.relative_to(project_dir)
                    files.append({
                        "path": str(rel_path),
                        "name": file_path.name,
                        "size": file_path.stat().st_size,
                        "type": file_path.suffix,
                        "is_text": file_path.suffix.lower() in ['.py', '.js', '.html', '.css', '.md', '.txt', '.json', '.yml', '.yaml']
                    })
            
            metadata["files_list"] = files
            metadata["total_files"] = len(files)
            
            return metadata
            
        except Exception as e:
            logger.error(f"❌ 获取项目详情失败: {str(e)}")
            return None
    
    def get_project_file(self, project_id: str, file_path: str) -> Optional[str]:
        """获取项目文件内容"""
        try:
            project_dir = self.projects_root / project_id
            full_file_path = project_dir / file_path
            
            # 安全检查
            if not str(full_file_path.resolve()).startswith(str(project_dir.resolve())):
                logger.warning(f"⚠️ 非法文件路径访问: {file_path}")
                return None
            
            if not full_file_path.exists():
                return None
            
            # 读取文件内容
            try:
                with open(full_file_path, 'r', encoding='utf-8') as f:
                    return f.read()
            except UnicodeDecodeError:
                # 尝试其他编码
                with open(full_file_path, 'r', encoding='gbk', errors='ignore') as f:
                    return f.read()
                    
        except Exception as e:
            logger.error(f"❌ 读取项目文件失败: {str(e)}")
            return None
    
    def delete_project(self, project_id: str) -> bool:
        """删除项目"""
        try:
            project_dir = self.projects_root / project_id
            if not project_dir.exists():
                return False
            
            shutil.rmtree(project_dir)
            logger.info(f"🗑️ 项目删除成功: {project_id}")
            return True
            
        except Exception as e:
            logger.error(f"❌ 项目删除失败: {str(e)}")
            return False
    
    def create_project_zip(self, project_id: str) -> Optional[str]:
        """创建项目ZIP包"""
        try:
            project_dir = self.projects_root / project_id
            if not project_dir.exists():
                return None
            
            zip_path = self.projects_root / f"{project_id}.zip"
            
            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for file_path in project_dir.rglob("*"):
                    if file_path.is_file():
                        rel_path = file_path.relative_to(project_dir)
                        zipf.write(file_path, rel_path)
            
            logger.info(f"📦 项目ZIP创建成功: {zip_path}")
            return str(zip_path)
            
        except Exception as e:
            logger.error(f"❌ 项目ZIP创建失败: {str(e)}")
            return None
    
    def _generate_project_name(self, requirement: str, language: str) -> str:
        """生成项目名称"""
        # 简单的项目名称生成逻辑
        words = requirement.lower().split()[:3]  # 取前3个词
        name_parts = [word for word in words if len(word) > 2 and word.isalpha()]
        
        if name_parts:
            base_name = "_".join(name_parts)
        else:
            base_name = "generated_project"
        
        return f"{base_name}_{language}"
    
    def _create_project_files(self, project_dir: Path, language: str, code: str, requirement: str) -> List[str]:
        """根据语言创建项目文件"""
        files_created = []
        
        if language.lower() == 'html':
            # HTML项目结构
            if '<!DOCTYPE' in code and '<html' in code:
                # 完整的HTML文档
                html_file = project_dir / "index.html"
                with open(html_file, 'w', encoding='utf-8') as f:
                    f.write(code)
                files_created.append("index.html")
                
                # 提取CSS和JS
                self._extract_css_js(code, project_dir, files_created)
            else:
                # HTML片段
                html_file = project_dir / "index.html"
                with open(html_file, 'w', encoding='utf-8') as f:
                    f.write(f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Generated Project</title>
    <link rel="stylesheet" href="style.css">
</head>
<body>
{code}
    <script src="script.js"></script>
</body>
</html>''')
                files_created.append("index.html")
                
                # 创建基础CSS和JS文件
                css_file = project_dir / "style.css"
                with open(css_file, 'w', encoding='utf-8') as f:
                    css_content = f"""/* Generated CSS for: {requirement} */

body {{
    font-family: Arial, sans-serif;
    margin: 0;
    padding: 20px;
}}
"""
                    f.write(css_content)
                files_created.append("style.css")
                
                js_file = project_dir / "script.js"
                with open(js_file, 'w', encoding='utf-8') as f:
                    js_content = f"""// Generated JavaScript for: {requirement}

console.log('Project loaded');
"""
                    f.write(js_content)
                files_created.append("script.js")
        
        elif language.lower() == 'python':
            # Python项目结构
            main_file = project_dir / "main.py"
            with open(main_file, 'w', encoding='utf-8') as f:
                f.write(code)
            files_created.append("main.py")
            
            # 创建requirements.txt
            req_file = project_dir / "requirements.txt"
            with open(req_file, 'w', encoding='utf-8') as f:
                f.write("# Python dependencies\n# Add your required packages here\n")
            files_created.append("requirements.txt")
        
        elif language.lower() == 'javascript':
            # JavaScript项目结构
            js_file = project_dir / "main.js"
            with open(js_file, 'w', encoding='utf-8') as f:
                f.write(code)
            files_created.append("main.js")
            
            # 创建package.json
            package_json = {
                "name": "generated-project",
                "version": "1.0.0",
                "description": requirement,
                "main": "main.js",
                "scripts": {
                    "start": "node main.js"
                }
            }
            
            pkg_file = project_dir / "package.json"
            with open(pkg_file, 'w', encoding='utf-8') as f:
                json.dump(package_json, f, indent=2, ensure_ascii=False)
            files_created.append("package.json")
        
        else:
            # 通用文件
            extension = self._get_file_extension(language)
            main_file = project_dir / f"main{extension}"
            with open(main_file, 'w', encoding='utf-8') as f:
                f.write(code)
            files_created.append(f"main{extension}")
        
        return files_created
    
    def _update_project_files(self, project_dir: Path, language: str, code: str, requirement: str) -> List[str]:
        """更新项目文件"""
        files_updated = []
        
        if language.lower() == 'html':
            # 更新HTML文件
            html_file = project_dir / "index.html"
            if '<!DOCTYPE' in code and '<html' in code:
                with open(html_file, 'w', encoding='utf-8') as f:
                    f.write(code)
            else:
                # 只更新body内容
                if html_file.exists():
                    with open(html_file, 'r', encoding='utf-8') as f:
                        existing_html = f.read()
                    
                    # 简单的内容替换逻辑
                    import re
                    new_html = re.sub(r'<body[^>]*>(.*?)</body>', f'<body>\n{code}\n</body>', existing_html, flags=re.DOTALL)
                    
                    with open(html_file, 'w', encoding='utf-8') as f:
                        f.write(new_html)
                else:
                    # 创建新的HTML文件
                    with open(html_file, 'w', encoding='utf-8') as f:
                        f.write(f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Updated Project</title>
</head>
<body>
{code}
</body>
</html>''')
            files_updated.append("index.html")
        
        elif language.lower() == 'python':
            # 更新Python文件
            main_file = project_dir / "main.py"
            with open(main_file, 'w', encoding='utf-8') as f:
                f.write(code)
            files_updated.append("main.py")
        
        elif language.lower() == 'javascript':
            # 更新JavaScript文件
            js_file = project_dir / "main.js"
            with open(js_file, 'w', encoding='utf-8') as f:
                f.write(code)
            files_updated.append("main.js")
        
        else:
            # 更新通用文件
            extension = self._get_file_extension(language)
            main_file = project_dir / f"main{extension}"
            with open(main_file, 'w', encoding='utf-8') as f:
                f.write(code)
            files_updated.append(f"main{extension}")
        
        return files_updated
    
    def _create_readme(self, project_dir: Path, project_name: str, requirement: str, language: str):
        """创建README文件"""
        readme_content = f"""# {project_name}

## 项目描述
{requirement}

## 技术栈
- 语言: {language.upper()}

## 项目结构
```
{project_name}/
├── README.md           # 项目说明
├── project_metadata.json  # 项目元数据
"""
        
        if language.lower() == 'html':
            readme_content += """├── index.html          # 主页面
├── style.css           # 样式文件
└── script.js           # 脚本文件
```

## 运行方式
直接在浏览器中打开 `index.html` 文件。"""
        
        elif language.lower() == 'python':
            readme_content += """├── main.py             # 主程序
└── requirements.txt    # 依赖列表
```

## 运行方式
```bash
python main.py
```"""
        
        elif language.lower() == 'javascript':
            readme_content += """├── main.js             # 主程序
└── package.json        # 项目配置
```

## 运行方式
```bash
node main.js
```"""
        
        else:
            readme_content += f"""└── main{self._get_file_extension(language)}    # 主程序
```

## 运行方式
根据具体语言运行相应的文件。"""
        
        readme_content += f"""

## 生成信息
- 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- 项目类型: {language}
- 自动生成: 是

## 使用说明
这是一个自动生成的项目。您可以：
1. 直接运行查看效果
2. 基于此项目继续开发
3. 修改代码以满足更多需求

---
*由AI代码生成器自动创建*
"""
        
        readme_file = project_dir / "README.md"
        with open(readme_file, 'w', encoding='utf-8') as f:
            f.write(readme_content)
    
    def _update_readme(self, project_dir: Path, requirement: str, version: int):
        """更新README文件"""
        readme_file = project_dir / "README.md"
        if readme_file.exists():
            with open(readme_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 添加更新记录
            update_info = f"""

## 更新记录
### 版本 {version} - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
{requirement}
"""
            
            with open(readme_file, 'w', encoding='utf-8') as f:
                f.write(content + update_info)
    
    def _backup_version(self, project_dir: Path, version: int):
        """备份项目版本"""
        try:
            backup_dir = project_dir / "backups" / f"v{version}"
            backup_dir.mkdir(parents=True, exist_ok=True)
            
            # 备份主要文件
            for file_path in project_dir.iterdir():
                if file_path.is_file() and not file_path.name.startswith('.') and file_path.name != "backups":
                    shutil.copy2(file_path, backup_dir / file_path.name)
                    
        except Exception as e:
            logger.warning(f"⚠️ 版本备份失败: {e}")
    
    def _extract_css_js(self, html_content: str, project_dir: Path, files_created: List[str]):
        """从HTML中提取CSS和JS"""
        import re
        
        # 提取CSS
        css_matches = re.findall(r'<style[^>]*>(.*?)</style>', html_content, re.DOTALL)
        if css_matches:
            css_content = '\n'.join(css_matches)
            css_file = project_dir / "style.css"
            with open(css_file, 'w', encoding='utf-8') as f:
                f.write(css_content)
            files_created.append("style.css")
        
        # 提取JS
        js_matches = re.findall(r'<script[^>]*>(.*?)</script>', html_content, re.DOTALL)
        if js_matches:
            js_content = '\n'.join(js_matches)
            js_file = project_dir / "script.js"
            with open(js_file, 'w', encoding='utf-8') as f:
                f.write(js_content)
            files_created.append("script.js")
    
    def _get_file_extension(self, language: str) -> str:
        """获取文件扩展名"""
        extensions = {
            'python': '.py',
            'javascript': '.js',
            'java': '.java',
            'cpp': '.cpp',
            'c': '.c',
            'php': '.php',
            'ruby': '.rb',
            'go': '.go',
            'rust': '.rs',
            'swift': '.swift',
            'kotlin': '.kt',
            'scala': '.scala',
            'r': '.R',
            'sql': '.sql',
            'shell': '.sh',
            'bash': '.sh',
            'powershell': '.ps1'
        }
        return extensions.get(language.lower(), '.txt')
    
    def _get_dir_size(self, directory: Path) -> int:
        """获取目录大小"""
        try:
            total_size = 0
            for file_path in directory.rglob("*"):
                if file_path.is_file():
                    total_size += file_path.stat().st_size
            return total_size
        except:
            return 0
    
    def _get_dir_stats(self, directory: Path):
        """获取目录统计信息（文件数量和总大小）- 性能优化版本"""
        try:
            file_count = 0
            total_size = 0
            
            for file_path in directory.rglob("*"):
                if file_path.is_file() and not file_path.name.startswith('.'):
                    file_count += 1
                    try:
                        total_size += file_path.stat().st_size
                    except (OSError, PermissionError):
                        # 如果无法获取文件大小，忽略该文件但仍计入文件数
                        pass
            
            return file_count, total_size
        except Exception as e:
            logger.warning(f"⚠️ 获取目录统计失败: {directory} - {e}")
            return 0, 0
    
    def _get_project_file_count_fast(self, project_dir: Path) -> int:
        """快速获取项目文件数量，只扫描根目录，不包括backups目录"""
        try:
            file_count = 0
            
            # 只扫描项目根目录的文件
            for file_path in project_dir.iterdir():
                if file_path.is_file() and not file_path.name.startswith('.') and file_path.name != 'project_metadata.json':
                    file_count += 1
            
            return file_count
        except Exception as e:
            logger.warning(f"⚠️ 快速获取文件数量失败: {project_dir} - {e}")
            return 0
    
    def get_project_history(self, project_id: str) -> Dict[str, Any]:
        """获取项目历史版本列表"""
        try:
            project_dir = self.projects_root / project_id
            if not project_dir.exists():
                return {"success": False, "error": "项目不存在"}
            
            # 读取项目元数据
            metadata_file = project_dir / "project_metadata.json"
            if metadata_file.exists():
                with open(metadata_file, 'r', encoding='utf-8') as f:
                    metadata = json.load(f)
            else:
                metadata = {"project_id": project_id, "version": 1}
            
            # 获取备份版本列表
            backup_dir = project_dir / "backups"
            versions = []
            current_version = metadata.get("version", 1)
            
            # 添加当前版本
            versions.append({
                "version": current_version,
                "type": "current",
                "created_at": metadata.get("updated_at", metadata.get("created_at", "")),
                "requirement": metadata.get("last_update_request", metadata.get("requirement", "")),
                "files": metadata.get("files", []),
                "is_current": True
            })
            
            # 添加历史版本
            if backup_dir.exists():
                for version_dir in sorted(backup_dir.iterdir(), key=lambda x: x.name, reverse=True):
                    if version_dir.is_dir() and version_dir.name.startswith("v"):
                        try:
                            version_num = int(version_dir.name[1:])  # 去掉'v'前缀
                            
                            # 获取版本创建时间
                            version_time = datetime.fromtimestamp(version_dir.stat().st_mtime).isoformat()
                            
                            # 尝试从README获取版本信息
                            version_requirement = ""
                            readme_file = version_dir / "README.md"
                            if readme_file.exists():
                                try:
                                    with open(readme_file, 'r', encoding='utf-8') as f:
                                        readme_content = f.read()
                                    # 从README中提取需求描述（简单的方式）
                                    lines = readme_content.split('\n')
                                    for line in lines[:10]:  # 只检查前10行
                                        if line.strip() and not line.startswith('#') and not line.startswith('##'):
                                            version_requirement = line.strip()
                                            break
                                except:
                                    pass
                            
                            # 获取版本文件列表
                            version_files = []
                            for file_path in version_dir.iterdir():
                                if file_path.is_file():
                                    version_files.append(file_path.name)
                            
                            versions.append({
                                "version": version_num,
                                "type": "backup",
                                "created_at": version_time,
                                "requirement": version_requirement,
                                "files": version_files,
                                "is_current": False
                            })
                        except (ValueError, OSError) as e:
                            logger.warning(f"⚠️ 处理版本目录失败: {version_dir.name}, {e}")
                            continue
            
            # 按版本号降序排序
            versions.sort(key=lambda x: x["version"], reverse=True)
            
            logger.info(f"📋 获取项目历史成功: {project_id}, 共 {len(versions)} 个版本")
            
            return {
                "success": True,
                "project_id": project_id,
                "project_name": metadata.get("project_name", project_id),
                "total_versions": len(versions),
                "versions": versions
            }
            
        except Exception as e:
            logger.error(f"❌ 获取项目历史失败: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_version_detail(self, project_id: str, version: int) -> Dict[str, Any]:
        """获取特定版本的详细信息"""
        try:
            project_dir = self.projects_root / project_id
            if not project_dir.exists():
                return {"success": False, "error": "项目不存在"}
            
            # 读取项目元数据获取当前版本
            metadata_file = project_dir / "project_metadata.json"
            if metadata_file.exists():
                with open(metadata_file, 'r', encoding='utf-8') as f:
                    metadata = json.load(f)
                current_version = metadata.get("version", 1)
            else:
                current_version = 1
            
            # 确定版本目录
            if version == current_version:
                # 当前版本
                version_dir = project_dir
                is_current = True
            else:
                # 历史版本
                version_dir = project_dir / "backups" / f"v{version}"
                is_current = False
            
            if not version_dir.exists():
                return {"success": False, "error": f"版本 {version} 不存在"}
            
            # 获取版本文件列表和内容
            files = {}
            for file_path in version_dir.iterdir():
                if file_path.is_file() and not file_path.name.startswith('.') and file_path.name != "backups":
                    try:
                        # 尝试读取文本文件内容
                        if file_path.suffix in ['.py', '.js', '.html', '.css', '.md', '.txt', '.json']:
                            with open(file_path, 'r', encoding='utf-8') as f:
                                content = f.read()
                            files[file_path.name] = {
                                "name": file_path.name,
                                "type": "text",
                                "content": content,
                                "size": len(content.encode('utf-8'))
                            }
                        else:
                            files[file_path.name] = {
                                "name": file_path.name,
                                "type": "binary",
                                "content": None,
                                "size": file_path.stat().st_size
                            }
                    except Exception as e:
                        logger.warning(f"⚠️ 读取文件失败: {file_path.name}, {e}")
                        files[file_path.name] = {
                            "name": file_path.name,
                            "type": "error",
                            "content": f"读取失败: {str(e)}",
                            "size": 0
                        }
            
            version_time = datetime.fromtimestamp(version_dir.stat().st_mtime).isoformat()
            
            return {
                "success": True,
                "project_id": project_id,
                "version": version,
                "is_current": is_current,
                "created_at": version_time,
                "files": files,
                "file_count": len(files)
            }
            
        except Exception as e:
            logger.error(f"❌ 获取版本详情失败: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def restore_version(self, project_id: str, version: int) -> Dict[str, Any]:
        """恢复到指定版本"""
        try:
            project_dir = self.projects_root / project_id
            if not project_dir.exists():
                return {"success": False, "error": "项目不存在"}
            
            # 读取当前项目元数据
            metadata_file = project_dir / "project_metadata.json"
            if metadata_file.exists():
                with open(metadata_file, 'r', encoding='utf-8') as f:
                    metadata = json.load(f)
            else:
                return {"success": False, "error": "项目元数据不存在"}
            
            current_version = metadata.get("version", 1)
            
            # 不能恢复到当前版本
            if version == current_version:
                return {"success": False, "error": "不能恢复到当前版本"}
            
            # 检查目标版本是否存在
            version_dir = project_dir / "backups" / f"v{version}"
            if not version_dir.exists():
                return {"success": False, "error": f"版本 {version} 不存在"}
            
            # 备份当前版本
            new_version = current_version + 1
            self._backup_version(project_dir, current_version)
            
            # 删除当前项目文件（除了backups目录和元数据）
            for file_path in project_dir.iterdir():
                if (file_path.is_file() and 
                    file_path.name != "project_metadata.json" and 
                    not file_path.name.startswith('.')):
                    file_path.unlink()
            
            # 复制目标版本的文件到当前目录
            files_restored = []
            for file_path in version_dir.iterdir():
                if file_path.is_file() and not file_path.name.startswith('.'):
                    target_path = project_dir / file_path.name
                    shutil.copy2(file_path, target_path)
                    files_restored.append(file_path.name)
            
            # 更新元数据
            metadata.update({
                "version": new_version,
                "updated_at": datetime.now().isoformat(),
                "last_update_request": f"恢复到版本 {version}",
                "restored_from_version": version
            })
            
            with open(metadata_file, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)
            
            # 更新README
            self._update_readme(project_dir, f"恢复到版本 {version}", new_version)
            
            logger.info(f"✅ 项目版本恢复成功: {project_id} (从版本 {version} 恢复到版本 {new_version})")
            
            return {
                "success": True,
                "project_id": project_id,
                "restored_from_version": version,
                "new_version": new_version,
                "files_restored": files_restored
            }
            
        except Exception as e:
            logger.error(f"❌ 版本恢复失败: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }


# 全局项目管理器实例  
project_manager = SimpleProjectManager("../generated_projects")