# Scripts 目录说明

本目录包含用于维护和更新 CherryQuant 项目数据的脚本。

## 脚本列表

### 1. update_futures_config.py

**功能**：更新期货相关数据字典，包括期货品种的交易时间、交易手续费、保证金、合约乘数等详细信息。

**使用方法**：

```bash
uv run python scripts/update_futures_config.py
```

**数据来源**：

- 期货手续费和保证金信息：从 akshare 获取 (<https://akshare.akfamily.xyz/data/futures/futures.html>)
- 期货交易时间：从 akshare 文档实时解析 (<https://akshare.akfamily.xyz/_sources/data/futures/futures.md.txt>)

**输出**：

- 更新 `config/futures_config.toml` 文件
- 原始配置文件备份为 `config/futures_config.toml.bak`
- 生成更新报告 `config/update_report_YYYYMMDD_HHMMSS.txt`

**更新内容**：

- 期货品种名称和代码
- 交易时间配置（动态解析并映射到预定义的交易时间模板）
- 合约乘数（multiplier）
- 最小跳动价位（min_tick）
- 做多/做空保证金率（long/short margin rate）
- 开仓/平仓手续费率（open/close fee rate）
- 开仓/平仓/平今手续费（open/close/close today fee per lot）
- 最新价格、成交量和持仓量等实时数据

**注意事项**：

1. 脚本运行前确保已安装 `akshare`、`toml`、`requests` 库
2. 脚本会自动备份原始配置文件
3. 如果遇到网络问题，可能需要多次运行
4. 配置文件现在分为基本产品信息和详细产品信息两部分

## 依赖项

脚本需要以下 Python 包：

- akshare：用于获取期货数据
- toml：用于处理TOML配置文件
- pandas：数据处理
- requests：用于获取akshare文档内容
- beautifulsoup4：用于解析HTML内容（备用）
- schedule：用于定时任务调度

这些依赖可以通过以下命令安装：

```bash
uv add akshare toml pandas requests beautifulsoup4
```

## 配置文件结构

`config/futures_config.toml` 文件结构如下：

1. **交易时间模板** (trading_hours)：
   - day_only：仅日盘交易
   - cffex_stock_index：中金所股指期货专用时间
   - day_and_night_23：日盘+夜盘至23:00
   - day_and_night_01：日盘+夜盘至次日01:00
   - day_and_night_0230：日盘+夜盘至次日02:30

2. **交易所配置** (exchanges)：
   - 每个交易所包含基础信息和品种列表
   - 基本品种信息 (products)：包含名称和交易时间模板
   - 详细品种信息 (detailed_products)：包含合约乘数、保证金率、手续费等详细信息

3. **详细品种信息字段**：
   - multiplier：合约乘数
   - min_tick：最小跳动价位
   - long/short_margin_rate：做多/做空保证金率
   - long/short_margin_per_lot：做多/做空每手保证金
   - open/close_fee_rate：开仓/平仓费率
   - open/close/close_today_fee_per_lot：开仓/平仓/平今每手手续费
   - last_settlement/last_close/latest_price：上日结算价/收盘价/最新价
   - volume/open_interest：成交量/持仓量
   - update_time：数据更新时间

## 贡献

### 2. schedule_update.py

**功能**：定期更新期货配置文件的调度脚本。

**使用方法**：

1. 立即执行更新：

```bash
uv run python scripts/schedule_update.py --update
```

2. 设置每日定时更新（如每天早上8点）：

```bash
uv run python scripts/schedule_update.py --daily 08:00
```

3. 设置一次性定时更新：

```bash
uv run python scripts/schedule_update.py --at "08:00"
```

4. 设置周期性任务（每隔N小时）：

```bash
uv run python scripts/schedule_update.py --interval 24
```

5. 生成crontab条目（便于系统级定时任务）：

```bash
uv run python scripts/schedule_update.py --crontab 08:00
```

**特点**：

- 支持多种调度方式（立即执行、每日定时、周期性、一次性）
- 生成日志文件记录更新历史
- 可以生成crontab条目，方便集成到系统定时任务
- 错误处理和通知机制
- 支持动态解析交易时间和获取详细期货信息

## 定期更新建议

建议将期货配置更新设置为定期任务，以确保数据的时效性。以下是几种实现方式：

1. **使用schedule_update.py脚本**：

   ```bash
   # 生成crontab条目
   uv run python scripts/schedule_update.py --crontab 08:00

   # 然后添加到系统crontab中
   crontab -e
   ```

2. **直接使用crontab**：

   ```bash
   0 8 * * * cd /path/to/CherryQuant && uv run python scripts/update_futures_config.py >> /path/to/CherryQuant/logs/update.log 2>&1
   ```

3. **使用系统级任务调度器**（如systemd timer）

更新频率建议：

- 交易手续费和保证金：每工作日更新一次
- 交易时间：仅在交易所通知变更时更新（脚本会自动从文档解析）
- 品种信息：每月更新一次或新品种上市时更新
- 合约乘数和保证金率：每日更新（与手续费同步）

## 脚本开发规范

如果您需要添加新的数据更新脚本，请遵循以下规范：

1. 脚本应包含详细的文档字符串和注释
2. 脚本应该能够备份原始配置文件
3. 脚本应该生成更新报告
4. 脚本应该能够处理异常情况并提供有意义的错误信息
5. 新脚本应在此 README 中添加说明

---

### 3. benchmark_write_performance.py

**功能**：对比 `update_one` 单条写入 vs `bulk_write` 批量写入的性能（用于第04课 bulk_write 教学验证）。

**使用方法**：

```bash
.venv/bin/python scripts/benchmark_write_performance.py
```

**注意事项**：

- 需要本地 MongoDB 可用
- 使用独立集合 `klines_benchmark`，脚本结束会自动 `drop()` 清理
