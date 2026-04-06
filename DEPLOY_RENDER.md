# 在 Render 上部署「智能写作工坊」（详细步骤）

仓库根目录需同时包含 **`writing-assistant/`** 与 **`llm-api/`**。若只把 `writing-assistant` 设为 Root Directory，**不要**再写 `cd writing-assistant`（且会缺少 `llm-api`，导入会失败）。

---

## 一、失败原因：`gunicorn: command not found`

Render 启动阶段使用的 **PATH** 里往往没有 `gunicorn` 这个命令（即便 `pip install` 已成功）。  

**解决办法**：启动命令使用 **`python -m gunicorn`**，用当前 Python 解释器加载已安装的包，不依赖 `gunicorn` 可执行文件是否在 PATH。

---

## 二、推荐配置（手动创建 Web Service）

### 1. 新建服务

1. 打开 [Render Dashboard](https://dashboard.render.com) → **New +** → **Web Service**。  
2. **Connect** 你的 GitHub 账户，选中本仓库。  
3. **Name**：随意，例如 `smart-writing`。  
4. **Region**：选离你近的（如 Singapore）。  
5. **Branch**：选你要部署的分支（如 `main` / `master`）。  
6. **Root Directory**：**留空**（表示使用仓库根目录，必须能同时看到 `writing-assistant` 与 `llm-api`）。

### 2. 构建与启动命令（复制粘贴）

| 字段 | 填写内容 |
|------|----------|
| **Runtime** | `Python 3` |
| **Build Command** | `pip install --upgrade pip && pip install -r writing-assistant/requirements.txt && python -c "import gunicorn; print('gunicorn OK')"` |
| **Start Command** | `cd writing-assistant && python -m gunicorn --bind 0.0.0.0:$PORT --workers 1 --timeout 120 wsgi:app` |

说明：

- **Build** 最后一行会在日志里打印 `gunicorn OK`；若没有，说明依赖未装好，先看 Build 日志。  
- **Start** 里 **`$PORT`** 由 Render 自动注入，不要写死 8080。  
- 免费实例 CPU 有限，**`--workers 1`** 更稳；配置高可改为 `2`。

### 3. 环境变量

在 **Environment** 里 **Add Environment Variable**：

| Key | Value |
|-----|--------|
| `PYTHON_VERSION` | `3.11.11` |
| `DEBUG` | `False` |
| `SECRET_KEY` | 随机长字符串（可本地执行 `openssl rand -hex 32`） |

**不要**手动设置 `PORT`，Render 会自动提供。

### 4. 实例规格

- 试用可选 **Free**；若构建/运行内存不足，再改为付费档。

### 5. 创建并等待

点击 **Create Web Service**。  
- **Build** 成功：日志里应看到依赖安装与 `gunicorn OK`。  
- **Deploy** 成功：日志里应出现 `Listening at: http://0.0.0.0:xxxx`，且不再出现 `gunicorn: command not found`。

---

## 三、使用 Blueprint（render.yaml）

1. **New** → **Blueprint** → 连接仓库。  
2. 选择包含 `render.yaml` 的分支并应用。  
3. 若曾失败，请 **先拉取最新代码**（已改为 `python -m gunicorn`），再在 Render **Manual Deploy → Clear build cache & deploy** 重新部署。

---

## 四、仍报「No open ports」时

表示进程没在 `$PORT` 上监听。请确认：

1. Start Command **必须**包含 `--bind 0.0.0.0:$PORT`（注意是 **`$PORT`**，不是 8080）。  
2. 没有多写一层错误目录（例如 Root 已是 `writing-assistant` 时又 `cd writing-assistant`）。

---

## 五、其他说明

- **免费实例磁盘不持久**：`writing-assistant/data/` 可能在重启后丢失。  
- **Ollama**：云上无法访问你电脑本机；请使用云端 API 或可公网访问的推理服务。  
- 若 Deploy 报 **`unrecognized arguments: --factory`**：说明当前环境里的 gunicorn 过旧；本项目已用 `writing-assistant/wsgi.py` 暴露 `app`，启动命令改为 **`wsgi:app`**（无需 `--factory`）。  
- 本地自测（与线上一致）：

```bash
cd writing-assistant
python -m gunicorn --bind 127.0.0.1:8080 --workers 1 wsgi:app
```

浏览器打开 `http://127.0.0.1:8080`。
