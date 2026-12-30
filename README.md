# Pet Rules & Replay Link

Two independent Python tools for offline use. Pet Rules turns declarative JSON into desktop companion actions. Replay Link verifies that an incident points to one specific replay row. Both run with the standard library and synthetic examples.

两个可以分开使用的 Python 工具。建议使用 Python 3.10 或更高版本，无需安装依赖、申请密钥或下载游戏资源。

## [桌宠动作规则](pet-rules/)

想让桌宠听到「放风筝」就挥手？把触发条件和动作写进 JSON，宿主只需处理返回的动作列表。扩展默认关闭，不能注册 Python 回调。依赖临时不可用时，内核会暂停相关规则，保留用户原有的启用选择。

从仓库根目录运行下面的示例，观察同一条消息在导入、启用、停用和移除后的结果。

```sh
python -B -X utf8 pet-rules/minimal_host.py "pet-rules/示例-AI生成放风筝.json" --text "一起放风筝"
```

## [回放证据定位](replay-link/)

从一条损失记录跳转到回放时，即使回合相同，也可能选错实验或策略。这个从卫戍协议离线分析中提炼的函数先找唯一的实验、策略、种子和回合组合，再逐项比对四个指标。重复记录会返回 ambiguous，即使其中一条的数值完全吻合也不会自动选中。

```python
# Run from replay-link/
from replay_link import link

event = dict(experiment="demo", strategy="baseline", seed=42, round=3,
             before=10, after=8, loss=2, leaks=1)
assert link(event, [event]) == (event, None)
assert link(event, [dict(event, loss=1)]) == (None, "metrics_mismatch")
assert link(event, [event, dict(event, loss=1)]) == (None, "ambiguous")
```

## 运行全部测试

```sh
python -B -X utf8 pet-rules/verify_pet_kernel.py
python -B -X utf8 -m unittest discover -s replay-link -v
```

这里只包含规则处理、记录核对和合成样例。界面渲染、游戏模拟和真实对局数据均由使用方自行提供。
