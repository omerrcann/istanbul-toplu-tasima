"""Special days in March-June 2023 that matter for public transport."""

from __future__ import annotations

import pandas as pd

# Public holidays and other notable days (2023).
SPECIAL_DAYS = {
    "2023-04-20": "Ramazan Bayramı arifesi (yarım gün)",
    "2023-04-21": "Ramazan Bayramı 1. gün",
    "2023-04-22": "Ramazan Bayramı 2. gün",
    "2023-04-23": "Ramazan Bayramı 3. gün / 23 Nisan",
    "2023-05-01": "1 Mayıs",
    "2023-05-14": "Genel seçim (1. tur)",
    "2023-05-19": "19 Mayıs",
    "2023-05-28": "Cumhurbaşkanlığı seçimi (2. tur)",
    "2023-06-27": "Kurban Bayramı arifesi (yarım gün)",
    "2023-06-28": "Kurban Bayramı 1. gün",
    "2023-06-29": "Kurban Bayramı 2. gün",
    "2023-06-30": "Kurban Bayramı 3. gün",
}
# Official public holidays (full days off). Election days are Sundays and are not holidays.
HOLIDAYS = {"2023-04-21", "2023-04-22", "2023-04-23", "2023-05-01", "2023-05-19", "2023-06-28", "2023-06-29", "2023-06-30"}
HALF_DAYS = {"2023-04-20", "2023-06-27"}

RAMADAN = ("2023-03-23", "2023-04-20")       # fasting month
SCHOOL_BREAK = ("2023-04-17", "2023-04-21")  # MEB 2nd mid-term break, merged with the holiday
SCHOOL_END = "2023-06-16"                     # last day of the 2022-23 school year (karne günü)


def day_table(start: str = "2023-03-01", end: str = "2023-06-30") -> pd.DataFrame:
    d = pd.DataFrame({"date": pd.date_range(start, end, freq="D")})
    iso = d["date"].dt.strftime("%Y-%m-%d")
    d["weekday"] = d["date"].dt.day_of_week  # 0 = Monday
    d["is_weekend"] = d["weekday"] >= 5
    d["holiday"] = iso.isin(HOLIDAYS)
    d["half_day"] = iso.isin(HALF_DAYS)
    d["special"] = iso.map(SPECIAL_DAYS)
    d["ramadan"] = d["date"].between(*RAMADAN)
    d["school_open"] = (d["date"] <= SCHOOL_END) & ~d["date"].between(*SCHOOL_BREAK)
    # "Normal" days: no holiday, half day or election; used as the baseline everywhere.
    d["normal"] = ~(d["holiday"] | d["half_day"] | d["special"].notna())
    return d
