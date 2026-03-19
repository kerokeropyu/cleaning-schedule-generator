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
        self.male_members = [m for m in male_members if m.get("active")]
        self.female_members = [m for m in female_members if m.get("active")]

        self.male_place_ng = male_place_ng or {}
        self.female_place_ng = female_place_ng or {}

        self.stairs_split_threshold = stairs_split_threshold
        self.male_places_extended = male_places_extended or DEFAULT_MALE_PLACES_EXTENDED

        if len(self.male_members) >= self.stairs_split_threshold:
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
        return d - timedelta(days=d.weekday())

    def generate_schedule(self, start_date: date, weeks: int) -> Tuple[list, date, date]:
        base_monday = self.normalize_to_monday(start_date)

        schedule: list[dict] = []
        for week in range(weeks):
            week_start = base_monday + timedelta(weeks=week)
            week_end = week_start + timedelta(days=4)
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
        result: List[dict] = []
        num_members = len(members)
        num_places = len(places)

        if num_members == 0 or num_places == 0:
            return result

        for i, place in enumerate(places):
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
