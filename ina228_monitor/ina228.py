"""
Minimalny sterownik INA228 (Texas Instruments) dla Raspberry Pi przez I2C (smbus2).

Obsługuje rejestry: VBUS, VSHUNT, CURRENT, POWER, ENERGY (40 bit), CHARGE (40 bit),
DIETEMP oraz konfigurację ADC (czas konwersji, uśrednianie, zakres).

Wzory wg dokumentacji INA228 (TI SBOS959):
  CURRENT_LSB = I_max / 2^19
  SHUNT_CAL   = 13107.2e6 * CURRENT_LSB * R_SHUNT   (x4 gdy ADCRANGE = 1)
  I [A]  = CURRENT * CURRENT_LSB
  P [W]  = POWER   * 3.2 * CURRENT_LSB
  E [J]  = ENERGY  * 16 * 3.2 * CURRENT_LSB
  Q [C]  = CHARGE  * CURRENT_LSB
"""

try:
    from smbus2 import SMBus, i2c_msg
except ImportError:  # pozwala zaimportować moduł bez smbus2 (np. do testów)
    SMBus = None
    i2c_msg = None

# Adresy rejestrów
REG_CONFIG = 0x00
REG_ADC_CONFIG = 0x01
REG_SHUNT_CAL = 0x02
REG_VSHUNT = 0x04
REG_VBUS = 0x05
REG_DIETEMP = 0x06
REG_CURRENT = 0x07
REG_POWER = 0x08
REG_ENERGY = 0x09
REG_CHARGE = 0x0A
REG_DIAG_ALRT = 0x0B
REG_MANUFACTURER_ID = 0x3E
REG_DEVICE_ID = 0x3F

# Czas konwersji [µs] -> kod 3-bitowy (VBUSCT / VSHCT / VTCT)
CONV_TIMES_US = {50: 0, 84: 1, 150: 2, 280: 3, 540: 4, 1052: 5, 2074: 6, 4120: 7}
# Liczba uśrednianych próbek -> kod 3-bitowy (AVG)
AVG_COUNTS = {1: 0, 4: 1, 16: 2, 64: 3, 128: 4, 256: 5, 512: 6, 1024: 7}

# Tryb ciągły: VBUS + VSHUNT + temperatura (0xF). Akumulatory ENERGY/CHARGE
# są aktualizowane wyłącznie w trybie ciągłym.
MODE_CONT_ALL = 0xF
MODE_CONT_VBUS_VSHUNT = 0xB


def _signed(value, bits):
    if value & (1 << (bits - 1)):
        value -= 1 << bits
    return value


class INA228:
    def __init__(self, bus=1, address=0x40, shunt_ohms=0.015, max_current=10.0,
                 adc_range=0, conv_time_us=1052, avg=16, measure_temp=True, _bus=None):
        """
        bus          – numer magistrali I2C (na RPi 4B: 1)
        address      – adres I2C (Adafruit domyślnie 0x40)
        shunt_ohms   – rezystancja bocznika (Adafruit INA228: 0.015 Ω)
        max_current  – oczekiwany maksymalny prąd [A] – wyznacza rozdzielczość
        adc_range    – 0: ±163.84 mV, 1: ±40.96 mV (4x lepsza rozdzielczość, mniejszy zakres)
        conv_time_us – czas pojedynczej konwersji (50…4120 µs)
        avg          – liczba uśrednianych próbek (1…1024)
        """
        if conv_time_us not in CONV_TIMES_US:
            raise ValueError(f"conv_time_us musi być jednym z {sorted(CONV_TIMES_US)}")
        if avg not in AVG_COUNTS:
            raise ValueError(f"avg musi być jednym z {sorted(AVG_COUNTS)}")
        if adc_range not in (0, 1):
            raise ValueError("adc_range musi być 0 lub 1")

        self.address = address
        self.shunt_ohms = shunt_ohms
        self.max_current = max_current
        self.adc_range = adc_range
        self.conv_time_us = conv_time_us
        self.avg = avg
        self.measure_temp = measure_temp

        full_scale_v = 0.04096 if adc_range else 0.16384
        max_by_shunt = full_scale_v / shunt_ohms
        if max_current > max_by_shunt:
            print(f"[INA228] UWAGA: max_current={max_current} A przekracza zakres bocznika "
                  f"({max_by_shunt:.2f} A przy ADCRANGE={adc_range}).")

        self.current_lsb = max_current / (1 << 19)
        self.power_lsb = 3.2 * self.current_lsb
        self.energy_lsb = 16 * 3.2 * self.current_lsb
        self.vshunt_lsb = 78.125e-9 if adc_range else 312.5e-9

        shunt_cal = 13107.2e6 * self.current_lsb * shunt_ohms
        if adc_range:
            shunt_cal *= 4
        self.shunt_cal = int(round(shunt_cal))
        if not 0 < self.shunt_cal <= 0x7FFF:
            raise ValueError(f"SHUNT_CAL={self.shunt_cal} poza zakresem – zmień max_current")

        if _bus is not None:
            self.bus = _bus
        else:
            if SMBus is None:
                raise RuntimeError("Brak biblioteki smbus2: pip install smbus2")
            self.bus = SMBus(bus)

        self._check_id()
        self.configure()

    # ---------- niskopoziomowy dostęp ----------
    def _read(self, reg, nbytes):
        data = self.bus.read_i2c_block_data(self.address, reg, nbytes)
        value = 0
        for b in data:
            value = (value << 8) | b
        return value

    def _write16(self, reg, value):
        self.bus.write_i2c_block_data(self.address, reg, [(value >> 8) & 0xFF, value & 0xFF])

    # ---------- konfiguracja ----------
    def _check_id(self):
        man = self._read(REG_MANUFACTURER_ID, 2)
        dev = self._read(REG_DEVICE_ID, 2)
        if man != 0x5449 or (dev >> 4) != 0x228:
            raise RuntimeError(f"To nie wygląda na INA228 (MANUFACTURER_ID=0x{man:04X}, "
                               f"DEVICE_ID=0x{dev:04X}). Sprawdź adres I2C.")

    def configure(self):
        # reset układu
        self._write16(REG_CONFIG, 0x8000)
        # CONFIG: ADCRANGE (bit 4)
        self._write16(REG_CONFIG, (self.adc_range & 1) << 4)
        # ADC_CONFIG: MODE[15:12] VBUSCT[11:9] VSHCT[8:6] VTCT[5:3] AVG[2:0]
        ct = CONV_TIMES_US[self.conv_time_us]
        mode = MODE_CONT_ALL if self.measure_temp else MODE_CONT_VBUS_VSHUNT
        temp_ct = ct if self.measure_temp else 0
        adc_cfg = (mode << 12) | (ct << 9) | (ct << 6) | (temp_ct << 3) | AVG_COUNTS[self.avg]
        self._write16(REG_ADC_CONFIG, adc_cfg)
        self._write16(REG_SHUNT_CAL, self.shunt_cal)

    @property
    def conversion_period_s(self):
        """Czas, po którym układ ma nowy (uśredniony) wynik."""
        n_channels = 3 if self.measure_temp else 2
        return n_channels * self.conv_time_us * 1e-6 * self.avg

    def reset_accumulators(self):
        """Zeruje rejestry ENERGY i CHARGE (bit RSTACC)."""
        self._write16(REG_CONFIG, ((self.adc_range & 1) << 4) | (1 << 14))

    # ---------- pomiary ----------
    def bus_voltage(self):
        return (self._read(REG_VBUS, 3) >> 4) * 195.3125e-6

    def shunt_voltage(self):
        return _signed(self._read(REG_VSHUNT, 3) >> 4, 20) * self.vshunt_lsb

    def current(self):
        return _signed(self._read(REG_CURRENT, 3) >> 4, 20) * self.current_lsb

    def power(self):
        return self._read(REG_POWER, 3) * self.power_lsb

    def energy(self):
        """Energia zakumulowana od resetu [J]."""
        return self._read(REG_ENERGY, 5) * self.energy_lsb

    def charge(self):
        """Ładunek zakumulowany od resetu [C] (może być ujemny)."""
        return _signed(self._read(REG_CHARGE, 5), 40) * self.current_lsb

    def die_temperature(self):
        return _signed(self._read(REG_DIETEMP, 2), 16) * 7.8125e-3

    def close(self):
        try:
            self.bus.close()
        except Exception:
            pass
