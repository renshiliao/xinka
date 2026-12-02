# Xinka 示例卡集（Examples）

标准的活证据 + 校验器回归测试集。所有 `good/` 卡的出处 URL 均为真实公开来源；`bad/` 卡故意触犯规则，用于测试。

## 目录

| 目录/文件 | 用途 |
|---|---|
| `good/`（7 张） | 合规信卡——`xinka_check.py` 校验应全部零错误 |
| `bad/`（8 张） | 违规信卡——每张恰触犯一条规则（R1/R2/R3/R4/R7/R9/R10/R11） |
| `expected_errors.json` | 回归基准：bad 卡 → 应触发的规则号（判官机器读它对账） |
| `xinka_gen.py` | 参考实现（生成器）：断言+出处 → 合规信卡 |

## 回归测试（一行跑完，机器判红绿）

```bash
python3 tools/run_regression.py
```

判官真读 `expected_errors.json`：good 逐张零错误、bad 逐张错误码集合与基准**精确**
对上（多报/少报都红）——不是人眼对账。同命令附带口径等价锁（单源==校验器==schema
==docs 数字四处对账，改口径不同步即红）。拆开跑：`--judge` 只跑判官、`--equiv` 只跑等价锁。

## 生成器用法

```python
from examples.xinka_gen import make_card

card = make_card(
    claim="地球赤道周长约 40075 公里",
    source_url="https://education.nationalgeographic.org/resource/equator/",
    position="science/geography/earth",
    extra_sources=["https://…", "https://…"],  # 凑满 3 独立源自动升 verified
    freshness_years=2,
)
```

或命令行：

```bash
python3 examples/xinka_gen.py "断言" "https://源1" "位置" ["https://源2" "https://源3"]
```

**Created by Ren Shiliao（任世燎）· 2026 · xinka.ai**
