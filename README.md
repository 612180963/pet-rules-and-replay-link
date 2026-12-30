# Pet Rules & Replay Link

Offline tools for desktop character creation, motion and replay analysis. Each directory stands alone. Examples use synthetic inputs, with no account, game client or character assets required.

这些组件各自可运行，示例和测试使用合成数据。

| 目录 | 功能 | 在组件目录复跑 |
| --- | --- | --- |
| pet-rules | 默认停用的声明式桌面事件扩展及生命周期 | `python -B verify_pet_kernel.py` |
| triptych | 为三联图建议边界，显式标记并校验后导出 PNG | `python -B -m unittest -v` |
| joint-motion | 计算关节角度和画布局部位移 | `python -B -m unittest -v` |
| replay-link | 以复合执行标识和合法时间窗关联记录，遇歧义拒绝 | `python -B -m unittest -v` |
| paired-evidence | 根据两臂前态证据和干预设计标记比较范围 | `node --test paired_evidence.test.mjs` |

## 三联图

使用 Python 3.10+ 和 Pillow 9.1+。将 Pillow 图像传给 `triptych.suggest(image)`。分隔明确时返回三个可编辑的框，输入不够明确时返回 `None`。调用者可用 `equal_boxes` 建立待审初稿，并为每个框指定语义。将审定的框和标签传给 `crops(image, boxes, labels)` 返回以标签为键的 PNG 字节。默认标签为 `front`、`side`、`back`，可通过 `labels_expected` 指定另一组三个标签。标签由调用者确认。

## 关节动作

使用 Python 3.10+ 标准库。`joint_motion.pose(t, walking=True, action="nod", age=.3)` 返回十个关节的顺时针角度，时间参数以秒计。将 `offset(t, walking=True)` 加到画布基准位置。它是当前帧偏移，逐帧累加会产生漂移。调用者负责绑定骨骼、绘制和事件计时。持续拖动由调用者在松手后结束。

## 配对实验判定

使用 Node.js 20+。`compareFields(keys, left, right, prefix)` 比较双方干预前的同一组 JSON 字段，对象键顺序无关，数组顺序保留。通过 `grade({design, configured, changed, witnessed, level})` 标记整包、混合配置或单干预证据。单干预要求双方前态观测相等且正好一次注册干预。完整仪器覆盖或仅有观测的等级由调用者依据采证范围给出，测试展示缺项和前态不匹配如何区分。结果差异与因果效应需独立判断。

嵌套缺值、空字符串、非有限数字、稀疏数组、循环和超过 64 层的结构均标为 unknown。请显式列出所有必比字段，未列出的键不会参与判断。

```js
// paired-evidence/ · Node.js ES module
import { compareFields, grade } from './paired_evidence.mjs'
const left = { queue: [1, 3], hp: 8 }
const right = { queue: [1, 3] }
const witnessed = compareFields(['queue', 'hp'], left, right, 'before')
console.log(grade({ design: 'single-intervention', configured: true,
  changed: 1, level: 'observed', witnessed })) // unknown
```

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

## 从根目录验证规则与回放关联

```sh
python -B -X utf8 pet-rules/verify_pet_kernel.py
python -B -X utf8 -m unittest discover -s replay-link -v
```

这里只包含规则处理、记录核对和合成样例。界面渲染、游戏模拟和真实对局数据均由使用方自行提供。
