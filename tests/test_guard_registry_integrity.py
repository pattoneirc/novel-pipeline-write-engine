"""
test_guard_registry_integrity.py — v0.4.5 最终稳定版

验证 Guard Registry 作为唯一真相来源的完整性：
- 所有 MODE_GUARDS 中的 guard 名称都存在于 GUARD_RUNNERS
- 所有 GUARD_RUNNERS 注册的 module 可 import、function 可调用
- 所有 GUARD_RUNNERS 都有 GUARD_LEVELS 定义
- MODE_GUARDS 和 GUARD_RUNNERS 之间没有脱节
"""
import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import guard_registry


def test_all_mode_guards_exist_in_runners():
    """MODE_GUARDS 里所有 guard 名称必须在 GUARD_RUNNERS 中存在"""
    all_mode_guards = set()
    for guards in guard_registry.MODE_GUARDS.values():
        all_mode_guards.update(guards)

    missing = all_mode_guards - set(guard_registry.GUARD_RUNNERS.keys())
    assert not missing, (
        f"MODE_GUARDS contains {len(missing)} guard(s) missing from "
        f"GUARD_RUNNERS: {sorted(missing)}"
    )


def test_all_guard_runners_importable():
    """所有 GUARD_RUNNERS 指向的 module 可 import、function 可调用"""
    errors = []

    for guard_name, (module_name, function_name) in guard_registry.GUARD_RUNNERS.items():
        # 1. Import module
        try:
            module = importlib.import_module(module_name)
        except Exception as e:
            errors.append(
                f"[{guard_name}] cannot import module '{module_name}': {e}"
            )
            continue

        # 2. Check function exists
        if not hasattr(module, function_name):
            errors.append(
                f"[{guard_name}] module '{module_name}' has no function "
                f"'{function_name}'"
            )
            continue

        # 3. Check function is callable
        fn = getattr(module, function_name)
        if not callable(fn):
            errors.append(
                f"[{guard_name}] '{module_name}.{function_name}' "
                f"is not callable (type={type(fn).__name__})"
            )

    assert not errors, (
        f"{len(errors)} guard runner(s) have import/function issues:\n"
        + "\n".join(errors)
    )


def test_guard_levels_cover_registered_guards():
    """所有 GUARD_RUNNERS 中的 guard 都必须在 GUARD_LEVELS 中有定义"""
    missing_levels = (
        set(guard_registry.GUARD_RUNNERS.keys())
        - set(guard_registry.GUARD_LEVELS.keys())
    )
    assert not missing_levels, (
        f"GUARD_RUNNERS has {len(missing_levels)} guard(s) missing "
        f"from GUARD_LEVELS: {sorted(missing_levels)}"
    )


def test_no_orphan_levels():
    """GUARD_LEVELS 中不存在多余的 guard（不在 GUARD_RUNNERS 中）"""
    orphan_levels = (
        set(guard_registry.GUARD_LEVELS.keys())
        - set(guard_registry.GUARD_RUNNERS.keys())
    )
    assert not orphan_levels, (
        f"GUARD_LEVELS has {len(orphan_levels)} guard(s) not in "
        f"GUARD_RUNNERS: {sorted(orphan_levels)}"
    )


def test_mode_guards_no_stale_entries():
    """MODE_GUARDS 中的所有 guard 在 GUARD_RUNNERS 中也存在（双重保险）"""
    all_mode = set()
    for guards in guard_registry.MODE_GUARDS.values():
        all_mode.update(guards)
    stale = all_mode - set(guard_registry.GUARD_RUNNERS.keys())
    assert not stale, (
        f"MODE_GUARDS references {len(stale)} undefined guard(s): "
        f"{sorted(stale)}"
    )


def test_anti_ai_points_to_patterns():
    """anti_ai_guard must point to anti_ai_patterns module, not anti_ai_guard"""
    module_name, func_name = guard_registry.GUARD_RUNNERS.get(
        "anti_ai_guard", ("", "")
    )
    assert module_name == "anti_ai_patterns", (
        f"anti_ai_guard should map to 'anti_ai_patterns', "
        f"got '{module_name}'"
    )
    assert func_name == "run_anti_ai_check", (
        f"anti_ai_guard function should be 'run_anti_ai_check', "
        f"got '{func_name}'"
    )
