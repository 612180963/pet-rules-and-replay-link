# 声明式桌宠动作规则内核

以 JSON 描述事件与动作，由宿主消费返回结果。示例使用合成文本。内核、最小宿主与测试只需要 Python 标准库。

```sh
python -B -X utf8 minimal_host.py
python -B -X utf8 minimal_host.py "示例-AI生成放风筝.json" --text "一起放风筝"
python -B -X utf8 verify_pet_kernel.py
```

示例输出动作事件。宿主负责连接界面。导入默认停用，启用后匹配事件，停用后停止触发，移除后模块数归零。

