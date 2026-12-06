"""İstanbul toplu taşıma dashboard. Run with `streamlit run streamlit_app.py`."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from tasima import analysis, db

PINK, GREY, PURPLE, BLUE, GREEN = "#d9558b", "#7d8597", "#9b5de5", "#3a86c8", "#2e9e6b"
MODE_COLORS = {"Raylı sistem": PINK, "Karayolu": BLUE, "Deniz": GREEN}
CARD_LABELS = {
    "TAM": "Tam",
    "INDIRIMLI1": "İndirimli 1 (öğrenci ağırlıklı)",
    "INDIRIMLI2": "İndirimli 2",
    "UCRETSIZ": "Ücretsiz",
    "PERSONEL": "Personel",
    "DIGER": "Diğer",
}
DAYS_TR = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]
SQL_FILES = {
    "daily_totals": "Günlük toplamlar",
    "hourly_profile": "Saatlik profil",
    "top_lines": "En yoğun hatlar (pencere fonksiyonları)",
    "line_concentration": "Yolculukların hatlara dağılımı",
    "line_peaks": "Hatların zirve saatleri",
    "card_mix": "Saate göre kart tipi payları",
    "school_effect": "Okul ara tatilinin etkisi",
    "transfers": "Aktarma oranları",
    "special_days": "Özel günler ve beklenen değer",
    "ramadan_evening": "Ramazan'da akşam saatleri",
}

st.set_page_config(page_title="İstanbul Toplu Taşıma", page_icon="🚇", layout="wide")


@st.cache_resource
def con():
    return db.connect()


@st.cache_data
def q(name: str, **params) -> pd.DataFrame:
    return db.query(con(), name, **params)


@st.cache_data
def weather(mode: str | None):
    _, table, frame = analysis.weather_effect(con(), mode)
    return table, frame


def fmt_m(x: float) -> str:
    return f"{x / 1e6:.1f} milyon".replace(".", ",")


def thousands(x: float) -> str:
    return f"{x:,.0f}".replace(",", ".")


daily = q("daily_totals")
day_tot = daily.groupby(["date", "weekday", "normal", "special"], dropna=False, as_index=False)["passages"].sum()
first, last = day_tot["date"].min(), day_tot["date"].max()

st.title("İstanbul Toplu Taşıma")
st.write(
    f"İBB'nin saatlik İstanbulkart verisiyle {first:%d.%m.%Y} – {last:%d.%m.%Y} arasındaki toplu taşıma kullanımını inceledim. "
    "Ham veri ayda 15 milyonu aşkın satır; DuckDB ile özetleyip analizleri SQL ile yaptım."
)

tabs = st.tabs(["Genel bakış", "Saatler", "Hatlar", "Yolcular", "Özel günler", "Hava durumu", "Veri ve SQL"])

# --- Genel bakış -------------------------------------------------------------------------
with tabs[0]:
    normal_wd = day_tot[day_tot["normal"] & (day_tot["weekday"] < 5)]["passages"]
    top = q("top_lines", n=10)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Toplam geçiş (milyon)", f"{day_tot['passages'].sum() / 1e6:.1f}".replace(".", ","), border=True)
    c2.metric("Hafta içi günlük (milyon)", f"{normal_wd.mean() / 1e6:.1f}".replace(".", ","), border=True, help="Tatil ve seçim günleri hariç hafta içi günlerin ortalaması")
    c3.metric("En yoğun 10 hattın payı", f"%{top['share_of_all'].sum() * 100:.0f}", border=True, help="Normal hafta içi günlerde")
    rail_share = daily[daily["mode"] == "Raylı sistem"]["passages"].sum() / daily["passages"].sum()
    c4.metric("Raylı sistemin payı", f"%{rail_share * 100:.0f}", border=True)

    st.subheader("Günlük geçiş sayısı")
    pivot = daily.pivot_table(index="date", columns="mode", values="passages", aggfunc="sum")
    fig = go.Figure()
    for mode in ["Deniz", "Karayolu", "Raylı sistem"]:
        if mode in pivot:
            fig.add_bar(x=pivot.index, y=pivot[mode], name=mode, marker_color=MODE_COLORS[mode])
    for r in day_tot.dropna(subset=["special"]).itertuples():
        fig.add_annotation(x=r.date, y=r.passages, text="●", showarrow=False, yshift=8, font=dict(color=PURPLE, size=10), hovertext=r.special)
    fig.update_layout(barmode="stack", height=380, margin=dict(l=0, r=0, t=10, b=0), yaxis_title="Geçiş", legend=dict(orientation="h", y=1.1), bargap=0.1, xaxis=dict(tickformat="%d.%m"))
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Mor noktalar bayram, resmi tatil ve seçim günlerini gösteriyor (üzerine gelince adı görünür). Pazar günleri düzenli olarak en düşük günler.")

# --- Saatler -----------------------------------------------------------------------------
with tabs[1]:
    hp = q("hourly_profile")
    mode = st.radio("Ulaşım türü", ["Tümü", "Raylı sistem", "Karayolu", "Deniz"], horizontal=True)
    sub = hp if mode == "Tümü" else hp[hp["mode"] == mode]
    prof = sub.groupby(["day_type", "hour"], as_index=False)["avg_passages"].sum()
    fig = px.line(prof, x="hour", y="avg_passages", color="day_type", markers=True,
                  color_discrete_map={"Hafta içi": PINK, "Cumartesi": PURPLE, "Pazar": GREY},
                  labels={"hour": "Saat", "avg_passages": "Ortalama geçiş", "day_type": ""})
    fig.update_layout(height=360, margin=dict(l=0, r=0, t=10, b=0), xaxis=dict(dtick=2), legend=dict(orientation="h", y=1.1))
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Sadece normal günler (tatil ve seçim günleri hariç), her saat için günlerin ortalaması.")

    st.subheader("Ramazan'da akşam saatleri")
    r = q("ramadan_evening")
    fig = px.line(r, x="hour", y="avg_share", color="period", markers=True, color_discrete_map={"Ramazan": PURPLE, "Ramazan sonrası": GREY},
                  labels={"hour": "Saat", "avg_share": "Günün geçişlerindeki payı", "period": ""})
    fig.update_layout(height=320, margin=dict(l=0, r=0, t=10, b=0), yaxis_tickformat=".0%", xaxis=dict(dtick=2), legend=dict(orientation="h", y=1.1))
    st.plotly_chart(fig, use_container_width=True)
    rr = r.pivot(index="hour", columns="period", values="avg_share")
    st.caption(
        f"Ramazan'da (23 Mart – 19 Nisan) akşam zirvesi daha erken ve daha keskin, iftar saatinde ise yolculuk belirgin şekilde azalıyor: saat 19:00'un günlük paydaki yeri "
        f"%{rr.loc[19, 'Ramazan sonrası'] * 100:.1f}'den %{rr.loc[19, 'Ramazan'] * 100:.1f}'e iniyor. Hafta içi normal günler, günlük toplamın yüzdesi olarak."
    )

# --- Hatlar -------------------------------------------------------------------------------
with tabs[2]:
    top15 = q("top_lines", n=15)
    top15["label"] = top15["line_name"] + " · " + top15["line"].str.title()
    fig = px.bar(top15.iloc[::-1], x="avg_weekday", y="label", orientation="h", color="mode", color_discrete_map=MODE_COLORS,
                 labels={"avg_weekday": "Hafta içi günlük ortalama geçiş", "label": "", "mode": ""})
    fig.update_layout(height=480, margin=dict(l=0, r=0, t=10, b=0), legend=dict(orientation="h", y=1.05))
    fig.update_yaxes(categoryorder="total ascending")
    st.plotly_chart(fig, use_container_width=True)
    conc = q("line_concentration")
    n_lines = int(conc["n_lines"].iloc[0])
    cs = conc.set_index("k")["cumulative_share"]
    st.write(
        f"Veride {n_lines} hat var. En yoğun **10 hat** hafta içi yolculukların **%{cs[10] * 100:.0f}**'ini, en yoğun **100 hat** ise "
        f"**%{cs[100] * 100:.0f}**'ini taşıyor. Tek başına metrobüs (34) yolculukların %{cs[1] * 100:.0f}'unu karşılıyor."
    )

    st.subheader("Zirve saatleri")
    peaks = q("line_peaks", n=12)
    st.dataframe(
        peaks.assign(line=peaks["line"].str.title()),
        hide_index=True, use_container_width=True,
        column_config={
            "mode": "Tür", "line": "Güzergâh", "line_name": "Hat",
            "peak_hour": st.column_config.NumberColumn("Zirve saati", format="%d:00"),
            "peak_passages": st.column_config.NumberColumn("Zirve saatte geçiş", format="%.0f"),
            "daily_total": st.column_config.NumberColumn("Günlük geçiş", format="%.0f"),
            "peak_ratio": st.column_config.NumberColumn("Zirve / gün ortalaması", format="%.2f"),
            "morning_evening_ratio": st.column_config.NumberColumn("Sabah / akşam", format="%.2f"),
        },
    )
    st.caption("Sabah / akşam: 07–10 arası geçişlerin 17–20 arasına oranı. 1'den küçükse akşam daha yoğun. Hatlar iki yönü birlikte içeriyor.")

    lines = top15.sort_values("overall_rank")
    choice = st.selectbox("Bir hattın saatlik profili", lines["label"])
    line = lines.set_index("label").loc[choice, "line"]
    lh = con().execute(
        "SELECT hour, is_weekend, sum(passages) / sum(days) AS per_day FROM line_hourly WHERE line = ? GROUP BY ALL ORDER BY hour", [line]
    ).fetchdf()
    lh["Gün"] = lh["is_weekend"].map({False: "Hafta içi", True: "Hafta sonu"})
    fig = px.bar(lh, x="hour", y="per_day", color="Gün", barmode="group", color_discrete_map={"Hafta içi": PINK, "Hafta sonu": GREY},
                 labels={"hour": "Saat", "per_day": "Günlük ortalama geçiş", "Gün": ""})
    fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0), xaxis=dict(dtick=2), legend=dict(orientation="h", y=1.1))
    st.plotly_chart(fig, use_container_width=True)

# --- Yolcular -----------------------------------------------------------------------------
with tabs[3]:
    cm = q("card_mix")
    cm["Kart"] = cm["card"].map(CARD_LABELS)
    cm = cm[cm["card"] != "DIGER"]
    fig = px.area(cm, x="hour", y="share", color="Kart", labels={"hour": "Saat", "share": "Pay", "Kart": ""},
                  color_discrete_sequence=[PINK, BLUE, GREEN, PURPLE, GREY], category_orders={"Kart": [CARD_LABELS[k] for k in ["INDIRIMLI1", "TAM", "UCRETSIZ", "INDIRIMLI2", "PERSONEL"]]})
    fig.update_layout(height=360, margin=dict(l=0, r=0, t=10, b=0), yaxis_tickformat=".0%", xaxis=dict(dtick=2, range=[5, 23]), legend=dict(orientation="h", y=1.12))
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Okulların açık olduğu normal hafta içi günler. İndirimli 1 kartların payı okul giriş (07–08) ve çıkış (15–16) saatlerinde zirve yapıyor; ücretsiz kartlar (65 yaş üstü vb.) en çok gün ortasında.")

    st.subheader("Okul ara tatili doğal bir deney gibi")
    se = q("school_effect")
    se = se[se["card"] != "DIGER"].assign(Kart=lambda d: d["card"].map(CARD_LABELS))
    fig = px.bar(se, x="Kart", y="change", color=se["change"] < -0.05, color_discrete_map={True: PINK, False: GREY}, labels={"change": "Değişim", "Kart": ""})
    fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0), yaxis_tickformat=".0%", showlegend=False)
    st.plotly_chart(fig, use_container_width=True)
    st.write(
        "Okulların 17–19 Nisan'daki ara tatilini, çevresindeki haftaların aynı günleriyle (Pazartesi–Çarşamba) kıyasladım. "
        f"Tatilde sadece okullar kapalı olduğu için değişim doğrudan öğrencilerden geliyor: İndirimli 1 kartlarda "
        f"**%{abs(se.set_index('card').loc['INDIRIMLI1', 'change']) * 100:.0f}** düşüş var, tam bilette ise neredeyse hiç değişim yok. "
        "Veri setinde kart tiplerinin açıklaması bulunmadığından \"öğrenci ağırlıklı\" etiketini bu sonuca dayanarak verdim."
    )

    st.subheader("Aktarma oranı")
    tr = q("transfers")
    fig = px.line(tr[tr["hour"].between(5, 23)], x="hour", y="transfer_share", color="mode", markers=True, color_discrete_map=MODE_COLORS,
                  labels={"hour": "Saat", "transfer_share": "Aktarmalı geçişlerin payı", "mode": ""})
    fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0), yaxis_tickformat=".0%", xaxis=dict(dtick=2), legend=dict(orientation="h", y=1.1))
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Aktarma: bir önceki biniş üzerinden belirli süre içinde yapılan, indirimli ücretlendirilen geçiş. Vapur ve raylı sistemde aktarma payı karayolunun iki katından fazla.")

# --- Özel günler ----------------------------------------------------------------------------
with tabs[4]:
    sd = q("special_days")
    sd["Gün"] = pd.to_datetime(sd["date"]).dt.strftime("%d.%m") + " " + sd["weekday"].map(dict(enumerate(DAYS_TR))) + " · " + sd["special"]
    fig = px.bar(sd.iloc[::-1], x="change", y="Gün", orientation="h", color=sd.iloc[::-1]["change"] < 0,
                 color_discrete_map={True: PINK, False: GREEN}, labels={"change": "Beklenen değere göre değişim", "Gün": ""})
    fig.update_layout(height=380, margin=dict(l=0, r=0, t=10, b=0), xaxis_tickformat=".0%", showlegend=False)
    fig.update_yaxes(categoryorder="array", categoryarray=list(sd["Gün"].iloc[::-1]))  # keep date order
    st.plotly_chart(fig, use_container_width=True)
    st.write(
        "Her özel günü, ±3 hafta içindeki aynı haftanın günlerinin (tatil olmayan) ortalamasıyla kıyasladım. "
        "Seçim pazarlarında yolculuk sert düşüyor: insanlar kayıtlı oldukları yerde oy kullanıyor ve şehir içinde daha az hareket ediyor. "
        "Ramazan Bayramı'nın 2. ve 3. günleri ise normal bir hafta sonundan **daha yoğun**: bayram ziyaretleri toplu taşımayı artırıyor."
    )
    st.dataframe(sd[["date", "special", "passages", "expected", "change"]], hide_index=True, use_container_width=True,
                 column_config={"date": st.column_config.DateColumn("Tarih", format="DD.MM.YYYY"), "special": "Gün",
                                "passages": st.column_config.NumberColumn("Gerçekleşen", format="%.0f"),
                                "expected": st.column_config.NumberColumn("Beklenen", format="%.0f"),
                                "change": st.column_config.NumberColumn("Değişim", format="percent")})

# --- Hava durumu -------------------------------------------------------------------------
with tabs[5]:
    wm = st.radio("Ulaşım türü ", ["Tümü", "Deniz", "Karayolu", "Raylı sistem"], horizontal=True)
    table, frame = weather(None if wm == "Tümü" else wm)
    st.write(
        "Günlük geçiş sayısını (log) yağış, rüzgâr, sıcaklık, haftanın günü, Ramazan ve zaman eğilimiyle birlikte modelledim. "
        "Böylece hava durumunun etkisi takvimden ayrılmış oluyor. Sadece normal günler kullanıldı; günler birbirine bağımlı olduğu için standart hatalar Newey–West ile düzeltildi."
    )
    st.dataframe(table, hide_index=True, use_container_width=True,
                 column_config={"term": "Değişken", "change": "Karşılaştırma",
                                "effect_pct": st.column_config.NumberColumn("Etki (%)", format="%.1f"),
                                "lower_pct": st.column_config.NumberColumn("Alt sınır", format="%.1f"),
                                "upper_pct": st.column_config.NumberColumn("Üst sınır", format="%.1f"),
                                "p_value": st.column_config.NumberColumn("p", format="%.3f")})
    st.caption("Alt ve üst sınır %95 güven aralığı. Vapurlar havaya en duyarlı tür: rüzgâr ve yağmur vapur yolculuğunu belirgin şekilde azaltıyor, sıcak günler artırıyor.")
    fig = px.scatter(frame, x="wind", y="passages", color=frame["date"].dt.day_of_week >= 5, trendline=None,
                     color_discrete_map={False: PINK, True: GREY}, labels={"wind": "Gündüz ortalama rüzgâr (km/s)", "passages": "Günlük geçiş", "color": "Hafta sonu"})
    fig.update_layout(height=320, margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig, use_container_width=True)

# --- Veri ve SQL ---------------------------------------------------------------------------
with tabs[6]:
    st.write(
        "**Kaynak.** İBB Açık Veri Portalı, *Saatlik Toplu Ulaşım Veri Seti* (İBB Açık Veri Lisansı). Her satır bir saat, hat, kart tipi ve aktarma türü için geçiş ve yolcu sayısı. "
        "Hava durumu Open-Meteo ERA5 arşivinden (CC BY 4.0)."
    )
    st.write(
        "**Kapsam.** Mart–Mayıs 2023 (92 gün, 47 milyon ham satır). Haziran 2023 dosyası da planlanmıştı, ama İBB sunucusu indirme sırasında bağlantıyı kesti; "
        "veri hattı biten ayları atladığı için Haziran sonradan tek komutla eklenebiliyor."
    )
    st.write(
        "**Dikkat.** Ham veride bir \"ilçe\" sütunu var, ama bu yolcunun bindiği yer değil, hattın kayıtlı olduğu ilçe (metrobüsün büyük kısmı Bakırköy'e yazılmış). "
        "Yanıltıcı olacağı için ilçe analizi yapmadım. Kart tiplerinin resmi açıklaması veri setinde yok."
    )
    st.subheader("Analizlerin SQL kodu")
    pick = st.selectbox("Sorgu", list(SQL_FILES), format_func=SQL_FILES.get)
    st.code(db.sql_text(pick), language="sql")
