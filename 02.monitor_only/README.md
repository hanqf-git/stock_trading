# 02.monitor_only

最小化股价提醒系统：

- 只做观测，不下单。
- 轮询指定股票价格。
- 当价格高于 `upper` 或低于 `lower` 时输出提醒。

## 1. 安装依赖

```bash
pip install -r requirements.txt
```

## 2. 配置

编辑 `config.example.json`：

- `provider`: `mock` 或 `yahoo`
- `poll_interval_sec`: 轮询间隔（秒）
- `watchlist`: 监控列表
  - `symbol`: 股票代码
  - `lower`: 低价阈值
  - `upper`: 高价阈值

## 3. 运行

执行一次：

```bash
python app.py --config config.example.json --once
```

持续运行：

```bash
python app.py --config config.example.json
```

按 `Ctrl+C` 停止。
