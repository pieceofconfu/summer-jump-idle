# Yaz Tırmanışı — Şehirler Turu

Python + Pygame ile yazılmış, **yaz temalı** 2D dikey tırmanma oyunu. Oyuncu
otomatik zıplayarak güneşli taş çıkıntılarda yukarı tırmanır; her 25 basamakta
şehir/bölge değişir. Art arda atlamalar combo (streak) çarpanı, toz patlamaları
ve şok halkaları üretir.

## Gereksinimler

- Python 3.10+
- `pygame` veya `pygame-ce`

```powershell
pip install pygame-ce
# ya da: pip install pygame
```

## Çalıştırma

```powershell
cd D:\Projects\yaz-tirmanma
python main.py
```

Başsız (penceresiz) hızlı doğrulama:

```powershell
python main.py --smoke
```

## Kontroller

| Tuş | İşlev |
| --- | --- |
| `A` / `D` veya `←` / `→` | Sağa-sola yönlendirme |
| — | Zıplama otomatik (platforma değince) |
| `P` | Duraklat / devam et |
| `M` | Sesi aç / kapat |
| `R` | Oyun bittiğinde yeniden başlat |
| `ESC` | Çıktı |

## Bölgeler (her 25 basamakta döngüsel)

1. **Los Angeles** — Gün Batımı Sahili (palmiye silüetleri, sıcak turuncu tonlar)
2. **San Francisco** — Altın Kapı (asma köprü, altın saat ışığı)
3. **Las Vegas** — Neon Şeridi (piramit, kuleler, dönme dolap, alacakaranlık)
4. **New York** — Işıklı Gökdelenler (Empire State silüeti, puslu mavi gökyüzü)
5. **Chicago** — Göl Kıyısı (Willis Kulesi, göl dalgaları)

Döngü 25 → 50 → 75 … basamaklarda tekrar başa döner.

## Oynanış ve puanlama

- Her yeni (daha yüksek) platforma iniş **10 × combo** puan verir.
- İnişler arası süre `1.45 sn` içindeyse combo artar: `x2 COMBO`, `x3 COMBO`…
  (üst sınır x10). Combo kırılınca baştan başlar.
- **Combo kilometre taşları:** `x5` ve `x10` anlarında büyük geri bildirim,
  parlama ve ekstra sarsıntı tetiklenir.
- **Güneş madalyonları:** platformların üzerinde süzülen toplanabilirler,
  `50 × combo` puan verir ve HUD'da yıldız sayısı artar.
- **Trambolin platformlar:** turuncu yaylı çıkıntılar normalden çok daha
  yükseğe fırlatır (`BOING!`).
- **Bölge bonusu:** her yeni şehre geçişte `+120` puan.
- **Artan zorluk:** basamak ilerledikçe platform aralıkları açılır,
  platformlar daralır.
- Combo büyüdükçe toz patlaması, şok halkası, oyuncu izi ve ekran
  sarsıntısı güçlenir.
- Kırılgan taş çıkıntılar ilk zıplamadan ~0.22 sn sonra düşer.
- Hareketli çıkıntılar sağa-sola süzülür.
- Düşerseniz oyun biter; en iyi skor ve rekor basamak `highscore.json`
  dosyasında tutulur.

## Görsel ve ses teması

- Sıcak yaz gökyüzü geçişleri, parlayan güneş ve yumuşak bulutlar
- Oyuncu: tişört, şort, kırmızı şapka ve güneş gözlüğü
- Platformlar: güneşte ısınmış taş/catı çıkıntıları (buz yok)
- Havada süzülen polen/toz zerreleri ve martılar (kar yerine yaz meltemi)
- Bölgeye göre değişen şehir silüetleri ve parallax katmanı
- Prosedürel ses efektleri (zıplama, combo, yıldız, trambolin, bölge,
  oyun sonu) — harici ses dosyası gerekmez

## Dosya yapısı

```
yaz-tirmanma/
├── main.py        # oyun döngüsü, kamera, HUD, bölge/combo mantığı, giriş noktası
├── regions.py     # 5 şehir paleti + prosedürel parallax arka planlar
├── entities.py    # oyuncu, platformlar, yıldızlar, martılar, parçacıklar
├── audio.py       # prosedürel ses efektleri (harici dosya yok)
├── settings.py    # sabitler ve terminale aşama logu yardımcısı
└── README.md
```

## Terminal aşama bildirimleri

Oyun çalışırken ana terminale `[ASAMA]` etiketli satırlar basılır:

- oyun başlangıcı ve kontrol bilgisi,
- her bölge geçişi (`Basamak 25: yeni bolge -> San Francisco ...`),
- duraklatma/devam,
- oyun sonu özeti (skor, en iyi, basamak, bölge),
- `--smoke` modunda doğrulama adımları.
