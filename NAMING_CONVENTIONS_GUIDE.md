# 📝 AI代码生成器 - 命名规范指南

## 🎯 **目标**
建立统一的命名规范，确保代码可读性、维护性和团队协作效率。

---

## 🐍 **Python命名规范 (PEP 8)**

### **1. 类名 (Classes)**
```python
# ✅ 使用CamelCase (首字母大写)
class CodeGenerator:
    pass

class UserAuthService:
    pass

class DatabaseConnection:
    pass

# ❌ 错误示例
class code_generator:     # 应该用CamelCase
class CODE_GENERATOR:     # 不应该全大写
class codeGenerator:      # 首字母应该大写
```

### **2. 函数名 (Functions)**
```python
# ✅ 使用snake_case (小写+下划线)
def generate_code():
    pass

def validate_user_input():
    pass

def send_api_request():
    pass

# ❌ 错误示例
def GenerateCode():       # 应该用snake_case
def generateCode():       # 应该用下划线分隔
def Generate_Code():      # 不应该混合大小写
```

### **3. 变量名 (Variables)**
```python
# ✅ 使用snake_case
user_name = "Alice"
api_response = {}
max_retry_count = 3
is_valid = True

# ✅ 布尔变量使用is_/has_/can_前缀
is_authenticated = False
has_permission = True
can_execute = False

# ❌ 错误示例
userName = "Alice"        # 应该用snake_case
API_RESPONSE = {}         # 变量不应该全大写
maxRetryCount = 3         # 应该用下划线分隔
```

### **4. 常量名 (Constants)**
```python
# ✅ 使用UPPER_SNAKE_CASE (全大写+下划线)
MAX_RETRY_COUNT = 3
API_BASE_URL = "https://api.example.com"
DEFAULT_TIMEOUT = 30
DATABASE_CONNECTION_STRING = "postgresql://..."

# ❌ 错误示例
max_retry_count = 3       # 常量应该全大写
MaxRetryCount = 3         # 常量不用CamelCase
API_BASE_url = "..."      # 应该全部大写
```

### **5. 私有成员 (Private Members)**
```python
class CodeService:
    def __init__(self):
        # ✅ 私有变量使用单下划线前缀
        self._api_key = None
        self._client = None
    
    # ✅ 私有方法使用单下划线前缀
    def _validate_input(self, data):
        pass
    
    def _send_request(self, payload):
        pass
    
    # ✅ 名称修饰使用双下划线前缀 (避免子类冲突)
    def __internal_method(self):
        pass

# ❌ 错误示例
def _ValidateInput():     # 私有方法也应该用snake_case
self._apiKey = None       # 私有变量也应该用snake_case
```

### **6. 模块名 (Modules)**
```python
# ✅ 使用snake_case，简短描述性
user_service.py
code_generator.py  
database_config.py
api_client.py

# ❌ 错误示例
UserService.py           # 模块名应该小写
user-service.py          # 不应该用连字符
userservice.py           # 应该用下划线分隔长名称
```

---

## 📁 **文件和目录命名**

### **1. Python文件**
```python
# ✅ 模块文件
auth_service.py
user_model.py
database_config.py
api_routes.py

# ✅ 脚本文件  
migrate_database.py
start_server.py
generate_docs.py
```

### **2. 配置文件**
```
# ✅ 配置文件
requirements.txt
.env
.gitignore
config.yaml
database.ini
```

### **3. 文档文件**
```
# ✅ 重要文档 (可选择大写)
README.md
CHANGELOG.md
LICENSE.md
CONTRIBUTING.md

# ✅ 或者小写 (项目内统一即可)
readme.md
changelog.md
license.md
```

### **4. 目录结构**
```
# ✅ 目录名使用小写+下划线
app/
├── api/
├── core/
├── models/
├── services/
├── utils/
├── static_files/
└── test_cases/
```

---

## 🌐 **前端命名规范**

### **1. HTML/CSS**
```html
<!-- ✅ CSS类名使用kebab-case -->
<div class="code-generator-container">
    <button class="generate-btn primary-button">生成</button>
    <input class="user-input-field" type="text">
</div>

<!-- ✅ ID使用camelCase -->
<div id="codeGeneratorApp">
    <section id="resultDisplay"></section>
</div>
```

### **2. JavaScript**
```javascript
// ✅ 变量和函数使用camelCase
const apiBaseUrl = 'http://localhost:8001';
let currentLanguage = 'python';

function generateCode() {
    // 实现代码
}

function executeCodeManually() {
    // 实现代码
}

// ✅ 常量使用UPPER_SNAKE_CASE
const MAX_RETRY_COUNT = 3;
const API_ENDPOINTS = {
    GENERATE: '/api/v1/code/generate',
    EXECUTE: '/api/v1/code/execute'
};

// ✅ 类使用CamelCase
class CodeGenerator {
    constructor() {
        this.isInitialized = false;
    }
}
```

---

## 🗄️ **数据库命名规范**

### **1. 表名**
```sql
-- ✅ 使用snake_case，复数形式
users
code_requests  
generated_codes
user_sessions
api_request_logs

-- ❌ 错误示例
Users              -- 应该小写
code-requests      -- 不应该用连字符
codeRequests       -- 应该用下划线
code_request       -- 应该用复数形式
```

### **2. 字段名**
```sql
-- ✅ 使用snake_case
CREATE TABLE users (
    user_id SERIAL PRIMARY KEY,
    user_name VARCHAR(100),
    email_address VARCHAR(255),
    created_at TIMESTAMP,
    is_active BOOLEAN
);

-- ❌ 错误示例
userId             -- 应该用snake_case
emailAddress       -- 应该用下划线
createdAt          -- 应该用下划线
isActive           -- 应该用下划线
```

---

## 📊 **API命名规范**

### **1. 端点路径**
```python
# ✅ 使用kebab-case，RESTful风格
/api/v1/users
/api/v1/code-generation  
/api/v1/user-sessions
/api/v1/health-check

# ✅ 资源嵌套
/api/v1/users/{user_id}/code-requests
/api/v1/users/{user_id}/generated-codes
```

### **2. JSON字段**
```json
{
  // ✅ 使用snake_case
  "user_id": 123,
  "user_name": "Alice",
  "generated_code": "print('hello')",
  "creation_time": "2025-08-03T10:30:00Z",
  "is_successful": true
}
```

---

## 🔧 **实用命名模式**

### **1. 服务类模式**
```python
# ✅ [Domain]Service
class CodeService:
    pass

class AuthService:
    pass

class UserService:
    pass

class EmailService:
    pass
```

### **2. 模型类模式**
```python
# ✅ 单数名词，CamelCase
class User:
    pass

class CodeRequest:
    pass

class GeneratedCode:
    pass

class UserSession:
    pass
```

### **3. 工具函数模式**
```python
# ✅ 动词+名词
def validate_email(email):
    pass

def generate_token():
    pass

def parse_json_response(response):
    pass

def format_timestamp(timestamp):
    pass
```

### **4. 配置变量模式**
```python
# ✅ 环境变量
DATABASE_URL = os.getenv('DATABASE_URL')
API_SECRET_KEY = os.getenv('API_SECRET_KEY')
DEBUG_MODE = os.getenv('DEBUG', 'False').lower() == 'true'

# ✅ 应用配置
class Settings:
    app_name: str = "AI Code Generator"
    debug_mode: bool = False
    database_url: str = ""
    api_timeout: int = 30
```

---

## ⚠️ **常见命名错误**

### **1. 缩写过度**
```python
# ❌ 避免
usr = User()           # 应该是 user
req = request          # 应该是 request
resp = response        # 应该是 response
cfg = config          # 应该是 config

# ✅ 推荐
user = User()
request_data = request
response_data = response
configuration = config
```

### **2. 名称过长**
```python
# ❌ 避免
def generate_code_from_user_requirement_using_anthropic_claude_api():
    pass

# ✅ 推荐  
def generate_code(requirement: str, model: str = "claude"):
    pass
```

### **3. 名称不明确**
```python
# ❌ 避免
data = get_data()      # 什么数据？
result = process()     # 处理什么？
temp = calculate()     # 临时什么？

# ✅ 推荐
user_data = get_user_data()
code_result = process_generation_request()
generation_time = calculate_response_time()
```

---

## 🎯 **命名检查清单**

### **代码提交前检查**:

- [ ] **类名使用CamelCase**
- [ ] **函数名使用snake_case**  
- [ ] **变量名使用snake_case**
- [ ] **常量名使用UPPER_SNAKE_CASE**
- [ ] **私有成员使用下划线前缀**
- [ ] **文件名使用snake_case**
- [ ] **布尔变量使用is_/has_/can_前缀**
- [ ] **名称具有描述性**
- [ ] **避免过度缩写**
- [ ] **项目内命名风格一致**

### **工具辅助**:

```bash
# 使用pylint检查命名规范
pylint --disable=all --enable=invalid-name your_file.py

# 使用flake8检查代码风格
flake8 --select=N your_file.py

# 使用black格式化代码
black your_file.py
```

---

## 📚 **参考资源**

- [PEP 8 -- Style Guide for Python Code](https://pep8.org/)
- [Google Python Style Guide](https://google.github.io/styleguide/pyguide.html)
- [Airbnb JavaScript Style Guide](https://github.com/airbnb/javascript)
- [REST API Naming Conventions](https://restfulapi.net/resource-naming/)

---

**💡 记住**: 好的命名是代码自文档化的基础，花时间选择清晰的名称可以大大提高代码的可读性和维护性。