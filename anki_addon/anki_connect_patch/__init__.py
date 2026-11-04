# Anki add-on: anki_connect_patch
#
# 用途：
#   AnkiConnect 的写操作（addNote/updateNoteFields/updateNote/addTags 等）
#   都会先调用 startEditing() -> mw.requireReset()。后者会触发 Anki 的全局
#   reset（所有 OpChanges 置 True，含 study_queues），导致复习界面刷新，
#   例如从卡片背面跳回正面、出现一下模糊/淡入淡出。
#
#   本插件在 AnkiConnect 加载后，仅在复习界面下把 startEditing() 变成 no-op。
#   因为 addTags 内部也只是先调 startEditing() 再写 tags，所以这一处补丁
#   即可覆盖创建/更新卡片、增删标签、暂停/搁置等所有写操作，无需再单独
#   替换 addTags。
#
#   非复习状态下保持 AnkiConnect 原行为，让浏览器/侧边栏等 UI 正常同步。
#
# 安装：
#   1. 将整个 anki_connect_patch 文件夹复制到
#      %APPDATA%\Anki2\addons21\anki_connect_patch
#   2. 重启 Anki（工具 -> 插件 中应能看到本插件）
#
# 依赖：
#   AnkiConnect（插件 ID 2055492159），且需处于启用状态。
#
# 卸载：
#   删除 addons21 下的 anki_connect_patch 文件夹，或在
#   工具 -> 插件 中禁用/删除，然后重启 Anki。
#
# 说明：
#   - 该补丁对所有调用 AnkiConnect 的程序生效。
#   - 复习界面下创建/更新的卡片、标签变更不会即时刷新 UI；
#     退出复习或重新打开浏览器后会读到最新数据。
#   - 若在复习时删除/暂停当前卡片，复习页不会自动切走，需手动翻页。

import importlib
import sys

from aqt import gui_hooks

ANKI_CONNECT_ADDON_ID = "2055492159"

_original_start_editing = None


def _in_review(mw):
    reviewer = getattr(mw, "reviewer", None)
    return mw.state == "review" or (reviewer is not None and reviewer.card is not None)


def _quiet_start_editing(self):
    """复习时把 startEditing() 变成 no-op，避免 mw.requireReset() 刷新复习页。"""
    if _in_review(self.window()):
        return None
    return _original_start_editing(self)


def _patch_anki_connect():
    global _original_start_editing

    mod = sys.modules.get(ANKI_CONNECT_ADDON_ID)
    if mod is None:
        try:
            mod = importlib.import_module(ANKI_CONNECT_ADDON_ID)
        except Exception:
            return

    cls = mod.AnkiConnect
    if getattr(cls, "startEditing", None) is not _quiet_start_editing:
        if _original_start_editing is None:
            _original_start_editing = cls.startEditing
        cls.startEditing = _quiet_start_editing


# 立即尝试一次（AnkiConnect 的文件夹名排序在前，通常已导入）。
# 同时注册 profile_did_open 兜底，避免依赖加载顺序。
try:
    _patch_anki_connect()
except Exception:
    pass

gui_hooks.profile_did_open.append(_patch_anki_connect)
