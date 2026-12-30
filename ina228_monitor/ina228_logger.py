#!/usr/bin/env python3
"""
Logger zużycia energii z INA228 dla Raspberry Pi.

Przykłady:
  python3 ina228_logger.py                        # 10 próbek/s, zapis do pliku z datą
  python3 ina228_logger.py -i 0.005 -d 600        # 200 próbek/s przez 10 minut
  python3 ina228_logger.py -i 0.01 -o test_psm.csv --adc-range 1 --max-current 2

W trakcie pomiaru możesz wpisać tekst i nacisnąć Enter – zostanie zapisany jako
znacznik (kolumna "marker"), np. "AT+CGATT=1", "wysylanie MQTT", "PSM".
Ctrl+C kończy pomiar i wyświetla podsumowanie.
"""

import argparse
import csv
import datetime as dt
import os
import queue
import signal
import sys
import threading
import time

from ina228 import INA228, CONV_TIMES_US, AVG_COUNTS


def parse_args():
    p = argparse.ArgumentParser(description="Logger energii INA228 (RPi)",
                                formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    p.add_argument("-i", "--interval", type=float, default=0.1,
                   help="okres próbkowania [s] (np. 0.001 = 1 kHz, 1 = co sekundę)")
    p.add_argument("-d", "--duration", type=float, default=0,
                   help="czas pomiaru [s]; 0 = do Ctrl+C")
    p.add_argument("-o", "--output", default=None,
                   help="plik CSV (domyślnie pomiar_RRRRMMDD_GGMMSS.csv)")
    p.add_argument("--display", type=float, default=1.0,
                   help="co ile sekund odświeżać podgląd w terminalu")
    p.add_argument("--bus", type=int, default=1, help="numer magistrali I2C")
    p.add_argument("--address", type=lambda x: int(x, 0), default=0x40, help="adres I2C")
    p.add_argument("--shunt", type=float, default=0.015, help="rezystancja bocznika [Ω]")
    p.add_argument("--max-current", type=float, default=10.0,
                   help="maksymalny oczekiwany prąd [A] (mniejszy = lepsza rozdzielczość)")
    p.add_argument("--adc-range", type=int, choices=[0, 1], default=0,
                   help="0: ±163.84 mV (do ~10.9 A), 1: ±40.96 mV (do ~2.7 A, 4x dokładniej)")
    p.add_argument("--conv-time", type=int, choices=sorted(CONV_TIMES_US), default=None,
                   help="czas konwersji ADC [µs]; domyślnie dobierany do --interval")
    p.add_argument("--avg", type=int, choices=sorted(AVG_COUNTS), default=None,
                   help="uśrednianie ADC; domyślnie dobierane do --interval")
    p.add_argument("--temp", action="store_true",
                   help="mierz i zapisuj temperaturę układu (wydłuża cykl konwersji)")
    p.add_argument("--no-reset", action="store_true",
                   help="nie zeruj liczników energii/ładunku na starcie")
    return p.parse_args()


def auto_adc_settings(interval, n_channels):
    """Dobiera czas konwersji i uśrednianie tak, aby cykl ADC <= okres próbkowania.
    Preferuje jak najdłuższe uśrednianie (mniej szumu), zachowując świeże dane w każdej próbce."""
    best = (50, 1)
    best_period = 0
    for ct in sorted(CONV_TIMES_US):
        for avg in sorted(AVG_COUNTS):
            period = n_channels * ct * 1e-6 * avg
            if period <= interval and period > best_period:
                best, best_period = (ct, avg), period
    return best


def stdin_reader(q):
    for line in sys.stdin:
        line = line.strip()
        if line:
            q.put(line)


def fmt_energy(j):
    return f"{j:9.3f} J = {j / 3.6:9.4f} mWh"


def main():
    args = parse_args()
    n_ch = 3 if args.temp else 2
    ct, avg = auto_adc_settings(args.interval, n_ch)
    if args.conv_time is not None:
        ct = args.conv_time
    if args.avg is not None:
        avg = args.avg

    ina = INA228(bus=args.bus, address=args.address, shunt_ohms=args.shunt,
                 max_current=args.max_current, adc_range=args.adc_range,
                 conv_time_us=ct, avg=avg, measure_temp=args.temp)

    if not args.no_reset:
        ina.reset_accumulators()

    out = args.output or dt.datetime.now().strftime("pomiar_%Y%m%d_%H%M%S.csv")
    print(f"Plik:            {os.path.abspath(out)}")
    print(f"Okres próbkow.:  {args.interval * 1000:.3f} ms ({1 / args.interval:.1f} Hz)")
    print(f"ADC:             konwersja {ct} µs, uśrednianie x{avg}, "
          f"cykl {ina.conversion_period_s * 1000:.3f} ms, ADCRANGE={args.adc_range}")
    print(f"Rozdzielczość:   I = {ina.current_lsb * 1e6:.3f} µA, E = {ina.energy_lsb * 1e3:.4f} mJ")
    if ina.conversion_period_s > args.interval * 1.01:
        print("UWAGA: cykl ADC dłuższy niż okres próbkowania – kolejne próbki będą się powtarzać.")
    print("Wpisz tekst + Enter, aby dodać znacznik. Ctrl+C kończy pomiar.\n")

    stop = threading.Event()
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    signal.signal(signal.SIGTERM, lambda *_: stop.set())

    markers = queue.Queue()
    if sys.stdin.isatty():
        threading.Thread(target=stdin_reader, args=(markers,), daemon=True).start()

    header = ["t_s", "timestamp", "vbus_V", "current_A", "power_W",
              "energy_J", "charge_C", "energy_sw_J"]
    if args.temp:
        header.append("temp_C")
    header.append("marker")

    n = 0
    overruns = 0
    energy_sw = 0.0
    prev_t = prev_p = None
    i_min, i_max, p_max = float("inf"), float("-inf"), 0.0
    energy = charge = 0.0

    with open(out, "w", newline="", buffering=1 << 16) as f:
        w = csv.writer(f)
        w.writerow(header)

        t0 = time.perf_counter()
        wall0 = time.time()
        next_t = t0
        next_display = t0
        next_flush = t0 + 1.0

        while not stop.is_set():
            # --- precyzyjne czekanie na kolejną chwilę próbkowania ---
            now = time.perf_counter()
            if now < next_t:
                if next_t - now > 0.002:
                    time.sleep(next_t - now - 0.001)
                while time.perf_counter() < next_t:
                    pass

            ts = time.perf_counter()
            v = ina.bus_voltage()
            i = ina.current()
            p = ina.power()
            energy = ina.energy()
            charge = ina.charge()
            t = ts - t0

            # całkowanie programowe (metoda trapezów) – do porównania z licznikiem sprzętowym
            if prev_t is not None:
                energy_sw += 0.5 * (p + prev_p) * (t - prev_t)
            prev_t, prev_p = t, p

            i_min, i_max, p_max = min(i_min, i), max(i_max, i), max(p_max, p)

            marker = ""
            try:
                marker = markers.get_nowait()
                print(f"\n[znacznik @ {t:.3f} s] {marker}")
            except queue.Empty:
                pass

            row = [f"{t:.6f}",
                   dt.datetime.fromtimestamp(wall0 + t).isoformat(timespec="milliseconds"),
                   f"{v:.6f}", f"{i:.7f}", f"{p:.7f}",
                   f"{energy:.6f}", f"{charge:.6f}", f"{energy_sw:.6f}"]
            if args.temp:
                row.append(f"{ina.die_temperature():.2f}")
            row.append(marker)
            w.writerow(row)
            n += 1

            # --- harmonogram ---
            next_t += args.interval
            after = time.perf_counter()
            if after > next_t:
                overruns += 1
                if after - next_t > args.interval:  # nie nadrabiamy zaległości seriami
                    next_t = after

            if after >= next_flush:
                f.flush()
                next_flush = after + 1.0

            if args.display > 0 and after >= next_display:
                next_display = after + args.display
                sys.stdout.write(
                    f"\r t={t:8.1f}s  U={v:6.3f}V  I={i * 1000:8.2f}mA  P={p * 1000:8.2f}mW  "
                    f"E={energy:9.3f}J ({energy / 3.6:8.3f}mWh)  Q={charge / 3.6:8.3f}mAh  "
                    f"[{n} próbek]   ")
                sys.stdout.flush()

            if args.duration and t >= args.duration:
                break

    total_t = time.perf_counter() - t0
    ina.close()

    print("\n\n===== PODSUMOWANIE =====")
    print(f"Czas pomiaru:           {total_t:.3f} s")
    print(f"Liczba próbek:          {n} (śr. {n / total_t:.1f} Hz, opóźnionych: {overruns})")
    print(f"Energia (INA228):       {fmt_energy(energy)}")
    print(f"Energia (całkowanie):   {fmt_energy(energy_sw)}")
    print(f"Ładunek (INA228):       {charge:.4f} C = {charge / 3.6:.4f} mAh")
    if total_t > 0:
        print(f"Moc średnia:            {energy / total_t * 1000:.3f} mW")
        print(f"Prąd średni:            {charge / total_t * 1000:.3f} mA")
    if n:
        print(f"Prąd min/max:           {i_min * 1000:.2f} / {i_max * 1000:.2f} mA")
        print(f"Moc maks.:              {p_max * 1000:.2f} mW")
    print(f"Dane zapisane w:        {out}")


if __name__ == "__main__":
    main()
