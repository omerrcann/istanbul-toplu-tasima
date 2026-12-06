"""SQL checks on a tiny synthetic dataset whose answers are known in advance."""

import numpy as np
import pandas as pd
import pytest

from tasima import db, ingest
from tasima.days import day_table


@pytest.fixture
def con(tmp_path):
    """Two lines, two modes, two card types; every normal day has the same profile,
    special days are scaled down by a known factor."""
    days = day_table()
    rows, line_rows = [], []
    factor = {"2023-04-21": 0.5, "2023-05-14": 0.8}
    for d in days.itertuples():
        f = factor.get(d.date.strftime("%Y-%m-%d"), 1.0) * (0.6 if d.is_weekend else 1.0)
        for hour in range(24):
            base = 1000 if hour in (8, 18) else 100
            for mode, line, share in (("Raylı sistem", "M2", 0.7), ("Karayolu", "34", 0.3)):
                for card, cshare in (("TAM", 0.6), ("INDIRIMLI1", 0.4 if d.school_open else 0.1)):
                    p = round(base * share * cshare * f)
                    rows.append((d.date, hour, mode, card, False, p, p))
                    line_rows.append((d.date, mode, line, line, hour, p))
    hourly = pd.DataFrame(rows, columns=["date", "hour", "mode", "card", "is_transfer", "passages", "passengers"])
    hourly.to_parquet(tmp_path / "hourly.parquet")
    lr = pd.DataFrame(line_rows, columns=["date", "mode", "line", "line_name", "hour", "passages"])
    lr.groupby(["date", "mode", "line", "line_name"], as_index=False)["passages"].sum().to_parquet(tmp_path / "line_daily.parquet")
    lh = lr.assign(month=lr["date"].dt.to_period("M").dt.to_timestamp(), is_weekend=lr["date"].dt.day_of_week >= 5)
    lh = lh.groupby(["month", "mode", "line", "line_name", "hour", "is_weekend"], as_index=False).agg(passages=("passages", "sum"), days=("date", "nunique"))
    lh.to_parquet(tmp_path / "line_hourly.parquet")
    return db.connect(tmp_path)


def test_day_table():
    d = day_table().set_index("date")
    assert len(d) == 122
    assert d.loc["2023-04-21", "holiday"] and not d.loc["2023-04-21", "normal"]
    assert d.loc["2023-05-14", "special"].startswith("Genel seçim") and not d.loc["2023-05-14", "holiday"]
    assert d.loc["2023-04-10", "ramadan"] and not d.loc["2023-04-24", "ramadan"]
    assert d.loc["2023-06-16", "school_open"] and not d.loc["2023-06-19", "school_open"]
    assert not d.loc["2023-04-18", "school_open"]  # mid-term break


def test_special_days_against_same_weekday_baseline(con):
    s = db.query(con, "special_days").set_index(pd.to_datetime(db.query(con, "special_days")["date"]))
    # Apr 21 is also in the school break: 0.5 x (0.6 + 0.1) = 0.35 of a normal Friday
    assert s.loc["2023-04-21", "change"] == pytest.approx(-0.65, abs=0.02)
    assert s.loc["2023-05-14", "change"] == pytest.approx(-0.2, abs=0.02)
    assert (s["baseline_days"] >= 3).all()


def test_top_lines_and_shares(con):
    t = db.query(con, "top_lines", n=10)
    assert list(t["line"]) == ["M2", "34"]
    assert t["share_of_all"].sum() == pytest.approx(1.0)
    assert t["cumulative_share"].iloc[-1] == pytest.approx(1.0)
    assert t.loc[0, "share_of_all"] == pytest.approx(0.7, abs=0.01)


def test_line_peaks(con):
    p = db.query(con, "line_peaks", n=2).set_index("line")
    assert p.loc["M2", "peak_hour"] in (8, 18)
    assert p.loc["M2", "morning_evening_ratio"] == pytest.approx(1.0, abs=0.01)
    assert p.loc["M2", "peak_ratio"] > 3


def test_school_effect_on_discounted_cards(con):
    s = db.query(con, "school_effect").set_index("card")
    assert s.loc["INDIRIMLI1", "change"] == pytest.approx(-0.75, abs=0.03)  # 0.4 -> 0.1
    assert s.loc["TAM", "change"] == pytest.approx(0.0, abs=0.02)


def test_hourly_profile_is_an_average_not_a_sum(con):
    p = db.query(con, "hourly_profile")
    wk = p[(p["day_type"] == "Hafta içi") & (p["mode"] == "Raylı sistem")].set_index("hour")["avg_passages"]
    assert wk.loc[8] == pytest.approx(1000 * 0.7 * (0.6 + 0.4), rel=0.15)


def test_raw_view_normalisation(tmp_path):
    csv = tmp_path / "m.csv"
    csv.write_text(
        "transition_date,transition_hour,transport_type_id,road_type,line,transfer_type,number_of_passage,number_of_passenger,product_kind,transaction_type_desc,town,line_name,station_poi_desc_cd\n"
        "2023-04-01,08,2,RAYLI,YENIKAPI - HACIOSMAN,Normal,10,9,TAM,Tam Kontur,,M2,\n"
        "2023-04-01,08,1,OTOYOL,AVCILAR-ZINCIRLIKUYU,Aktarma,5,5,DENETIM,x,BAKIRKOY,34,\n"
        "2023-04-01,09,3,DENİZ,BESIKTAS-USKUDAR,Normal,3,3,UCRETSIZ,Ucretsiz,BESIKTAS,BESIKTAS-USK,\n",
        encoding="utf-8",
    )
    counts = ingest.aggregate_month(csv, tmp_path, "202304")
    assert counts["raw_rows"] == 3
    h = pd.read_parquet(tmp_path / "parts" / "hourly_202304.parquet").sort_values("passages")
    assert list(h["mode"]) == ["Deniz", "Karayolu", "Raylı sistem"]
    assert list(h["card"]) == ["UCRETSIZ", "DIGER", "TAM"]
    assert list(h["is_transfer"]) == [False, True, False]
    assert h["passengers"].sum() == 17
