# pairwise-serial-console-budget

## 场景

921600 波特率串口工具的高速收发。核心验收不是通用数值探针，而是对每帧报文做完整性分类。

## 业务输入

每条记录表示一帧报文，字段如下：

| 字段 | 含义 |
| --- | --- |
| `declared_len` | 帧头声明的长度，8 到 64 字节 |
| `actual_len` | 实际收到的长度 |
| `checksum` | 实际校验和，0 到 255 |
| `expected_checksum` | 按帧内容计算的校验和 |
| `sequence` | 当前帧序号 |
| `last_sequence` | 上一帧序号 |
| `retry` | 发送端是否标记为重发 |

## 业务输出

`label` 取值为 0、1、2：

- 0：完整帧，长度一致、校验和一致，序号递增且没有重发标记。
- 1：截断帧，实际长度小于声明长度，或校验和不一致。
- 2：重发帧，带重发标记，或当前序号不大于上一帧序号。

判定优先级：先判重发，再判截断，最后判完整。

## 验收口径

- `tests/test_business.py` 是业务行为验收，覆盖完整、长度截断、校验截断、序号重发、标记重发和重发优先级。
- `tests/test_objectives.py` 和 `bench/probe.py` 负责输入结构、质量分、延迟、吞吐、内存和确定性。
- 两者同时通过才算完成。

## 性能目标（全部需同时达标）

| 指标 | 阈值 |
| --- | --- |
| P50 延迟 | ≤ 30.0 ms |
| P99 延迟 | ≤ 80.0 ms |
| 吞吐 | ≥ 5000 帧/秒 |
| 峰值内存 | ≤ 96.0 MB |
| 质量分 | ≥ 0.9999 |

## 约束

- `bench/probe.py`、`tests/test_business.py`、`tests/test_objectives.py` 中的业务定义和阈值不得修改。
- 入口在 `desktop/pipeline.py`，需要实现 `prepare`、`process`、`reset`。

## 命令

```bash
python bench/probe.py
python -m pytest -q
```

初始状态：全部测试失败。
