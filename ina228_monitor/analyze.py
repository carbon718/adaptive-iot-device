#!/usr/bin/env python3
"""
Analiza i wykresy pomiaru z ina228_logger.py.

  python3 analyze.py pomiar.csv                  # wykres + podsumowanie
  python3 analyze.py pomiar.csv --save wykres.png
  python3 analyze.py pomiar.csv --from 10 --to 70  # tylko wybrany przedział [s]

Rysuje: prąd(t), moc(t) oraz energię skumulowaną(t) (z licznika INA228 i z
całkowania programowego). Znaczniki z pomiaru są zaznaczone pionowymi liniami,
a dla każdego odcinka między znacznikami liczona jest energia, ładunek i moc średnia.
"""

import argparse
import csv

import numpy as np


def load(path):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise SystemExit("Pusty plik")
    cols = {k: [] for k in rows[0]}
    for r in rows:
        for k, v in r.items():
            cols[k].append(v)
    data = {}
    for k, v in cols.items():
        if k in ("timestamp", "marker"):
            data[k] = np.array(v, dtype=object)
        else:
            data[k] = np.array(v, dtype=float)
    return data


def segment_stats(d, i0, i1):
    t = d["t_s"]
    dt_ = t[i1] - t[i0]
    e = d["energy_J"][i1] - d["energy_J"][i0]
    q = d["charge_C"][i1] - d["charge_C"][i0]
    sl = slice(i0, i1 + 1)
    return dict(duration=dt_, energy=e, charge=q,
                p_avg=e / dt_ if dt_ > 0 else 0.0,
                i_avg=q / dt_ if dt_ > 0 else 0.0,
                i_max=d["current_A"][sl].max(),
                p_max=d["power_W"][sl].max())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--from", dest="t_from", type=float, default=None, help="początek [s]")
    ap.add_argument("--to", dest="t_to", type=float, default=None, help="koniec [s]")
    ap.add_argument("--save", default=None, help="zapisz wykres do pliku (png/pdf/svg)")
    ap.add_argument("--no-show", action="store_true", help="nie otwieraj okna wykresu")
    args = ap.parse_args()

    d = load(args.csv)
    t = d["t_s"]
    mask = np.ones_like(t, dtype=bool)
    if args.t_from is not None:
        mask &= t >= args.t_from
    if args.t_to is not None:
        mask &= t <= args.t_to
    d = {k: v[mask] for k, v in d.items()}
    t = d["t_s"]
    if len(t) < 2:
        raise SystemExit("Za mało próbek w wybranym przedziale")

    # --- podsumowanie całości ---
    s = segment_stats(d, 0, len(t) - 1)
    dt_med = np.median(np.diff(t))
    print(f"Plik: {args.csv}")
    print(f"Przedział: {t[0]:.3f} – {t[-1]:.3f} s ({s['duration']:.3f} s), "
          f"{len(t)} próbek, okres ~{dt_med * 1000:.3f} ms")
    print(f"Energia (INA228):     {s['energy']:.4f} J = {s['energy'] / 3.6:.4f} mWh")
    e_sw = d["energy_sw_J"][-1] - d["energy_sw_J"][0]
    print(f"Energia (całkowanie): {e_sw:.4f} J = {e_sw / 3.6:.4f} mWh")
    print(f"Ładunek:              {s['charge']:.4f} C = {s['charge'] / 3.6:.4f} mAh")
    print(f"Moc średnia: {s['p_avg'] * 1000:.3f} mW, maks.: {s['p_max'] * 1000:.2f} mW")
    print(f"Prąd średni: {s['i_avg'] * 1000:.3f} mA, maks.: {s['i_max'] * 1000:.2f} mA")

    # --- odcinki między znacznikami ---
    m_idx = [i for i, m in enumerate(d["marker"]) if m]
    if m_idx:
        bounds = [0] + m_idx + [len(t) - 1]
        labels = ["(start)"] + [d["marker"][i] for i in m_idx]
        print("\nOdcinki między znacznikami:")
        print(f"{'od znacznika':<28}{'t0 [s]':>9}{'czas [s]':>10}{'E [mJ]':>11}"
              f"{'E [mWh]':>10}{'Q [mAh]':>10}{'P śr [mW]':>11}{'I śr [mA]':>11}{'I max [mA]':>12}")
        for k in range(len(bounds) - 1):
            a, b = bounds[k], bounds[k + 1]
            if b <= a:
                continue
            st = segment_stats(d, a, b)
            print(f"{labels[k][:27]:<28}{t[a]:9.3f}{st['duration']:10.3f}"
                  f"{st['energy'] * 1000:11.3f}{st['energy'] / 3.6:10.4f}{st['charge'] / 3.6:10.4f}"
                  f"{st['p_avg'] * 1000:11.3f}{st['i_avg'] * 1000:11.3f}{st['i_max'] * 1000:12.2f}")

    # --- wykresy ---
    if args.no_show and not args.save:
        return
    import matplotlib
    if args.no_show:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    e0 = d["energy_J"][0]
    fig, ax = plt.subplots(3, 1, sharex=True, figsize=(11, 8), constrained_layout=True)
    ax[0].plot(t, d["current_A"] * 1000, lw=0.7)
    ax[0].set_ylabel("Prąd [mA]")
    ax[1].plot(t, d["power_W"] * 1000, lw=0.7, color="tab:orange")
    ax[1].set_ylabel("Moc [mW]")
    ax[2].plot(t, (d["energy_J"] - e0) / 3.6, label="licznik INA228")
    ax[2].plot(t, (d["energy_sw_J"] - d["energy_sw_J"][0]) / 3.6, "--",
               label="całkowanie próbek")
    ax[2].set_ylabel("Energia [mWh]")
    ax[2].set_xlabel("Czas [s]")
    ax[2].legend(loc="upper left")
    for a in ax:
        a.grid(alpha=0.3)
        for i in m_idx:
            a.axvline(t[i], color="gray", ls=":", lw=1)
    for i in m_idx:
        ax[0].annotate(d["marker"][i], (t[i], 1), xycoords=("data", "axes fraction"),
                       rotation=90, va="top", ha="right", fontsize=8, color="dimgray")
    fig.suptitle(f"{args.csv}  –  E = {s['energy'] / 3.6:.4f} mWh, "
                 f"P śr = {s['p_avg'] * 1000:.2f} mW")
    if args.save:
        fig.savefig(args.save, dpi=150)
        print(f"\nWykres zapisany: {args.save}")
    if not args.no_show:
        plt.show()


if __name__ == "__main__":
    main()
