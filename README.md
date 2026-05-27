# DesktopPet

Lekki desktop pet w Pythonie (tkinter + Pillow).  
Siedzi na ekranie, chodzi, spada, wspina się na otwarte okna i reaguje na kliknięcia.

## Wymagania

- Python 3.10+  
- Pillow: `pip install Pillow`

## Uruchomienie

```
python main.py
```

Prawy przycisk myszy → **Zamknij**.

---

## Dodawanie własnych animacji

Każdy stan to osobny folder z PNG **lub** plik GIF.

```
assets/
├── idle/          ← lub idle.gif
├── walk/          ← lub walk.gif
├── fall/          ← lub fall.gif
├── land/          ← lub land.gif   (one-shot: gra raz, potem idle)
├── climb/         ← lub climb.gif
├── sit/           ← lub sit.gif
└── click/         ← lub click.gif  (one-shot: gra raz po kliknięciu)
```

### Wymagania dla grafik

| Parametr        | Wartość                          |
|-----------------|----------------------------------|
| Format          | PNG (RGBA) lub GIF               |
| Rozmiar         | dowolny – skalowany do 128×128   |
| Tło             | **przezroczyste**; unikaj czystej bieli (#fff) w sprites |
| Nazwy PNG       | posortowane alfabetycznie = kolejność klatek |

### Przykład promptu dla ChatGPT / DALL-E

> "Pixel-art desktop pet cat, 128×128 px, transparent background (RGBA PNG).
> Idle animation, 6 frames, slight breathing motion."

---

## Jak działa silnik

### Stany

| Stan    | Opis                                           |
|---------|------------------------------------------------|
| `idle`  | stoi w miejscu                                 |
| `walk`  | chodzi w lewo lub prawo                        |
| `fall`  | spada pod wpływem grawitacji                   |
| `land`  | lądowanie – animacja jednorazowa               |
| `climb` | wspina się na krawędź okna                     |
| `sit`   | siedzi (możliwe po wejściu na okno)            |
| `click` | reaguje na kliknięcie                          |
| `drag`  | jest przeciągany (fizyka zatrzymana)           |

### Platformy (Windows only)

Pet używa `EnumWindows` (ctypes) do znajdowania wszystkich widocznych okien.
Górna krawędź każdego okna staje się platformą.  
Pasek zadań jest wykrywany przez `SPI_GETWORKAREA`.

Wyniki są cache'owane co 0.5 s – minimalny narzut CPU.

### Grawitacja

Pet spada gdy przestaje stać na platformie (okno się zamknęło, zsunął się z krawędzi itp.).

### Wspinaczka

Podczas chodzenia pet sprawdza czy przed nim jest krawędź okna niższego niż 80 px.
Jeśli tak – przechodzi w `climb` i przesuwa się w górę do docelowej platformy.

### Crossfade

Przejścia między stanami to płynne blendowanie ostatniej klatki z pierwszą klatką
nowego stanu przez `CROSSFADE_FRAMES` (domyślnie 6) klatek.
