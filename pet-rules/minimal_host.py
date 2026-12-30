"""Offline reusable host. Copy this file, pet_kernel.py and an exported JSON together."""
import argparse
import json
from pathlib import Path
from pet_kernel import Kernel, KernelError, read_manifest


def demo(path, event="chat", text="你好", mood="平静", hour=9):
    doc = read_manifest(path)
    kernel = Kernel()  # No shared configuration, chat, desktop or service required.
    mid = kernel.install(doc)  # A newly imported rule is deliberately off.
    context = dict(text=text, mood=mood, hour=hour)
    before = kernel.dispatch(event, **context)
    kernel.enable(mid)
    active = kernel.dispatch(event, **context)
    kernel.disable(mid)
    after = kernel.dispatch(event, **context)
    kernel.remove(mid)
    return {"id": mid, "导入后": before, "启用后": active, "停用后": after,
            "移除后模块数": len(kernel.list_modules())}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="离线运行单个无依赖桌宠 JSON 扩展。")
    p.add_argument("path", nargs="?", default=Path(__file__).with_name("hello.wave.json"))
    p.add_argument("--event", default="chat")
    p.add_argument("--text", default="你好")
    p.add_argument("--mood", default="平静")
    p.add_argument("--hour", type=int, choices=range(24), default=9)
    args = p.parse_args()
    try:
        print(json.dumps(demo(**vars(args)), ensure_ascii=False, indent=2))
    except KernelError as error:
        p.error(str(error))
