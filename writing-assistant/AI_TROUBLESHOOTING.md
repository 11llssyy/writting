# AI服务故障排除指南

## 问题诊断

如果您遇到AI功能失效的问题，请按照以下步骤进行诊断和解决：

## 1. 检查Ollama服务状态

### 检查服务是否运行
```bash
# Windows PowerShell
try { 
    Invoke-WebRequest -Uri "http://localhost:11434/api/tags" -Method GET -TimeoutSec 5 | Select-Object StatusCode 
} catch { 
    Write-Host "连接失败: $($_.Exception.Message)" 
}

# 或者使用curl
curl http://localhost:11434/api/tags
```

**预期结果**: 应该返回状态码200和模型列表

### 如果服务未运行
```bash
# 启动Ollama服务
ollama serve
```

## 2. 检查可用模型

### 查看已安装的模型
```bash
ollama list
```

### 安装qwen3:0.6b模型（如果未安装）
```bash
ollama pull qwen3:0.6b
```

## 3. 测试模型生成

### 直接测试模型
```bash
ollama run qwen3:0.6b "你好，请回复'测试成功'"
```

### 通过API测试
```bash
curl -X POST http://localhost:11434/api/generate \
  -H "Content-Type: application/json" \
  -d '{
    "model": "qwen3:0.6b",
    "prompt": "你好，请回复测试成功",
    "stream": false
  }'
```

## 4. 检查应用配置

### 检查用户AI设置
1. 登录应用
2. 点击用户头像 → 个人资料
3. 检查AI设置是否正确配置：
   - 供应商: Ollama
   - 模型: qwen3:0.6b
   - Base URL: localhost:11434

### 检查默认配置
查看 `writing-assistant/routes/api.py` 中的默认AI设置：
```python
def get_user_ai_settings(user_id: int) -> dict:
    return {
        'provider': 'Ollama',
        'model': 'qwen3:0.6b',  # 确保与可用模型匹配
        'api_key': '',
        'base_url': 'localhost:11434'
    }
```

## 5. 常见问题及解决方案

### 问题1: 连接被拒绝
**症状**: `Connection refused` 或 `无法连接到localhost:11434`

**解决方案**:
1. 确保Ollama服务正在运行
2. 检查端口11434是否被其他程序占用
3. 重启Ollama服务

### 问题2: 模型不存在
**症状**: `model not found` 或 `模型未找到`

**解决方案**:
1. 检查模型是否已安装: `ollama list`
2. 安装所需模型: `ollama pull qwen3:0.6b`
3. 更新应用配置中的模型名称

### 问题3: 生成超时
**症状**: 请求超时或响应缓慢

**解决方案**:
1. 检查系统资源使用情况
2. 尝试使用更小的模型
3. 增加超时时间设置

### 问题4: 配置不匹配
**症状**: AI功能部分工作但经常失败

**解决方案**:
1. 确保用户AI设置与可用模型匹配
2. 检查base_url格式（应该是 `localhost:11434` 或 `http://localhost:11434`）
3. 重新配置AI设置

## 6. 高级诊断

### 启用详细日志
在 `ai_service.py` 中启用调试日志：
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### 检查网络连接
```bash
# 检查端口是否开放
netstat -an | findstr 11434

# 测试本地连接
telnet localhost 11434
```

### 检查Ollama日志
```bash
# 查看Ollama服务日志
ollama logs
```

## 7. 性能优化

### 模型选择建议
- **qwen3:0.6b**: 轻量级，适合快速响应
- **qwen3:1.8b**: 平衡性能和速度
- **qwen3:7b**: 高质量但需要更多资源

### 系统要求
- **内存**: 至少4GB可用内存
- **存储**: 模型文件需要2-10GB空间
- **CPU**: 多核处理器推荐

## 8. 备用方案

### 使用其他AI服务
如果Ollama不可用，可以配置其他AI服务：

1. **OpenAI**: 需要API Key
2. **Anthropic Claude**: 需要API Key  
3. **Google Gemini**: 需要API Key
4. **LM Studio**: 本地部署

### 配置步骤
1. 在应用设置中选择AI供应商
2. 输入相应的API Key或服务地址
3. 选择可用的模型
4. 测试连接

## 9. 联系支持

如果以上步骤都无法解决问题，请：

1. 收集错误日志
2. 记录复现步骤
3. 提供系统环境信息
4. 联系技术支持

## 10. 预防措施

### 定期维护
1. 定期更新Ollama和模型
2. 监控系统资源使用
3. 备份重要配置

### 监控设置
1. 设置AI服务健康检查
2. 配置自动重启机制
3. 建立告警通知

---

**最后更新**: 2025-09-05  
**版本**: 1.0  
**适用版本**: 智能写作工坊 v2.0.0+

