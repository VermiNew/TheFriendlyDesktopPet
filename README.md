# DesktopPet

Lekki desktop pet w Pythonie (tkinter + Pillow).  
Siedzi na ekranie, chodzi, spada pod wpływem grawitacji, wspina się na otwarte okna i reaguje na kliknięcia.

---

## Szybki start

```powershell
.\setup_pet.ps1
```

Skrypt zainstaluje Pillowa i uruchomi peta. Przy kolejnych uruchomieniach wystarczy:

```powershell
python main.py
```

Prawy przycisk myszy na pecie → **Zamknij**.

---

## Dodawanie własnych animacji

### Struktura folderów

```
assets/
├── idle/       ← animacja spoczynku
├── walk/       ← chodzenie
├── fall/       ← spadanie
├── land/       ← lądowanie (one-shot: gra raz, potem idle)
├── climb/      ← wspinaczka na okno
├── sit/        ← siedzenie na oknie
└── click/      ← reakcja na kliknięcie (one-shot)
```

### Format plików

Wrzuć do każdego folderu pliki PNG posortowane alfabetycznie — to wyznacza kolejność klatek:

```
assets/idle/
├── idle_01.png
├── idle_02.png
├── idle_03.png
└── ...
```

| Parametr     | Wymaganie                                      |
|--------------|------------------------------------------------|
| Format       | **PNG z przezroczystością (RGBA)**             |
| Rozmiar      | dowolny — skalowany automatycznie do 128×128  |
| Tło          | przezroczyste; **unikaj czystej bieli #ffffff** w sprites (jest kolorem transparency) |
| Nazwy plików | dowolne, byleby sortowały się w dobrej kolejności |

> **PNG jest formatem preferowanym.** GIF jest obsługiwany jako fallback — jeśli folder jest pusty, silnik szuka pliku `assets/<stan>.gif`.

### Prompt dla ChatGPT / DALL-E

Przykładowy prompt do generowania spritów:

```
Pixel-art desktop pet [opis postaci], 128×128 px,
transparent background (RGBA PNG), no white background.
[nazwa stanu] animation, [N] frames,
[opis ruchu, np. "gentle breathing" / "walking cycle" / "falling with arms flailing"].
Export each frame as a separate PNG file named [stan]_01.png, [stan]_02.png, etc.
```

---

## Jak działa silnik

### Stany i przejścia

```
IDLE ←→ WALK → CLIMB → SIT
  ↓        ↓
FALL  ←  FALL
  ↓
LAND → IDLE
```

| Stan    | Opis                                             |
|---------|--------------------------------------------------|
| `idle`  | stoi w miejscu, losowe zachowania co ~4 s        |
| `walk`  | chodzi lewo/prawo, odwraca się na krawędzi       |
| `fall`  | spada pod wpływem grawitacji                     |
| `land`  | animacja lądowania — one-shot                    |
| `climb` | wspina się na krawędź pobliskiego okna           |
| `sit`   | siedzi na górze okna (30% szans po wspinaczce)   |
| `click` | reakcja na kliknięcie — one-shot                 |

### Platformy (Windows)

Pet używa `EnumWindows` przez `ctypes` do znajdowania widocznych okien.
Górna krawędź każdego okna to platforma do stania.
Pasek zadań wykrywany przez `SPI_GETWORKAREA` — pet nigdy nie spada niżej niż jego górna krawędź.
Wyniki są cache'owane co 0,5 s.

### Grawitacja i wspinaczka

Pet stosuje prostą grawitację gdy nie stoi na platformie.
Podczas chodzenia sprawdza czy przed nim jest krawędź okna o maksymalnie 80 px wyżej — jeśli tak, wspina się na nie.

### Crossfade

Przejścia między stanami to płynne blendowanie ostatniej klatki z pierwszą klatką nowego stanu przez 6 klatek (≈ 200 ms).
