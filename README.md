# Pet Rules & Replay Link

Offline tools for desktop character creation, motion and replay analysis. Each directory stands alone. Examples use synthetic inputs, with no account, game client or character assets required.

这些组件各自可运行，示例和测试使用合成数据。

| 目录 | 功能 | 在组件目录复跑 |
| --- | --- | --- |
| [pet-rules](pet-rules/) | 默认停用的动作规则、依赖预检和单版本回退 | `python -B verify_pet_kernel.py && python -B -m unittest` |
| [triptych](triptych/) | 为三联图建议边界，显式标记并校验后导出 PNG | `python -B -m unittest -v` |
| [joint-motion](joint-motion/) | 计算关节角度和画布局部位移 | `python -B -m unittest -v` |
| [replay-link](replay-link/) | 以复合执行标识和合法时间窗关联记录，遇歧义拒绝 | `python -B -m unittest -v` |
| [paired-evidence](paired-evidence/) | 根据两臂前态证据和干预设计标记比较范围 | `node --test paired_evidence.test.mjs` |
| [rgba-edits](rgba-edits/) | 透明图拆层与同像素绑定复用 | `python -B -m unittest -v` |
| [match-accounting](match-accounting/) | 终局分母、配对、净损失和预算核验 | `node --test accounting.test.mjs` |
| [receipt-review](receipt-review/) | 中断回执、检查点和无效果证据复核 | `python -B -m unittest -v` |
| [sample-rank-audit](sample-rank-audit/) | 样本去重、未知与零值区分、动态榜单逐步并列及帧区间核验 | `python -B -m unittest -v` |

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
python -B -X utf8 -m unittest discover -s pet-rules
python -B -X utf8 -m unittest discover -s replay-link -v
```

这里只包含规则处理、记录核对和合成样例。界面渲染、游戏模拟和真实对局数据均由使用方自行提供。

## RGBA 编辑

在 `rgba-edits` 使用 Python 3.10+ 和 Pillow，执行 `python -B -m unittest -v`。输入一张图和自选像素坐标集合，`split_rgba` 返回原尺寸主体、裁剪后的配件、配件原点。以返回原点放回配件时，可见颜色与透明度可重构。空选择或任一层无可见像素会拒绝。调用者可用原点计算画布锚点。

`choose_binding_source(current, reviewed)` 比较 PNG 解码后的尺寸与 RGBA。相同时返回旧字节，可维持按源图字节记录的绑定。真正发生像素更改时返回新图，由宿主使旧绑定失效。调用前应完成图片解码验证。

## 对局与配对记账

在 `match-accounting` 用 Node.js 20+ 执行 `node --test accounting.test.mjs`。所有测试使用合成数据。

- `countFullRecords` 在单个实验批次、单策略内按种子去重。实验调用者负责明确标记计划截尾。胜率分母取 `counts.win + counts.loss`。冲突记录会拒绝。
- `pairTerminals` 在同一个已选批次的两臂间按种子连接，标记两边胜负组合。计划截尾和任一臂没有观察记录的种子不构成配对。未知终局单列。该输出用于比较终局，不能单独估计因果效应。
- `roundLoss` 区分上轮结算至战前的净变化与战斗期间净损失，缺项返回空值。`summarize` 用连续已对齐的观测区分止损与回血。将缺测或截尾轮用 `null` 字段显式占位。
- `summarizeStats` 保留原生停止原因、候选完成范围和是否达到上限。调用者可用 `assertEntry` 和 `assertRehearsalInput` 对比两臂记录的同一前态及有序输入。
