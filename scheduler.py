# scheduler.py
from datetime import date, timedelta
from typing import List, Dict, Tuple

try:
    import jpholiday
    _JPHOLIDAY_AVAILABLE = True
except ImportError:
    _JPHOLIDAY_AVAILABLE = False


def week_label(week_start: date, skip_weekends_holidays: bool) -> str:
    """週の月〜金の範囲ラベルを生成。祝日除外モードでは祝日をラベルから省く。"""
    week_end = week_start + timedelta(days=4)
    if not skip_weekends_holidays:
        return f"{week_start.strftime('%Y/%m/%d')}-{week_end.strftime('%m/%d')}"

    working_days = []
    for i in range(5):
        d = week_start + timedelta(days=i)
        if _JPHOLIDAY_AVAILABLE and jpholiday.is_holiday(d):
            continue
        working_days.append(d)

    if not working_days:
        return f"{week_start.strftime('%Y/%m/%d')}-{week_end.strftime('%m/%d')}（休）"

    first = working_days[0]
    last = working_days[-1]
    return f"{first.strftime('%Y/%m/%d')}-{last.strftime('%m/%d')}"


def is_full_holiday_week(week_start: date) -> bool:
    """月〜金が全て祝日なら True"""
    if not _JPHOLIDAY_AVAILABLE:
        return False
    for i in range(5):
        d = week_start + timedelta(days=i)
        if not jpholiday.is_holiday(d):
            return False
    return True


class CleaningScheduler:
    """掃除当番スケジュール生成クラス"""

    def __init__(
        self,
        male_members: List[dict],
        female_members: List[dict],
        male_places: List[dict],
        female_places: List[dict],
        male_place_ng: Dict[str, List[str]],
        female_place_ng: Dict[str, List[str]],
        skip_weekends_holidays: bool = True,
    ):
        self.male_members = [m for m in male_members if m.get("active")]
        self.female_members = [m for m in female_members if m.get("active")]

        self.male_place_ng = male_place_ng or {}
        self.female_place_ng = female_place_ng or {}
        self.skip_weekends_holidays = skip_weekends_holidays

        # dict形式の場所リストから名前のみ抽出して使用
        self.male_places = [p["name"] for p in male_places]
        self.female_places = [p["name"] for p in female_places]

    @staticmethod
    def normalize_to_monday(d: date) -> date:
        return d - timedelta(days=d.weekday())

    def generate_schedule(self, start_date: date, weeks: int) -> Tuple[list, date, date]:
        base_monday = self.normalize_to_monday(start_date)

        schedule: list[dict] = []
        rotation_index = 0
        calendar_week = 0

        while rotation_index < weeks:
            week_start = base_monday + timedelta(weeks=calendar_week)
            calendar_week += 1

            if self.skip_weekends_holidays and is_full_holiday_week(week_start):
                continue

            date_range = week_label(week_start, self.skip_weekends_holidays)

            male_week = self._generate_rotation_for_week(
                members=[m["name"] for m in self.male_members],
                places=self.male_places,
                week_index=rotation_index,
                date_range=date_range,
                gender="男性",
                place_ng=self.male_place_ng,
            )
            female_week = self._generate_rotation_for_week(
                members=[m["name"] for m in self.female_members],
                places=self.female_places,
                week_index=rotation_index,
                date_range=date_range,
                gender="女性",
                place_ng=self.female_place_ng,
            )

            schedule.extend(male_week)
            schedule.extend(female_week)
            rotation_index += 1

        first_monday = base_monday
        last_friday = base_monday + timedelta(weeks=calendar_week - 1, days=4)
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
