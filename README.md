# Prim Yönetim Sistemi (Festo)

Excel tabanlı prim hesaplama mantığını masaüstü uygulamasına taşıyan kurumsal prim yönetim platformu.

## Özellikler

- **Çoklu hedef modeli:** Her çalışan için Q1–Q4 dönemlerinde birden fazla hedef (Hedef 1, Hedef 2, …)
- **Ödeme periodu:** Her hedef için `Çeyrek` veya `Yıl Sonu` (Excel'deki Ödeme Periodu)
- **Prim hesaplama:** `90-100-130 Linear`, `90-100 Linear Cap`, `100 Threshold`
- **Gerçekleşme girişi:** Seçilen dönemdeki tüm hedefler için gerçekleşme % ve otomatik hesaplama
- **Excel içe aktarma:** Bonus şablonundan hedef ve gerçekleşme verisi aktarımı
- **Rol tabanlı giriş:** Admin ve çalışan panelleri

## Veritabanı

Uygulama **MySQL** kullanır (SQLite değil). Bağlantı `.env` dosyasından okunur:

```env
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=...
MYSQL_DATABASE=prim_app
```

Ana tablolar:

| Tablo | Açıklama |
|--------|----------|
| `employees` | Çalışanlar |
| `users` | Giriş hesapları |
| `employee_bonus_profiles` | Çalışan toplam primi |
| `employee_bonus_targets` | Dönem + hedef no bazlı plan (çoklu hedef) |
| `achievement_entries` | Gerçekleşme kayıtları |
| `bonus_results` | Hesaplanan prim sonuçları (upsert, mükerrer kayıt engelli) |
| `topics` | Konu kataloğu (isteğe bağlı) |

## Kurulum

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

MySQL'de `prim_app` veritabanının erişilebilir olduğundan emin olun, ardından:

```powershell
python app.py
```

Varsayılan admin: `admin` / `admin123`

## Excel modeli

Excel şablonu (`Bonus_Bertay.xlsx`) ile uyumlu sütunlar:

| Excel | Uygulama |
|--------|----------|
| Ad (A) | Çalışan adı |
| Bölüm (B) | Departman |
| Function (C) | Pozisyon |
| Period (H1) | Dönem kodu (Q1, Q2, …) |
| Hedef 1–7 (H–N) | Çeyrek ödemeli hedefler |
| P–Q | Yıl sonu ödemeli hedefler |
| Hedef Tipi (satır 4) | Prim hesaplama modeli |
| Ödeme Periodu (satır 3) | Çeyrek / Yıl Sonu |
| Gerçekleşme (R–X) | Gerçekleşme oranı |

**Prim Planı → Excel'den İçe Aktar** ile veri yüklenebilir. Hak edilen prim Excel'den okunmaz; uygulama `bonus_calculator.py` ile hesaplar.

## Dosya yapısı

```
app.py                 # Giriş noktası
db.py                  # MySQL işlemleri ve migrasyonlar
bonus_calculator.py    # Prim hesaplama motoru
excel_import.py        # Excel içe aktarma
constants.py           # Sabitler
views/                 # Arayüz modülleri
```

## Sonraki adımlar

1. Q2–Q4 için ayrı Excel sayfaları / şablon desteği
2. Excel'e dışa aktarma
3. Hesaplama doğrulama raporu (Excel vs Python karşılaştırma)
