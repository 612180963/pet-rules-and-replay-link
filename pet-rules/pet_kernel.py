"""Host-owned callables and data-only pet rules. No plugin imports or code evaluation."""
from contextlib import contextmanager
from copy import deepcopy
import json
import os
from pathlib import Path
import re
import tempfile
import time

SCHEMA = 1
MAX_BYTES = 32 * 1024
MAX_MODULES = 64
MAX_RULES = 24
CONFIG_BYTES = 3 * 1024 * 1024
EVENTS = ("chat", "reply", "click", "pat", "drag", "idle", "hour", "speak")
EMOTIONS = ("平静", "开心", "生气", "难过", "疑惑", "害羞", "警觉", "困倦")
ACTIONS = ("idle", "look", "wave", "nod", "shy", "guard", "battle", "slash",
           "sheath", "rest", "pat", "drag", "click", "turn")
ID_PATTERN = r"[a-z][a-z0-9_-]{0,23}(?:\.[a-z][a-z0-9_-]{0,23}){0,3}"
VERSION_PATTERN = r"(?:0|[1-9][0-9]{0,2})(?:\.(?:0|[1-9][0-9]{0,2})){2}"
_EFFECTS = ("action", "emotion", "message", "intensity")


class KernelError(ValueError):
    """Safe to present to users. No source text, filenames or traceback included."""


def _check(valid, msg):
    if not valid:
        raise KernelError(msg)


def _fields(obj, required, optional=()):
    _check(type(obj) is dict and set(required) <= obj.keys()
           and not obj.keys() - set(required) - set(optional), "字段缺失或含不支持的字段")


def _id(value):
    _check(type(value) is str and len(value) <= 64 and re.fullmatch(ID_PATTERN, value),
           "模块编号无效，请使用小写字母开头的英文、数字、点、横线或下划线")
    return value


def _string(value, limit, blank=False):
    _check(type(value) is str and len(value) <= limit and value.isprintable()
           and (blank or value.strip()), f"请填写不超过 {limit} 字的单行纯文本")
    return value.strip()


def _meta(mid, name, version, requires, description):
    mid = _id(mid)
    _check(type(version) is str and re.fullmatch(VERSION_PATTERN, version), "版本号请用 1.0.0 形式")
    _check(type(requires) is list and len(requires) <= 12, "依赖必须是最多 12 项的数组")
    deps = [_id(k) for k in requires]
    _check(len(deps) == len(set(deps)) and mid not in deps, "依赖有重复或指向自己")
    return dict(id=mid, name=_string(name, 40), version=version, requires=deps,
                description=_string(description, 160, True))


def _rule(raw):
    _fields(raw, ("event",), ("contains", "hour", "mood") + _EFFECTS)
    r = raw.copy()
    _check(r["event"] in EVENTS, "未知触发事件")
    if "contains" in r:
        _check(r["event"] in ("chat", "reply"), "关键词只能用于聊天或回复")
        r["contains"] = _string(r["contains"], 40)
    if "hour" in r:
        _check(type(r["hour"]) is int and 0 <= r["hour"] <= 23, "小时须为 0 至 23 的整数")
    for field in ("mood", "emotion"):
        if field in r:
            _check(r[field] in EMOTIONS, "情绪不在允许的列表中")
    if "action" in r:
        _check(r["action"] in ACTIONS, "动作不在允许的列表中")
    if "intensity" in r:
        _check(type(r["intensity"]) in (int, float) and 0 <= r["intensity"] <= 1,
               "动作幅度应在 0 至 1 之间")
    if "message" in r:
        r["message"] = _string(r["message"], 100)
    _check(any(k in r for k in _EFFECTS[:3]), "每条规则至少要有一个动作、表情或提示")
    return r


def _encode(data):
    return (json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n").encode("utf-8")


def validate(obj):
    """Validate and detach a v1 declaration. No path or arbitrary callable fields."""
    _fields(obj, ("schema", "id", "name", "version", "rules"), ("requires", "description"))
    _check(type(obj["schema"]) is int and obj["schema"] == SCHEMA, "仅支持扩展格式 1")
    d = _meta(obj["id"], obj["name"], obj["version"], obj.get("requires", []), obj.get("description", ""))
    _check(d["id"].split(".")[0] != "core", "core 为内置模块保留")
    rules = obj["rules"]
    _check(type(rules) is list and 1 <= len(rules) <= MAX_RULES, "每个扩展需要 1 至 24 条规则")
    d.update(schema=SCHEMA, rules=[_rule(r) for r in rules])
    _check(len(_encode(d)) <= MAX_BYTES, "扩展不能超过 32 KiB")
    return d


def _unique(pairs):
    d = {}
    for key, value in pairs:
        _check(key not in d, "JSON 字段重复")
        d[key] = value
    return d


def _decode(text, limit):
    _check(type(text) in (str, bytes) and len(text) <= limit, "内容类型不正确或超出容量")
    try:
        if isinstance(text, bytes):
            text = text.decode("utf-8-sig")
        _check(len(text.encode("utf-8")) <= limit, "文件超出容量")
        return json.loads(text, object_pairs_hook=_unique)
    except KernelError:
        raise
    except (ValueError, RecursionError) as exc:
        raise KernelError("无法读取 UTF-8 JSON") from exc


def parse(text):
    return validate(_decode(text, MAX_BYTES))


def _local(path):
    try:
        p = Path(path)
        raw = str(p)
        _check(not raw.startswith(("//", "\\\\")) and "\x00" not in raw
               and ":" not in raw[len(p.drive):] and not p.is_symlink(),
               "请选择本地普通文件")
        return p.absolute()
    except (OSError, TypeError):
        raise KernelError("本地文件路径无效") from None


def _read(p, limit):
    try:
        if not p.exists():
            return None
        _check(p.is_file() and not p.is_symlink(), "请选择普通文件")
        with p.open("rb") as stream:
            data = stream.read(limit + 1)
        _check(len(data) <= limit, "文件过大")
        return data
    except OSError:
        raise KernelError("读取失败，请检查文件权限") from None


def read_manifest(path):
    p = _local(path)
    _check(p.suffix.lower() == ".json", "请选择 JSON 扩展文件")
    data = _read(p, MAX_BYTES)
    _check(data is not None, "未找到扩展文件")
    return parse(data)


def _write(p, payload):
    """Flush to a sibling first. Never truncate the previous working file."""
    tmp = None
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=p.parent, delete=False) as f:
            tmp = Path(f.name)
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, p)
    except OSError:
        raise KernelError("写入失败，原文件未更新") from None
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


@contextmanager
def _lock(path):
    """Short cross-process writer lock, released by the OS on exit."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = path.with_name(path.name + ".lock")
    _check(not lock.is_symlink(), "配置锁文件无效")
    with lock.open("a+b") as f:
        f.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def _graph(mods, active):
    _check(len(mods) <= MAX_MODULES, "模块数量超过 64 个")
    _check(active <= mods.keys(), "存在未知启用项")
    seen, visiting = set(), set()
    def check(mid):
        if mid in seen:
            return
        _check(mid not in visiting, "模块存在循环依赖")
        visiting.add(mid)
        for dep in mods[mid]["requires"]:
            _check(dep in mods, "请先安装依赖模块 " + dep)
            _check(mid not in active or dep in active, mid + " 需要先启用 " + dep)
            check(dep)
        visiting.remove(mid)
        seen.add(mid)
    for mid in mods:
        check(mid)


class Kernel:
    """Single GUI-thread registry. Only the trusted host registers Python handlers."""
    def __init__(self, path=None, *, legacy_path=None, protected_exports=()):
        self.path = _local(path) if path is not None else None
        self.legacy_path = _local(legacy_path) if legacy_path is not None else None
        self._export_config_paths = tuple(Path(p).absolute() for p in
            (self.path,self.legacy_path,*protected_exports) if p is not None)
        self._mods, self._handlers, self._defaults = {}, {}, {}
        self._active, self._errors = set(), {}
        self._missing, self._blocked = {}, {}
        self._listeners = []
        self._notifying = False
        self._snapshot = None
        self._previous = {}
        self._loaded = path is None

    def subscribe(self, callback):
        _check(callable(callback), "无效的事件监听器")
        self._listeners.append(callback)
        def cancel():
            if callback in self._listeners:
                self._listeners.remove(callback)
        return cancel

    def _notify(self):
        self._blocked = self._unavailable(self._mods)
        if self._notifying:
            return
        self._notifying = True
        try:
            for cb in self._listeners.copy():
                try:
                    cb()
                except Exception:
                    # A failed panel must not veto a committed change or another panel.
                    continue
        finally:
            self._notifying = False

    def _unavailable(self, mods):
        # Never persist a temporary hardware or packaging failure as a preference.
        blocked = self._missing.copy()
        if not blocked:
            return blocked
        seen = set()
        def visit(mid):
            if mid in blocked or mid in seen:
                return
            seen.add(mid)
            for dep in mods[mid]["requires"]:
                visit(dep)
                if dep in blocked:
                    blocked[mid] = "依赖暂不可用：" + dep
                    break
        for mid in mods:
            visit(mid)
        return blocked

    def mark_unavailable(self, id, reason):
        _check(_id(id) in self._handlers, "仅支持标记已注册的内置模块")
        self._missing[id] = _string(reason, 160)
        self._notify()

    def mark_available(self, id):
        _check(_id(id) in self._handlers, "仅支持恢复已注册的内置模块")
        self._missing.pop(id, None)
        self._notify()

    def register_builtin(self, id, name, handler=None, requires=(), version="1.0.0",
                         description="", enabled=True, replace=False):
        _check(handler is None or callable(handler), "内置模块处理器无效")
        _check(type(enabled) is bool and type(replace) is bool, "启用和替换须为布尔值")
        _check(isinstance(requires, (list, tuple)), "依赖需要数组")
        d = _meta(id, name, version, list(requires), description)
        _check(id not in self._mods or (replace and id in self._handlers), "模块编号已存在")
        mods, active = self._mods.copy(), self._active.copy()
        mods[id] = d
        if id not in self._mods and enabled:
            active.add(id)
        _graph(mods, active)
        self._mods, self._active = mods, active
        self._handlers[id] = handler
        self._defaults[id] = enabled
        self._errors.pop(id, None)
        self._notify()
        return id

    def load(self):
        if self.path is None:
            return
        raw = _read(self.path, CONFIG_BYTES)
        initial = _read(self.legacy_path, CONFIG_BYTES) if raw is None and self.legacy_path else raw
        mods = {k: self._mods[k] for k in self._handlers}
        active = {k for k in mods if self._defaults[k]}
        previous = {}
        if initial is not None:
            config = _decode(initial, CONFIG_BYTES)
            _fields(config, ("schema", "builtins", "extensions"))
            _check(type(config["schema"]) is int and config["schema"] == SCHEMA, "模块配置版本无效")
            builtins, extensions = config["builtins"], config["extensions"]
            _check(type(builtins) is dict and type(extensions) is list and
                   len(extensions) + len(builtins) <= MAX_MODULES, "模块配置数量无效")
            for mid, flag in builtins.items():
                _check(_id(mid) in mods and type(flag) is bool, "未知内置模块或状态无效")
                active.add(mid) if flag else active.discard(mid)
            for row in extensions:
                _fields(row, ("manifest", "enabled"), ("previous",))
                d = validate(row["manifest"])
                mid = d["id"]
                _check(mid not in mods and type(row["enabled"]) is bool, "模块重复或状态无效")
                mods[mid] = d
                if "previous" in row:
                    older = validate(row["previous"])
                    _check(older["id"] == mid and older != d, "备用版本与模块不匹配")
                    previous[mid] = older
                if row["enabled"]:
                    active.add(mid)
        _graph(mods, active)
        self._mods, self._active, self._snapshot = mods, active, raw
        self._previous = previous
        self._loaded = True
        self._errors.clear()
        self._notify()

    def _commit(self, mods, active, changed=None, previous=None):
        _graph(mods, active)
        previous = self._previous if previous is None else previous
        if self.path is not None:
            extensions = []
            for key, manifest in mods.items():
                if key not in self._handlers:
                    row = dict(manifest=manifest, enabled=key in active)
                    if key in previous:
                        row["previous"] = previous[key]
                    extensions.append(row)
            payload = _encode(dict(schema=SCHEMA, builtins={k:k in active for k in self._handlers},
                                   extensions=extensions))
            _check(len(payload) <= CONFIG_BYTES, "模块配置超出容量")
            try:
                with _lock(self.path):
                    existing = _read(self.path, CONFIG_BYTES)
                    _check((self._loaded or existing is None) and existing == self._snapshot,
                           "模块配置已变化，请重新加载再试")
                    _write(self.path, payload)
            except OSError:
                raise KernelError("配置正在使用或无法写入") from None
            self._snapshot, self._loaded = payload, True
        self._mods, self._active, self._previous = mods, active, previous
        if changed is not None:
            self._errors.pop(changed, None)
        self._notify()

    def save(self):
        self._commit(self._mods.copy(), self._active.copy())

    def list_modules(self):
        return [dict(deepcopy(d), builtin=k in self._handlers, enabled=self.is_enabled(k),
                     requested=k in self._active, available=k not in self._blocked,
                     error=self._blocked.get(k, self._errors.get(k, "")))
                for k,d in self._mods.items()]

    def get(self, id):
        _check(_id(id) in self._mods, "未安装此模块")
        return deepcopy(self._mods[id])

    def is_enabled(self, id):
        return id in self._active and id not in self._blocked

    def install(self, obj, replace=False, enabled=False):
        d = validate(obj)
        mid = d["id"]
        _check(type(replace) is bool and type(enabled) is bool, "启用和替换须为布尔值")
        _check(mid not in self._handlers, "不能替换内置模块")
        _check(replace or mid not in self._mods, "同名编号已存在，请明确选择替换")
        mods, active = self._mods.copy(), self._active.copy()
        mods[mid] = d
        active.add(mid) if enabled else active.discard(mid)
        if enabled:
            _graph(mods, active)
            blocked = self._unavailable(mods)
            _check(mid not in blocked, blocked.get(mid, "模块暂不可用"))
        previous = self._previous.copy()
        if mid in self._mods and self._mods[mid] != d:
            previous[mid] = self._mods[mid]
        self._commit(mods, active, mid, previous)
        return mid

    def previous(self, id):
        self.get(id)
        return deepcopy(self._previous.get(id))

    def check_install_dependencies(self, obj):
        """Validate the candidate dependency graph without changing the registry."""
        candidate = validate(obj)
        key = candidate["id"]
        modules = dict(self._mods)
        modules[key] = candidate
        _graph(modules, self._active - {key})

    def install_reviewed(self, obj, expected):
        """Apply an explicitly confirmed declaration against its reviewed version."""
        d = validate(obj)
        mid = d["id"]
        _check(mid not in self._handlers, "不能覆盖内置模块")
        _check(self._mods.get(mid) == expected, "已安装版本变化，请重新验证")
        if d == expected:
            return mid
        _check(mid not in self._active, "请先停用当前扩展，再替换或恢复")
        return self.install(d, replace=expected is not None)

    def restore_previous(self, id, current, previous):
        _check(previous is not None and self.previous(id) == previous, "备用版本变化，请重新预览")
        return self.install_reviewed(previous, current)

    def import_file(self, path, replace=False, enabled=False):
        return self.install(read_manifest(path), replace=replace, enabled=enabled)

    def _checked_export_path(self, target):
        message = "不能覆盖工作台配置，请另存为独立的扩展 JSON 文件"
        try:
            destination = target.resolve()
            for profile in self._export_config_paths:
                _check(destination != profile.resolve(),message)
                try:
                    same = destination.samefile(profile)
                except FileNotFoundError:
                    continue
                _check(not same,message)
        except (OSError,RuntimeError):
            raise KernelError("无法确认导出位置，请选择其他本机位置") from None
        return destination

    def export_file(self, id, path):
        d = self.get(id)
        _check(id not in self._handlers, "内置模块不支持导出代码")
        p = _local(path)
        _check(p.suffix.lower() == ".json", "请导出为 JSON 文件")
        _write(self._checked_export_path(p),_encode(d))

    def enable(self, id):
        self.get(id)
        _check(id not in self._blocked, self._blocked.get(id, "模块暂不可用"))
        self._commit(self._mods.copy(), self._active | {id}, id)

    def disable(self, id):
        self.get(id)
        self._commit(self._mods.copy(), self._active - {id}, id)

    def remove(self, id):
        self.get(id)
        _check(id not in self._handlers, "内置模块只能停用")
        mods = self._mods.copy()
        del mods[id]
        previous = self._previous.copy()
        previous.pop(id, None)
        self._commit(mods, self._active - {id}, id, previous)

    def invoke(self, id, *args, fallback=None, **kwargs):
        handler = self._handlers.get(id)
        if not self.is_enabled(id) or handler is None:
            return fallback
        try:
            result = handler(*args, **kwargs)
        except Exception:
            if id not in self._errors:
                self._errors[id] = "处理失败，已回退"
                self._notify()
            return fallback
        if self._errors.pop(id, None):
            self._notify()
        return result

    def dispatch(self, event, **context):
        """Return only literal effects. No code, message text or context is forwarded."""
        _check(event in EVENTS, "未知触发事件")
        text = context.get("text", "")
        text = text[:4096].casefold() if isinstance(text, str) else ""
        hour = context.get("hour")
        if hour is None:
            hour = time.localtime().tm_hour
        mood = context.get("mood")
        matched = []
        for mid, d in self._mods.items():
            if mid in self._handlers or not self.is_enabled(mid):
                continue
            for r in d["rules"]:
                if (r["event"] == event and ("hour" not in r or r["hour"] == hour)
                        and ("mood" not in r or r["mood"] == mood)
                        and ("contains" not in r or r["contains"].casefold() in text)):
                    matched.append(dict(id=mid, **{k:r[k] for k in _EFFECTS if k in r}))
                    break
        return matched
