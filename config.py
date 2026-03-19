# config.py
from datetime import date

# 初期デフォルト設定（起動時の初期状態）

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

# 掃除場所（起動時デフォルト）
DEFAULT_MALE_PLACES = ["男子トイレ", "サポート", "階段室", "駐車場", "総務室"]
DEFAULT_FEMALE_PLACES = ["女性トイレ", "女性お客様トイレ", "会議室", "花の世話", "ロビー"]

# 男性メンバーが増えたときの階段室分割設定
STAIRS_SPLIT_THRESHOLD = 6  # 6人以上になったら階段室を2つに分割
DEFAULT_MALE_PLACES_EXTENDED = ["男子トイレ", "階段室(1-2F)", "階段室(3-5F)", "駐車場", "総務室"]
