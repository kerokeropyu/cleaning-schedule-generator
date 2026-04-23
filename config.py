# config.py
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import sys
from typing import List, Dict, Any
import yaml

DEFAULT_MALE_MEMBERS = [
    {"name": "Aさん", "active": True},
    {"name": "Bさん", "active": True},
    {"name": "Cさん", "active": True},
    {"name": "Dさん", "active": True},
]

DEFAULT_FEMALE_MEMBERS = [
    {"name": "Eさん", "active": True},
    {"name": "Fさん", "active": True},
    {"name": "Gさん", "active": True},
    {"name": "Hさん", "active": True},
    {"name": "Iさん", "active": True},
]

DEFAULT_MALE_PLACES = [
    {"name": "男子トイレ", "floor": "4F", "support": ""},
    {"name": "サポート",   "floor": "サポート", "support": ""},
    {"name": "階段室",     "floor": "1F-R", "support": ""},
    {"name": "駐車場",     "floor": "1F", "support": ""},
    {"name": "総務室",     "floor": "4F", "support": ""},
]
DEFAULT_FEMALE_PLACES = [
    {"name": "女性トイレ",       "floor": "4F", "support": ""},
    {"name": "女性お客様トイレ", "floor": "4F", "support": ""},
    {"name": "会議室",           "floor": "4F", "support": ""},
    {"name": "花の世話",         "floor": "4F", "support": ""},
    {"name": "ロビー",           "floor": "4F", "support": ""},
]

DEFAULT_SKIP_WEEKENDS_HOLIDAYS = True


def _app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent


def config_path() -> Path:
    return _app_dir() / "config.yaml"


@dataclass
class AppConfig:
    male_members: List[dict]
    female_members: List[dict]
    male_places: List[dict]
    female_places: List[dict]
    male_place_ng: Dict[str, List[str]]
    female_place_ng: Dict[str, List[str]]
    skip_weekends_holidays: bool = field(default=True)


_SAMPLE_YAML = """# 掃除当番表設定ファイル（サンプル）
# このファイルを編集してメンバーや掃除場所を変更してください。

male_members:
  - name: "Aさん"
    active: true
  - name: "Bさん"
    active: true
  - name: "Cさん"
    active: true
  - name: "Dさん"
    active: true

female_members:
  - name: "Eさん"
    active: true
  - name: "Fさん"
    active: true
  - name: "Gさん"
    active: true
  - name: "Hさん"
    active: true
  - name: "Iさん"
    active: true

male_places:
  - name: "男子トイレ"
    floor: "4F"
    support: ""
  - name: "サポート"
    floor: "サポート"
    support: ""
  - name: "階段室"
    floor: "1F-R"
    support: ""
  - name: "駐車場"
    floor: "1F"
    support: ""
  - name: "総務室"
    floor: "4F"
    support: ""

female_places:
  - name: "女性トイレ"
    floor: "4F"
    support: ""
  - name: "女性お客様トイレ"
    floor: "4F"
    support: ""
  - name: "会議室"
    floor: "4F"
    support: ""
  - name: "花の世話"
    floor: "4F"
    support: ""
  - name: "ロビー"
    floor: "4F"
    support: ""

male_place_ng: {}
female_place_ng: {}

# 土日・祝日を掃除スケジュールから除外するか（true=除外する）
skip_weekends_holidays: true
"""


def _normalize_place(p: Any) -> dict:
    """旧フォーマット（文字列）を新フォーマット（dict）に変換する。"""
    if isinstance(p, str):
        return {"name": p, "floor": "", "support": ""}
    return {
        "name": p.get("name", ""),
        "floor": p.get("floor", ""),
        "support": p.get("support", ""),
    }


def _ensure_config_file() -> Path:
    path = config_path()
    if not path.exists():
        path.write_text(_SAMPLE_YAML, encoding="utf-8")
    return path


def load_config() -> AppConfig:
    path = _ensure_config_file()
    data: Dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8")) or {}

    male_members = data.get("male_members", DEFAULT_MALE_MEMBERS)
    female_members = data.get("female_members", DEFAULT_FEMALE_MEMBERS)
    male_places = [_normalize_place(p) for p in data.get("male_places", DEFAULT_MALE_PLACES)]
    female_places = [_normalize_place(p) for p in data.get("female_places", DEFAULT_FEMALE_PLACES)]
    male_place_ng = data.get("male_place_ng", {}) or {}
    female_place_ng = data.get("female_place_ng", {}) or {}
    skip_weekends_holidays = data.get("skip_weekends_holidays", DEFAULT_SKIP_WEEKENDS_HOLIDAYS)

    return AppConfig(
        male_members=male_members,
        female_members=female_members,
        male_places=male_places,
        female_places=female_places,
        male_place_ng=male_place_ng,
        female_place_ng=female_place_ng,
        skip_weekends_holidays=skip_weekends_holidays,
    )


def save_members_and_ng(
    male_members: List[dict],
    female_members: List[dict],
    male_place_ng: Dict[str, List[str]],
    female_place_ng: Dict[str, List[str]],
) -> None:
    """メンバーとNG設定をconfig.yamlに書き戻す"""
    path = _ensure_config_file()
    data: Dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8")) or {}

    data["male_members"] = male_members
    data["female_members"] = female_members
    data["male_place_ng"] = male_place_ng
    data["female_place_ng"] = female_place_ng

    path.write_text(
        yaml.safe_dump(data, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )


def save_places(
    male_places: List[dict],
    female_places: List[dict],
) -> None:
    """掃除場所をconfig.yamlに書き戻す"""
    path = _ensure_config_file()
    data: Dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8")) or {}

    data["male_places"] = male_places
    data["female_places"] = female_places

    path.write_text(
        yaml.safe_dump(data, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
