#!/usr/bin/env python3
"""
测试项目管理功能
"""
import json
import requests
import time

API_BASE = "http://localhost:8001"

def test_server_health():
    """测试服务器健康状态"""
    print("🏥 测试服务器健康状态...")
    try:
        response = requests.get(f"{API_BASE}/health")
        if response.status_code == 200:
            print("✅ 服务器健康状态正常")
            return True
        else:
            print(f"❌ 服务器健康检查失败: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 服务器连接失败: {e}")
        return False

def test_code_generation():
    """测试代码生成和项目保存"""
    print("\n🤖 测试代码生成和项目保存...")
    
    data = {
        "requirement": "创建一个简单的欢迎页面，包含标题和欢迎信息",
        "language": "html"
    }
    
    try:
        response = requests.post(
            f"{API_BASE}/api/v1/code/generate",
            json=data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()
            
            if "error" in result:
                print(f"❌ 代码生成失败: {result['error']}")
                return False
            
            print("✅ 代码生成成功")
            print(f"📄 生成的代码长度: {len(result.get('code', ''))}")
            
            if result.get('project_saved'):
                print("✅ 项目自动保存成功")
                print(f"📁 项目ID: {result.get('project_id')}")
                print(f"📝 项目名称: {result.get('project_name')}")
                print(f"📂 创建文件: {result.get('project_files', [])}")
                return result.get('project_id')
            else:
                print(f"❌ 项目保存失败: {result.get('project_error', '未知错误')}")
                return False
        else:
            print(f"❌ 请求失败: {response.status_code}")
            print(f"响应内容: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ 请求异常: {e}")
        return False

def test_project_list():
    """测试项目列表"""
    print("\n📋 测试项目列表...")
    
    try:
        response = requests.get(f"{API_BASE}/api/v1/projects")
        
        if response.status_code == 200:
            result = response.json()
            
            if result.get('success'):
                projects = result.get('projects', [])
                print(f"✅ 项目列表获取成功，共 {len(projects)} 个项目")
                
                for i, project in enumerate(projects, 1):
                    print(f"  {i}. {project.get('project_name')} ({project.get('language')})")
                    print(f"     ID: {project.get('project_id')}")
                    print(f"     文件数: {project.get('file_count', 0)}")
                
                return projects
            else:
                print(f"❌ 项目列表获取失败: {result.get('error')}")
                return []
        else:
            print(f"❌ 请求失败: {response.status_code}")
            return []
            
    except Exception as e:
        print(f"❌ 请求异常: {e}")
        return []

def test_project_detail(project_id):
    """测试项目详情"""
    print(f"\n🔍 测试项目详情: {project_id}...")
    
    try:
        response = requests.get(f"{API_BASE}/api/v1/projects/{project_id}")
        
        if response.status_code == 200:
            result = response.json()
            
            if result.get('success'):
                project = result.get('project')
                print("✅ 项目详情获取成功")
                print(f"📝 项目名称: {project.get('project_name')}")
                print(f"📅 创建时间: {project.get('created_at')}")
                print(f"🔄 更新时间: {project.get('updated_at')}")
                print(f"📁 文件数量: {project.get('total_files', 0)}")
                
                files = project.get('files_list', [])
                if files:
                    print("📂 项目文件:")
                    for file_info in files:
                        print(f"  - {file_info.get('name')} ({file_info.get('size')} bytes)")
                
                return True
            else:
                print(f"❌ 项目详情获取失败: {result.get('error')}")
                return False
        else:
            print(f"❌ 请求失败: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ 请求异常: {e}")
        return False

def test_project_update(project_id):
    """测试项目更新"""
    print(f"\n🔄 测试项目更新: {project_id}...")
    
    data = {
        "requirement": "为页面添加CSS样式，使其更加美观",
        "language": "html"
    }
    
    try:
        response = requests.post(
            f"{API_BASE}/api/v1/projects/{project_id}/update",
            json=data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()
            
            if result.get('success'):
                print("✅ 项目更新成功")
                print(f"📝 新版本: v{result.get('version')}")
                print(f"📂 更新文件: {result.get('files_updated', [])}")
                return True
            else:
                print(f"❌ 项目更新失败: {result.get('error')}")
                return False
        else:
            print(f"❌ 请求失败: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ 请求异常: {e}")
        return False

def main():
    """主测试函数"""
    print("🚀 开始测试项目管理功能")
    print("=" * 50)
    
    # 1. 测试服务器健康状态
    if not test_server_health():
        print("❌ 服务器未正常运行，测试终止")
        return
    
    # 2. 测试代码生成和项目保存
    project_id = test_code_generation()
    if not project_id:
        print("❌ 代码生成测试失败，跳过后续测试")
        # 继续测试项目列表
    
    # 等待一下让文件系统同步
    time.sleep(1)
    
    # 3. 测试项目列表
    projects = test_project_list()
    
    # 如果有项目，测试项目详情和更新
    if projects and project_id:
        # 4. 测试项目详情
        test_project_detail(project_id)
        
        # 5. 测试项目更新
        test_project_update(project_id)
        
        # 再次获取项目列表看更新效果
        print("\n🔄 再次获取项目列表...")
        test_project_list()
    
    print("\n" + "=" * 50)
    print("🎉 项目管理功能测试完成")

if __name__ == "__main__":
    main()