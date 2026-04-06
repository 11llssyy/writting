# 项目关键代码索引（约 3000 行）

以下为 **智能写作工坊**（`writing-assistant`）中，排除 `.venv` 后的核心业务代码定位。行数为 UTF-8 文件物理行数，便于你在 IDE 中按路径跳转。

---

## 一、约 3000 行「必读」组合（后端 API + 数据层 + 路由）

以下 **4 个文件合计约 2974 行**，覆盖：REST API、项目/用户/内容库/模板/统计、JSON 持久化、页面路由。

| 行数 | 相对路径 | 职责 |
|-----:|----------|------|
| **1634** | `routes/api.py` | 全部 `/api/*`：认证、用户、项目 CRUD、导入导出、AI 调用、内容库、写作模板、统计与目标等 |
| **833** | `json_storage.py` | JSON 文件存储：`User`/`WritingProject`/`ContentItem`、项目与模板、写作目标与日统计 |
| **322** | `json_dao.py` | DAO 封装与 `with_*_dao` 上下文，供 API 与路由使用 |
| **185** | `routes/main.py` | 页面路由：首页、登录、项目列表、创建项目、写作页、统计、内容库、评阅、模板页 |

**合计：2974 行**（与「约 3000 行」同量级）

---

## 二、紧接其后的核心模块（建议继续阅读）

| 行数 | 相对路径 | 职责 |
|-----:|----------|------|
| **956** | `ai_service.py` | 同步/异步 LLM 调用：出题、分析、评分、阶段建议、健康检查等 |
| **555** | `scoring_service.py` | 多维度作文评分逻辑 |
| **2490** | `templates/writing.html` | 三阶段写作 UI、素材库、AI 助手、保存/导入导出、模板骨架插入等（体量最大单文件） |
| **1510** | `static/js/main.js` | 全局 Utils、API 封装、导航 AI 设置等 |
| **1046** | `static/css/style.css` | 全局样式与主题色 |
| **769** | `templates/base.html` | 导航、用户下拉、面包屑、主题切换 |
| **128** | `document_utils.py` | TXT/MD/DOCX 解析与导出字节流 |
| **118** | `app.py` | Flask 应用工厂、蓝图注册、初始化 |
| **74** | `auth_utils.py` | 密码哈希与校验 |
| **39** | `config.py` | 环境变量与端口等配置 |

---

## 三、功能 → 文件速查

| 功能 | 主要文件 |
|------|----------|
| 启动入口 | `app.py` |
| 页面 URL | `routes/main.py` |
| 业务 API | `routes/api.py` |
| 持久化与数据模型 | `json_storage.py`、`json_dao.py` |
| AI 与 LLM | `ai_service.py`（依赖上级目录 `llm-api` 中的模型与客户端） |
| 写作页前端 | `templates/writing.html`、`static/js/main.js` |
| 文档导入导出 | `document_utils.py`、`routes/api.py` 中 `import`/`export` 相关路由 |
| 写作模板与骨架 | `json_storage.py`（模板存储）、`routes/api.py`（`/api/templates`）、`templates/setup.html`、`templates/templates.html` |
| 写作统计与目标 | `json_storage.py`（`WritingGoalsStorage` / `WritingDailyStatsStorage`）、`routes/api.py`、`templates/stats.html` |

---

## 四、仓库其他目录说明

| 目录 | 说明 |
|------|------|
| `../llm-api/` | LLM 客户端、Ollama/LM Studio 工具、部分 Prompt；被 `ai_service.py` 引用 |
| `data/*.json` | 运行时数据（用户、项目、模板等），非「逻辑代码」 |

---

## 五、如何在本机统计行数

在项目根目录 `writing-assistant` 下（PowerShell）：

```powershell
Get-ChildItem -Recurse -Include *.py,*.html,*.js,*.css -File |
  Where-Object { $_.FullName -notmatch '\\.venv\\' } |
  ForEach-Object { (Get-Content $_.FullName | Measure-Object -Line).Lines }
```

或使用 Python 对单文件计数（与上文统计方式一致）。

---

*文档生成说明：关键代码以「API + 存储 + DAO + 主路由」四文件为约 3000 行核心集；其余为强关联模块索引。*
