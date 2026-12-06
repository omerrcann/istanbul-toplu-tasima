# İstanbul Toplu Taşıma Analizi

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://istanbul-toplu-tasima-lquabkym3d8aekkfyq5nkq.streamlit.app/)

**[Canlı demo](https://istanbul-toplu-tasima-lquabkym3d8aekkfyq5nkq.streamlit.app/)** · Uygulama bir süre kullanılmadıysa uyku modunda olabilir, açılması yarım dakika kadar sürebilir.

Bu projede İBB'nin saatlik İstanbulkart verisiyle İstanbul'da toplu taşımanın nasıl kullanıldığını inceledim: hangi saatlerde ve hangi hatlarda yoğunlaştığını, kimlerin kullandığını, bayram ve seçim gibi özel günlerin ve hava durumunun yolculuğu nasıl etkilediğini.

Ham veri ayda 15 milyonu aşkın satırdan oluşuyor. Veriyi DuckDB ile özetledim ve analizlerin tamamını SQL ile yazdım. Sonuçları interaktif bir Streamlit dashboard'unda topladım.

![Günlük geçişler](docs/gunluk.jpg)

## Araştırma soruları

1. Toplu taşıma gün içinde ve hafta boyunca nasıl yoğunlaşıyor? Raylı sistem, karayolu ve deniz arasında fark var mı?
2. Yolculuklar hatlara ne kadar dağılıyor, yoksa birkaç hatta mı toplanıyor?
3. Hangi kart tipleri hangi saatlerde ağırlıkta? Okulların kapanması yolculuğu nasıl etkiliyor?
4. Bayramlar, resmi tatiller ve seçim günleri yolculuğu ne kadar değiştiriyor?
5. Ramazan ve hava durumu (yağmur, rüzgâr, sıcaklık) yolculuğu nasıl etkiliyor?

## Bulgular

Sonuçlar 1 Mart – 31 Mayıs 2023 arasındaki 92 güne dayanıyor (616 milyon geçiş).

**Hafta içi günde ortalama 7,3 milyon geçiş var.** Geçişlerin %55'i karayolunda (otobüs ve metrobüs), %43'ü raylı sistemde, %3'ü denizde. Hafta içi akşam zirvesi (18:00) sabah zirvesinden (08:00) biraz daha yüksek. Hafta sonu sabah zirvesi neredeyse kayboluyor ve yolculuk öğleden sonraya yayılıyor.

**Yolculuklar birkaç hatta toplanıyor.** Veride 879 hat var. En yoğun 10 hat hafta içi yolculukların **%50'sini**, en yoğun 100 hat %72'sini taşıyor. Metrobüs (34) tek başına %9,5 ile en yoğun hat, onu Marmaray (%8) ve M2 metrosu (%7) izliyor. En yoğun hatların neredeyse hepsinde zirve saati 18:00.

![Saatlik profil](docs/saatler.jpg)

**İndirimli 1 kart tipi büyük ölçüde öğrencilerden oluşuyor.** Veri setinde kart tiplerinin açıklaması yok. Bunu anlamak için okulların 17–19 Nisan'daki ara tatilini bir doğal deney gibi kullandım ve bu günleri çevresindeki haftaların aynı günleriyle kıyasladım. Tatilde İndirimli 1 kartlarla yapılan geçişler **%14 azalırken** tam bilette hiçbir değişim olmadı (%0,2). İndirimli 1 kartların payı da okul giriş (07–08) ve çıkış (15–16) saatlerinde zirve yapıyor.

**Seçim günlerinde yolculuk sert düşüyor.** 14 Mayıs genel seçiminde geçişler, aynı dönemin normal pazar günlerine göre **%46**, 28 Mayıs'taki ikinci turda **%35** daha azdı. Ramazan Bayramı'nın ilk günü (Cuma) %23 düşüş varken 2. ve 3. günler normal bir hafta sonundan **%15 ve %31 daha yoğundu**. Bayram ziyaretleri toplu taşımayı artırıyor.

**Ramazan akşam saatlerini değiştiriyor.** Ramazan'da akşam zirvesi daha erken ve daha keskin. İftar saatine denk gelen 19:00'un günlük geçişler içindeki payı %7,1'den %4,6'ya iniyor. Takvim ve hava durumu etkisi çıkarıldığında Ramazan günlerinde toplam yolculuk %8 daha düşük.

**Vapurlar havaya en duyarlı ulaşım türü.** Takvim etkisi çıkarıldığında:
- Gündüz rüzgârı 10 km/s arttığında vapur yolculuğu **%6,6** azalıyor. Karayolu ve raylı sistemde anlamlı bir etki yok.
- Yağış miktarı iki katına çıktığında vapurda %7,9, karayolu ve raylı sistemde yaklaşık %2 düşüş var.
- Sıcaklık 5 °C arttığında vapur yolculuğu %9,5 artıyor.

![En yoğun hatlar](docs/hatlar.jpg)

## Veri

- **Toplu taşıma:** [İBB Açık Veri Portalı](https://data.ibb.gov.tr), *Saatlik Toplu Ulaşım Veri Seti*, İBB Açık Veri Lisansı. Her satır bir saat, hat, kart tipi ve aktarma türü için geçiş ve yolcu sayısını içeriyor.
- **Hava durumu:** [Open-Meteo](https://open-meteo.com) ERA5 arşivi, CC BY 4.0. Saatlik sıcaklık, yağış ve rüzgâr.
- **Takvim:** Resmi tatiller, bayramlar, seçim günleri, Ramazan ve okul ara tatili `tasima/days.py` dosyasında.

**Kapsam:** Mart–Mayıs 2023, toplam 47 milyon ham satır. Haziran 2023'ü de eklemeyi planlamıştım, ama İBB sunucusu bağlantıyı yaklaşık 100 saniyede kesiyor ve 1,5 GB'lık Haziran dosyası o sırada indirilemedi. Veri hattı biten ayları atladığı için Haziran sonradan aynı komutla eklenebiliyor.

**Dikkat edilmesi gerekenler:**
- Ham veride bir ilçe sütunu var, ama bu yolcunun bindiği yer değil, hattın kayıtlı olduğu ilçe. Örneğin metrobüsün büyük kısmı Bakırköy'e yazılmış. Yanıltıcı olacağı için ilçe analizi yapmadım.
- Kart tiplerinin resmi açıklaması veri setinde bulunmuyor. "Öğrenci ağırlıklı" etiketi yukarıdaki ara tatil analizine dayanıyor.
- Hat isimleri ham veride Türkçe karakter içermiyor (ör. "Uskudar").

## Yöntem

**Veri hattı.** Aylık CSV dosyaları (1,5 GB civarı) tek tek indirilip DuckDB ile özetleniyor, ham dosya ardından siliniyor. Projede yalnızca birkaç yüz KB'lık parquet dosyaları kalıyor:
- `hourly`: tarih × saat × ulaşım türü × kart tipi × aktarma
- `line_daily`: tarih × hat
- `line_hourly`: ay × hat × saat × hafta içi/sonu

**SQL analizleri.** Her analiz `sql/` klasöründe ayrı bir dosya. Sorgularda CTE'ler, pencere fonksiyonları (`rank`, `row_number`, kümülatif toplam, `PARTITION BY`), `FILTER` ile koşullu toplamalar ve kendi kendine birleştirme (self-join) kullandım. Örneğin özel günlerin etkisi, her özel günü ±3 hafta içindeki aynı haftanın günlerinin (tatil olmayan) ortalamasıyla kıyaslayan bir self-join ile hesaplanıyor.

**Hava durumu modeli.** Günlük geçiş sayısının logaritmasını yağış, rüzgâr, sıcaklık, haftanın günü, Ramazan ve doğrusal bir zaman eğilimiyle modelledim. Sadece normal günleri (tatil ve seçim günleri hariç) kullandım. Ardışık günler birbirine bağımlı olduğu için standart hataları Newey–West yöntemiyle düzelttim.

## Kurulum ve çalıştırma

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   |   macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Özetlenmiş veriler (`data/*.parquet`) repoda yer aldığı için dashboard ek bir adım gerekmeden açılıyor. Veriyi sıfırdan oluşturmak için:

```bash
python -m tasima ingest     # aylık dosyaları indirip özetler (ay başına ~1,5 GB indirme)
python -m tasima weather    # hava durumu verisi
pytest                      # testler
```

## Proje yapısı

```
tasima/
├── ingest.py     # indirme ve DuckDB ile özetleme
├── db.py         # parquet dosyaları üzerinde DuckDB bağlantısı, SQL çalıştırıcı
├── days.py       # tatiller, seçimler, Ramazan, okul takvimi
├── weather.py    # Open-Meteo
├── analysis.py   # hava durumu regresyonu
└── __main__.py   # komut satırı
sql/              # analizlerin SQL kodları
streamlit_app.py  # dashboard
tests/            # testler
```

SQL testleri, cevabı önceden bilinen küçük yapay veriler kullanıyor. Örneğin bir bayram gününü yapay olarak %50 düşürüp sorgunun bu düşüşü doğru bulup bulmadığını kontrol ediyor.

## Sonraki adımlar

- Haziran 2023'ü ekleyerek okulların kapanmasının ve Kurban Bayramı'nın etkisine bakmak.
- 2020 verisiyle pandemi dönemini karşılaştırmak.
- GTFS verisiyle hatları haritada göstermek.

**Teknolojiler:** Python, SQL, DuckDB, Pandas, statsmodels, Plotly, Streamlit, pytest
