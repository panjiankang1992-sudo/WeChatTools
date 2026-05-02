# Quickstart: 微信自动发送朋友圈

**Feature**: 微信自动发送朋友圈
**Date**: 2026-05-01

## 环境要求

- Python 3.8+
- 无需额外依赖（使用标准库）

## 安装

```bash
# 克隆项目
cd D:\MyCode\WeChatTools

# 检查 Python 版本
python --version
```

## 配置

1. 复制配置文件模板：
   ```bash
   copy config.example.json config.json
   ```

2. 编辑 `config.json`：
   ```json
   {
     "log_dir": "log",
     "data_dir": "data/moments",
     "media_dir": "data/media",
     "retention_days": 7,
     "log_max_files": 10,
     "log_max_size": 2097152,
     "threadpool_size": 10
   }
   ```

## 使用方法

### 读取并保存昨日朋友圈

```bash
python main.py read
```

**说明**: 自动读取昨日发送的朋友圈内容，保存到 `data/moments/YYYY-MM-DD.json`

---

### 重发朋友圈

```bash
# 重发昨日的朋友圈
python main.py send

# 重发指定日期的朋友圈
python main.py send --date 2026-04-30
```

**说明**: 读取指定日期的任务数据，执行重发操作

---

### 列出可用日期

```bash
python main.py list
```

**输出示例**:
```
可用日期:
- 2026-05-01 (3 条任务)
- 2026-04-30 (1 条任务)
- 2026-04-29 (2 条任务)
```

---

### 清理过期数据

```bash
python main.py clean
```

**说明**: 删除 7 天前的任务数据和日志文件

---

## 公共组件使用

### 日志组件

```python
from utils.logger import get_logger

logger = get_logger(__name__)
logger.info("这是一条信息日志")
logger.warning("这是一条警告日志")
logger.error("这是一条错误日志")
```

**输出位置**: `log/wechat_tools_YYYYMMDD.log`

---

### 配置组件

```python
from utils.config import Config

# 获取配置值，默认为 "default_value"
value = Config.get("key_name", "default_value")

# 获取嵌套配置
log_dir = Config.get("log_dir", "log")
```

---

### 线程池组件

```python
from utils.threadpool import ThreadPool

# 提交单个任务
pool = ThreadPool()
pool.submit(my_function, arg1, arg2)

# 批量提交任务
results = pool.map(my_function, [arg1, arg2, arg3])

# 等待所有任务完成
pool.shutdown()
```

---

## 目录结构

```
WeChatTools/
├── main.py              # CLI 入口
├── config.json          # 配置文件
├── utils/
│   ├── __init__.py
│   ├── logger.py        # 日志组件
│   ├── config.py        # 配置组件
│   └── threadpool.py    # 线程池组件
├── services/
│   ├── __init__.py
│   ├── moments.py       # 朋友圈业务
│   └── scheduler.py     # 定时调度
├── data/
│   └── moments/         # 任务数据存储
│       └── YYYY-MM-DD.json
├── log/                 # 日志输出
└── README.md
```

## 常见问题

**Q: 日志文件占用太多空间怎么办？**
A: 修改 `config.json` 中的 `log_max_files` 和 `retention_days`，或定期运行 `python main.py clean`

**Q: 配置文件不存在会怎样？**
A: 使用默认值，不会报错

**Q: 如何查看详细日志？**
A: 运行前设置环境变量 `LOG_LEVEL=DEBUG`
