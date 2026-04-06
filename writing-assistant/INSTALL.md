# 智能写作工坊 — 安装说明

本文说明如何从源码在本机安装并运行 **智能写作工坊**（`writing-assistant` 目录，不含 `.venv` 等第三方库源码）。

---

## 一、环境要求

| 项目 | 说明 |
|------|------|
| 操作系统 | Windows 10/11、macOS、Linux 均可 |
| Python | **3.10 及以上**（推荐 3.11） |
| 网络 | 首次安装依赖需联网；使用云端大模型时需能访问对应 API |
| 可选 | 使用 **Ollama** 或 **LM Studio** 本地模型时，需单独安装并启动对应服务 |

---

## 二、获取代码

将仓库克隆或解压到本地，确保存在目录：

```
AI-Writing-main/
├── writing-assistant/     ← 主程序（本说明针对此目录）
├── llm-api/               ← LLM 相关模块（与 writing-assistant 同级，勿删）
└── ...
```

**重要：** 运行应用时，请在 **`writing-assistant`** 目录下执行命令，以便正确加载 `llm-api` 与模板路径。

---

## 三、创建虚拟环境并安装依赖

### Windows（PowerShell 或 CMD）

```powershell
cd writing-assistant
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### macOS / Linux

```bash
cd writing-assistant
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 若 `pip` 不可用

```bash
python -m ensurepip --upgrade
python -m pip install -r requirements.txt
```

### Word 导入导出（python-docx）

`requirements.txt` 已包含 `python-docx`。若仍报错 `No module named 'docx'`，在已激活的虚拟环境中执行：

```bash
python -m pip install python-docx
```

---

## 四、可选配置（config.env）

应用会尝试加载 **`writing-assistant` 目录下** 的 `config.env`（不存在则使用默认值）。需要时可新建该文件，例如：

```env
# 服务监听
SERVER_HOST=127.0.0.1
SERVER_PORT=8080
DEBUG=True

# 生产环境请务必修改
SECRET_KEY=请替换为随机长字符串

# 可选：若单独部署 LLM 中转服务
# LLM_API_URL=http://localhost:8000
```

未创建 `config.env` 时，默认访问地址为 **http://127.0.0.1:8080**。

---

## 五、启动应用

在 **`writing-assistant`** 目录、且已 **激活虚拟环境** 的前提下：

```bash
python app.py
```

控制台出现 `Running on http://127.0.0.1:8080` 后，用浏览器打开该地址即可。

停止服务：在运行窗口按 `Ctrl+C`。

---

## 六、首次使用与数据说明

- **用户与数据**：默认使用 **`writing-assistant/data/`** 下 JSON 文件存储用户、项目、内容库、写作模板等；首次运行可能自动初始化默认数据。
- **注册 / 登录**：通过页面完成账号注册后登录；具体默认账号以项目 `json_storage` 初始化逻辑为准（若有文档说明请以文档为准）。
- **AI 配置**：在首页或导航栏用户菜单中配置供应商、模型、API Key 或本地服务地址（如 Ollama：`http://localhost:11434`）。

---

## 七、本地大模型（可选）

1. 安装并启动 [Ollama](https://ollama.com/) 或 LM Studio，并拉取/加载模型。
2. 在应用内选择对应供应商，填写 Base URL，刷新模型列表后保存。
3. 若刷新模型列表失败，请检查本机服务是否已启动、端口是否正确。

---

## 八、常见问题

| 现象 | 处理建议 |
|------|----------|
| `ModuleNotFoundError` | 确认已激活 `.venv`，并执行 `pip install -r requirements.txt` |
| 无法导入 `docx` | `python -m pip install python-docx` |
| 页面打不开 | 检查防火墙、端口是否被占用；可修改 `SERVER_PORT` |
| 引用 `llm-api` 报错 | 勿单独移动 `writing-assistant` 到与 `llm-api` 无关的路径；保持仓库原有目录结构 |

---

## 九、目录结构（与安装相关）

```
writing-assistant/
├── app.py              # 入口
├── config.py           # 配置读取
├── requirements.txt    # Python 依赖
├── config.env          # 可选，需自建
├── data/               # 运行时 JSON 数据（自动生成或随仓库提供）
├── routes/             # 页面与 API 路由
├── templates/          # 页面模板
├── static/             # 静态资源
└── ...
```

---

## 十、版本与许可

安装步骤以当前仓库代码为准；第三方库版本见 `requirements.txt`。若项目根目录另有 `LICENSE` 或说明文档，请以该文件为准。

---

*文档名称：作品安装说明（源码部署版）*
