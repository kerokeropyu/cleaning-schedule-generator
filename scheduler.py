# scheduler.py
from datetime import date, timedelta
from typing import List, Dict, Tuple

from config import STAIRS_SPLIT_THRESHOLD, DEFAULT_MALE_PLACES_EXTENDED


class CleaningScheduler:
    """掃除当番スケジュール生成クラス"""

    def __init__(
        self,
        male_members: List[dict],
        female_members: List[dict],
        male_places: List[str],
        female_places: List[str],
        male_place_ng: Dict[str, List[str]],
        female_place_ng: Dict[str, List[str]],
        stairs_split_threshold: int = STAIRS_SPLIT_THRESHOLD,
        male_places_extended: List[str] | None = None,
    ):
        """
        Args:
            male_members: [{"name": str, "active": bool}, ...]
            female_members: [{"name": str, "active": bool}, ...]
            male_places: [str, ...]  # GUIで管理した男性用掃除場所
            female_places: [str, ...]
            male_place_ng: {member_name: [place1, place2, ...], ...}
            female_place_ng: 同上
        """
        self.male_members = [m for m in male_members if m.get("active")]
        self.female_members = [m for m in female_members if m.get("active")]

        self.male_place_ng = male_place_ng or {}
        self.female_place_ng = female_place_ng or {}

        self.stairs_split_threshold = stairs_split_threshold
        self.male_places_extended = male_places_extended or DEFAULT_MALE_PLACES_EXTENDED

        # 男性側の掃除場所を人数によって調整（階段室分割ロジック）
        if len(self.male_members) >= self.stairs_split_threshold:
            # extended を優先しつつ、GUI側で追加された場所も残したいのでマージする
            merged = list(self.male_places_extended)
            for p in male_places:
                if p not in merged:
                    merged.append(p)
            self.male_places = merged
        else:
            self.male_places = list(male_places)

        self.female_places = list(female_places)

    @staticmethod
    def normalize_to_monday(d: date) -> date:
        """任意の日付 d を、その週の月曜日に正規化する"""
        return d - timedelta(days=d.weekday())

    def generate_schedule(self, start_date: date, weeks: int) -> Tuple[list, date, date]:
        """
        当番表を生成する（週はすべて「月〜金」の5日扱い）

        Returns:
            schedule: list[dict]
            first_monday: date
            last_friday: date
        """
        base_monday = self.normalize_to_monday(start_date)

        schedule: list[dict] = []
        for week in range(weeks):
            week_start = base_monday + timedelta(weeks=week)
            week_end = week_start + timedelta(days=4)  # 金曜
            date_range = f"{week_start.strftime('%Y/%m/%d')}-{week_end.strftime('%m/%d')}"

            male_week = self._generate_rotation_for_week(
                members=[m["name"] for m in self.male_members],
                places=self.male_places,
                week_index=week,
                date_range=date_range,
                gender="男性",
                place_ng=self.male_place_ng,
            )
            female_week = self._generate_rotation_for_week(
                members=[m["name"] for m in self.female_members],
                places=self.female_places,
                week_index=week,
                date_range=date_range,
                gender="女性",
                place_ng=self.female_place_ng,
            )

            schedule.extend(male_week)
            schedule.extend(female_week)

        first_monday = base_monday
        last_friday = base_monday + timedelta(weeks=weeks - 1, days=4)
        return schedule, first_monday, last_friday

    def _generate_rotation_for_week(
        self,
        members: List[str],
        places: List[str],
        week_index: int,
        date_range: str,
        gender: str,
        place_ng: Dict[str, List[str]],
    ) -> List[dict]:
        """
        1週間分のローテーションを生成（NG場所を考慮）

        NGで全員がその場所を担当できない場合、その場所は空欄（割り当てなし）。
        """
        result: List[dict] = []
        num_members = len(members)
        num_places = len(places)

        if num_members == 0 or num_places == 0:
            return result

        for i, place in enumerate(places):
            # ベースインデックス
            base_index = (week_index + i) % num_members

            assigned_member: str | None = None

            for offset in range(num_members):
                idx = (base_index + offset) % num_members
                candidate = members[idx]
                ng_list = place_ng.get(candidate, [])
                if place in ng_list:
                    continue
                assigned_member = candidate
                break

            if assigned_member is None:
                # 全員NGの場合は空欄扱いにする
                continue

            result.append(
                {
                    "week": week_index + 1,
                    "date": date_range,
                    "gender": gender,
                    "member": assigned_member,
                    "place": place,
                }
            )

        return result
