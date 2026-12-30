# 声明式桌宠动作规则内核

以 JSON 描述事件与动作，由宿主消费返回结果。示例使用合成文本。内核、最小宿主与测试只需要 Python 标准库。

```sh
python -B -X utf8 minimal_host.py
python -B -X utf8 minimal_host.py "示例-AI生成放风筝.json" --text "一起放风筝"
python -B -X utf8 verify_pet_kernel.py
```

示例输出动作事件。宿主负责连接界面。导入默认停用，启用后匹配事件，停用后停止触发，移除后模块数归零。


## 更新与恢复

在本目录运行 `python -B -m unittest` 可验证依赖预检、过期预览、恢复和配置保护。调用方负责显示变更并取得用户确认。使用已审阅的快照调用以下接口。

```python
from pet_kernel import Kernel, read_manifest

k = Kernel()
mid = k.install(read_manifest("hello.wave.json"))
old = k.get(mid)
candidate = {**old, "version": "2.0.0"}
k.check_install_dependencies(candidate)
k.install_reviewed(candidate, old)
current, previous = k.get(mid), k.previous(mid)
k.restore_previous(mid, current, previous)
assert k.get(mid) == old
```

每个扩展只保留一个备用版本。恢复后原当前版本转为备用，移除会一并丢弃备用。先停用再替换或恢复，随后按需启用。传入 `Kernel(path, legacy_path=old_path, protected_exports=[other_path])` 后调用 `load()`，新配置不存在时才读取旧配置。新版本写入备用信息后，旧版程序可能无法读取，请另存配置。
