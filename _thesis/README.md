# Projekt dyplomowy – szablon LaTeX (AGH, WIEiT)

Szablon pracy inżynierskiej (i magisterskiej) dla Wydziału Informatyki, Elektroniki
i Telekomunikacji AGH. Strona tytułowa odwzorowuje oficjalny wzór wydziału
([Strona tytułowa I stopień](https://iet.agh.edu.pl/egzamin-dyplomowy/)), a logo pochodzi z tego wzoru.

## Kompilacja

**Overleaf:** spakuj katalog `thesis/` do ZIP → *New Project → Upload Project*.
Kompilator: pdfLaTeX (domyślny). Overleaf sam uruchomi biber.

**Lokalnie (macOS):**

```sh
brew install --cask mactex-no-gui    # pełny TeX Live (~5 GB) z latexmk i biberem
cd thesis && make                    # = latexmk main.tex -> main.pdf
make watch                           # rekompilacja po każdym zapisie
make clean
```

W VS Code wystarczy rozszerzenie **LaTeX Workshop**. Jego domyślna receptura `latexmk`
korzysta z `.latexmkrc`.

## Struktura

| Plik / katalog | Zawartość |
|---|---|
| `aghthesis.cls` | klasa dokumentu: strona tytułowa, marginesy, fonty, nagłówki, bibliografia |
| `main.tex` | metadane (tytuł, autor, promotor, kierunek) i kolejność części |
| `front/` | `abstract.tex` (Abstract + Streszczenie), `abbreviations.tex`, `acknowledgements.tex` (opcjonalne) |
| `chapters/` | Introduction, Background, System design, Implementation, Evaluation, Conclusions |
| `appendices/` | dodatki; `z-examples.tex` to ściąga z przykładami – **usuń przed oddaniem** |
| `figures/` | grafiki (`\includegraphics{nazwa}` bez ścieżki) |
| `bibliografia.bib` | źródła (biblatex + biber, styl numeryczny w kolejności cytowania) |

## Opcje klasy

```latex
\documentclass[language=en, degree=inz]{aghthesis}
```

| Opcja | Znaczenie |
|---|---|
| `language=pl` / `en` | język pracy; ustala kolejność tytułów na stronie tytułowej, nazwy elementów, przecinek dziesiętny |
| `degree=inz` / `mgr` | „Projekt dyplomowy” (I stopień) / „Praca dyplomowa” (II stopień) |
| `fontsize=12pt` | stopień pisma (10pt, 11pt, 12pt) |
| `print` | druk dwustronny: margines na oprawę, rozdziały od nieparzystej strony |
| `final` | każde pozostawione `\TODO{...}` przerywa kompilację – użyj przed oddaniem |

Interlinia wynosi domyślnie 1,25. Jeśli promotor wymaga 1,5, odkomentuj `\setstretch{1.5}` w `main.tex`.

## Przydatne polecenia

- `\TODO{...}` – czerwony znacznik niedokończonego fragmentu.
- `\qty{3.3}{\volt}`, `\num{1234.5}` – liczby i jednostki (siunitx; separator dziesiętny zależy od `language`).
- `\abbrev{LoRa}{Long Range}` – pozycja w wykazie skrótów (`front/abbreviations.tex`).
- `\unnumberedchapter{Tytuł}` – rozdział nienumerowany, widoczny w spisie treści.
- `\cite{klucz}`, `\enquote{...}`, `~` przed odwołaniami (`Figure~\ref{...}`).

## Uwagi formalne

- **Oświadczenie o samodzielnym wykonaniu pracy** nie jest częścią pliku pracy. Składa się
  je osobno w APD/USOS, dlatego szablon go nie zawiera.
- Praca jest pisana po angielsku (`language=en`). Strona tytułowa zgodnie ze wzorem wydziału
  pozostaje po polsku: najpierw tytuł oryginalny (EN), pod nim tytuł polski.
- Streszczenie i abstrakt wpisuje się też w APD. Wersje w pracy są zwyczajowe; usuń je, jeśli
  promotor ich nie chce.
- Wydział nie publikuje wymagań co do marginesów, fontu i interlinii (poza wzorem strony
  tytułowej). Przyjęto: A4, marginesy 2,5 cm (+1 cm na oprawę w trybie `print`),
  Times 12 pt, interlinia 1,25. Ustal je z promotorem.
