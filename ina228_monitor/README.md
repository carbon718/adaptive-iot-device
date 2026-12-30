# Monitor energii INA228 (Raspberry Pi 4B)

> [!WARNING]
> ⚠️ Code in this directory has been generated solely with the use of AI as the intention of this code is to use it as a tool rather as a part of the thesis.

Pliki:
- `ina228.py` – sterownik INA228 (I2C, smbus2), w tym liczniki sprzętowe ENERGY i CHARGE
- `ina228_logger.py` – pomiar z wybraną częstotliwością, zapis do CSV, podgląd na żywo, znaczniki zdarzeń
- `analyze.py` – podsumowanie, energia na odcinkach między znacznikami, wykresy I(t), P(t), E(t)

## 1. Przygotowanie RPi

```bash
sudo raspi-config            # Interface Options -> I2C -> Enable
sudo apt install -y i2c-tools python3-smbus2 python3-numpy python3-matplotlib
i2cdetect -y 1               # INA228 powinien być widoczny pod 0x40
```

Przy próbkowaniu szybszym niż ~100 Hz zwiększ prędkość I2C – w `/boot/firmware/config.txt`
(starsze systemy: `/boot/config.txt`) dopisz i zrestartuj:

```
dtparam=i2c_arm_baudrate=400000
```

Podłączenie: zasilanie → VIN+ → VIN- → SIM7080G (VBAT), wspólna masa. Licznik energii liczy
moc jako VBUS × I, więc VBUS musi mierzyć napięcie na zasilaniu modułu (na płytce Adafruit
domyślnie jest połączony z VIN-).

## 2. Pomiar

```bash
python3 ina228_logger.py -i 0.01 -o sim7080_attach.csv            # 100 Hz, do Ctrl+C
python3 ina228_logger.py -i 0.002 -d 300 --adc-range 1 --max-current 2   # 500 Hz, 5 min
python3 ina228_logger.py -i 1 -d 3600 -o psm_1h.csv               # 1 Hz, długi test PSM
```

Najważniejsze opcje:

| opcja | znaczenie |
|---|---|
| `-i` / `--interval` | okres próbkowania w s (`0.001` = 1 kHz, `1` = 1 Hz) |
| `-d` / `--duration` | czas pomiaru w s (0 = do Ctrl+C) |
| `-o` | plik CSV |
| `--adc-range 1` | zakres ±40,96 mV → maks. ~2,7 A, 4× lepsza rozdzielczość |
| `--max-current` | oczekiwany maks. prąd; mniejszy = mniejszy LSB prądu i energii |
| `--conv-time`, `--avg` | ręczne ustawienie ADC (domyślnie dobierane automatycznie do `-i`) |
| `--temp` | dodatkowo temperatura układu |
| `--no-reset` | nie zeruj liczników energii na starcie |

**Znaczniki:** w trakcie pomiaru wpisz tekst i naciśnij Enter (np. `AT+CGATT=1`, `MQTT publish`,
`PSM`). Trafia on do kolumny `marker`, a `analyze.py` policzy energię każdego etapu osobno.

## 3. Analiza

```bash
python3 analyze.py sim7080_attach.csv                      # podsumowanie + okno z wykresem
python3 analyze.py sim7080_attach.csv --save wykres.pdf --no-show
python3 analyze.py sim7080_attach.csv --from 12.5 --to 40  # wybrany przedział
```

## 4. Jak dobrać częstotliwość próbkowania

- **Całkowita energia nie zależy od `-i`.** INA228 w trybie ciągłym sam sumuje energię
  z każdej konwersji ADC (rejestr ENERGY, 40 bit), niezależnie od tego, jak często go odczytujesz.
  Kolumna `energy_J` jest więc wiarygodna nawet przy 1 Hz. Kolumna `energy_sw_J` (całkowanie
  odczytanych próbek) służy do porównania – przy zbyt rzadkim próbkowaniu będzie od niej odbiegać.
- **Kształt przebiegu zależy od `-i`.** SIM7080G ma krótkie impulsy prądu przy nadawaniu
  (rzędu milisekund), więc do analizy przebiegów (attach, wysyłanie) używaj 200–1000 Hz
  (`-i 0.005` … `-i 0.001`, przy I2C 400 kHz). Do długich testów PSM/eDRX wystarczy 1–10 Hz.
- Program automatycznie dobiera czas konwersji i uśrednianie ADC tak, by cykl ADC mieścił się
  w okresie próbkowania (każda próbka to nowy, uśredniony wynik). Wartości są wypisywane na starcie.
- Python na RPi realnie osiąga ok. 500–800 próbek/s (5 odczytów rejestrów na próbkę).
  Licznik „opóźnionych” w podsumowaniu pokazuje, czy zadany okres był dotrzymywany.

## Kolumny CSV

`t_s` czas od startu, `timestamp`, `vbus_V`, `current_A`, `power_W`, `energy_J` (licznik INA228),
`charge_C` (licznik INA228; mAh = C / 3,6), `energy_sw_J` (całkowanie programowe),
opcjonalnie `temp_C`, `marker`. Energia w mWh = J / 3,6.
