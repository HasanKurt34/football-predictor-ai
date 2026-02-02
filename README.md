# FootballAI - AI Destekli Futbol Tahmin Platformu

🔮 Makine öğrenmesi ile futbol maç sonuçlarını tahmin eden modern web uygulaması.

![Python](https://img.shields.io/badge/Python-3.9+-blue)
![Flask](https://img.shields.io/badge/Flask-2.0+-green)
![ML](https://img.shields.io/badge/ML-scikit--learn-orange)

## 🚀 Özellikler

- **AI Tahminleri**: Random Forest modeli ile maç sonucu tahmini
- **Gerçek Veriler**: API-Football entegrasyonu ile canlı veriler
- **Geçmiş Analizi**: 2008'den bugüne maç verileri
- **14 ML Özelliği**: Form, gol istatistikleri, H2H, puan durumu
- **7 Lig Desteği**: Premier League, La Liga, Süper Lig ve daha fazlası
- **Modern UI**: Dark theme, responsive tasarım

## 📋 Gereksinimler

- Python 3.9+
- RapidAPI hesabı (ücretsiz)
- API-Football subscription (free tier)

## 🛠️ Kurulum

### 1. Bağımlılıkları Yükleyin

```bash
cd backend
pip install -r requirements.txt
```

### 2. API Anahtarını Ayarlayın

1. [RapidAPI](https://rapidapi.com/api-sports/api/api-football) hesabı oluşturun
2. API-Football'a subscribe olun (ücretsiz)
3. `.env.example` dosyasını `.env` olarak kopyalayın
4. API anahtarınızı ekleyin:

```env
RAPIDAPI_KEY=your_api_key_here
```

### 3. Uygulamayı Başlatın

```bash
python app.py
```

Uygulama http://localhost:5000 adresinde çalışacaktır.

## 📊 Model Eğitimi

### Web Arayüzünden

1. "Model Eğitimi" bölümüne gidin
2. Ligleri ve sezonları seçin
3. "Eğitimi Başlat" butonuna tıklayın

### Komut Satırından

```bash
cd backend
python -m ml.trainer
```

## 🔌 API Endpoint'leri

| Endpoint | Method | Açıklama |
|----------|--------|----------|
| `/api/health` | GET | Sistem durumu |
| `/api/leagues` | GET | Desteklenen ligler |
| `/api/fixtures` | GET | Maç listesi |
| `/api/fixtures/upcoming` | GET | Yaklaşan maçlar |
| `/api/standings` | GET | Puan durumu |
| `/api/h2h` | GET | Head-to-head |
| `/api/predict` | POST | Maç tahmini |
| `/api/predict/fixture/:id` | GET | Fikstür tahmini |
| `/api/train` | POST | Model eğitimi |
| `/api/model/status` | GET | Model durumu |

## 🧠 ML Özellikleri

Model aşağıdaki özellikleri kullanır:

1. **Form Puanı** - Son 5 maç performansı
2. **Gol Ortalaması** - Atılan gol ortalaması
3. **Yenilen Gol** - Yenilen gol ortalaması
4. **Kazanma Oranı** - Toplam kazanma yüzdesi
5. **H2H Geçmişi** - Head-to-head istatistikleri
6. **Puan Farkı** - Lig sıralaması farkı
7. **Ev/Deplasman Formu** - Lokasyona göre performans

## 📁 Proje Yapısı

```
football-predictor/
├── backend/
│   ├── app.py              # Flask uygulaması
│   ├── config.py           # Yapılandırma
│   ├── requirements.txt    # Bağımlılıklar
│   ├── api/
│   │   ├── football_api.py # API-Football client
│   │   └── routes.py       # API endpoint'leri
│   ├── ml/
│   │   ├── data_collector.py  # Veri toplama
│   │   ├── feature_engine.py  # Özellik mühendisliği
│   │   ├── trainer.py         # Model eğitimi
│   │   └── predictor.py       # Tahmin yapma
│   ├── models/             # Eğitilmiş modeller
│   └── data/               # Veri dosyaları
│
└── frontend/
    ├── index.html          # Ana sayfa
    ├── css/style.css       # Stiller
    └── js/app.js           # JavaScript

```

## ⚠️ Yasal Uyarı

Bu uygulama yalnızca eğitim ve eğlence amaçlıdır. Bahis tavsiyesi değildir. Kumar bağımlılık yapabilir.

## 📄 Lisans

MIT License
