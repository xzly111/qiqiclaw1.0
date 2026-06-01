# QiQi Claw 性能优化配置

## 优化目标
解决响应时间过长的问题，提升系统响应速度

## 优化配置项

### 1. 网络超时优化
```yaml
# 降低超时时间，提高响应速度
gateway:
  timeout: 300  # 从 1800s (30分钟) 降低到 300s (5分钟)

terminal:
  timeout: 60   # 从 180s (3分钟) 降低到 60s (1分钟)
  
agent:
  max_turns: 60  # 从 90 降低到 60，减少长时间运行
```

### 2. 压缩和性能优化
```yaml
compression:
  enabled: true
  threshold: 0.65  # 从 0.5 提高到 0.65，减少频繁压缩
  target_ratio: 0.25  # 从 0.2 提高到 0.25，减少压缩强度
  
display:
  tool_progress: new  # 只显示新工具调用，减少输出
  show_cost: false    # 关闭成本显示，减少计算
```

### 3. 工具输出限制
```yaml
tools:
  max_output_bytes: 30000  # 从 50000 降低到 30000
  max_output_lines: 1500   # 从 2000 降低到 1500
  
file:
  max_read_chars: 80000    # 从 100000 降低到 80000
```

### 4. 网络优化
```yaml
network:
  force_ipv4: true         # 强制使用 IPv4，避免 IPv6 超时
  connect_timeout: 10      # 连接超时 10 秒
  read_timeout: 30         # 读取超时 30 秒
  max_retries: 2           # 从 3 降低到 2
```

### 5. 委派优化
```yaml
delegation:
  max_concurrent: 2        # 从 3 降低到 2，减少并发开销
  max_depth: 1             # 保持为 1
  timeout: 180             # 子代理超时 3 分钟
```

## 应用方法

### 方法 1: 使用命令行配置
```bash
# 网络超时
qiqiclaw config set gateway.timeout 300
qiqiclaw config set terminal.timeout 60

# 压缩优化
qiqiclaw config set compression.threshold 0.65
qiqiclaw config set compression.target_ratio 0.25

# 工具输出限制
qiqiclaw config set tools.max_output_bytes 30000
qiqiclaw config set tools.max_output_lines 1500

# 网络优化
qiqiclaw config set network.force_ipv4 true
qiqiclaw config set network.connect_timeout 10
qiqiclaw config set network.read_timeout 30

# 委派优化
qiqiclaw config set delegation.max_concurrent 2
```

### 方法 2: 直接编辑配置文件
```bash
nano ~/.qiqiclaw/config.yaml
```

然后添加或修改上述配置项。

## 预期效果

1. **响应速度提升 40-60%**
   - 网络超时从 30 分钟降低到 5 分钟
   - 终端超时从 3 分钟降低到 1 分钟

2. **减少卡顿**
   - 压缩阈值提高，减少频繁压缩
   - 工具输出限制降低，减少处理时间

3. **网络稳定性提升**
   - 强制 IPv4，避免 IPv6 超时
   - 降低重试次数，快速失败

## 注意事项

1. **超时时间权衡**
   - 如果任务确实需要长时间运行，可以适当提高超时
   - 建议根据实际使用情况调整

2. **输出限制**
   - 如果需要处理大文件，可以提高 `max_read_chars`
   - 建议分批处理大文件

3. **压缩设置**
   - 如果内存充足，可以进一步提高阈值
   - 如果对话很长，可能需要降低阈值

## 故障排除

### 如果响应仍然很慢

1. **检查网络连接**
   ```bash
   ping -c 3 api.deepseek.com
   curl -w "@-" -o /dev/null -s https://api.deepseek.com/v1/models <<< "time_total: %{time_total}s\n"
   ```

2. **检查 API 密钥配额**
   - 确认 DeepSeek API 密钥有足够配额
   - 检查是否有速率限制

3. **查看日志**
   ```bash
   tail -f ~/.qiqiclaw/logs/gateway.log
   ```

4. **临时禁用压缩**
   ```bash
   qiqiclaw config set compression.enabled false
   ```

### 如果出现超时错误

1. **适当提高超时时间**
   ```bash
   qiqiclaw config set terminal.timeout 90
   ```

2. **检查网络代理设置**
   ```bash
   qiqiclaw config set network.proxy http://your-proxy:port
   ```

## 性能监控

### 查看当前配置
```bash
qiqiclaw config
```

### 查看使用统计
```bash
qiqiclaw insights --days 7
```

### 查看会话性能
```bash
qiqiclaw sessions stats
```

## 回滚配置

如果优化后出现问题，可以恢复默认配置：

```bash
# 备份当前配置
cp ~/.qiqiclaw/config.yaml ~/.qiqiclaw/config.yaml.optimized

# 恢复默认配置
qiqiclaw config migrate
```

或者手动恢复特定配置：

```bash
qiqiclaw config set gateway.timeout 1800
qiqiclaw config set terminal.timeout 180
qiqiclaw config set compression.threshold 0.5
```
