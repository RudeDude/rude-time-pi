# Rude Time Pi

> **Online, not finished.** The wiring matches the diagrams, gpsd and chrony are installed, and the PPS and NMEA sources have been tested. The five GPS jumper pins are only friction-fit in the through-holes. They conduct, and they still need to be soldered. The receiver pass is [scripts/ubx-receiver-setup.py](scripts/ubx-receiver-setup.py), described in [SETUP.md](SETUP.md), and it has not been confirmed on this Pi. The kernel attempt is written there too and has not been applied. The monitoring tools, the helper scripts, and temperature compensation below are not done yet. Expect this file and SETUP.md to change as those are tried.

A Raspberry Pi 3 Model B stratum 1 NTP server. A u-blox NEO-M9N supplies GPS time and a once-per-second pulse. A DS3231 keeps time while the satellites and the network are both unavailable, and across a power cut.

This project follows the GPS-plus-chrony idea in [Jeff Geerling's time-pi](https://github.com/geerlingguy/time-pi). It does not copy that repository's hardware or its install method.

## What this is, and what it is not

time-pi is Jeff Geerling's stratum 1 server. His build is a Raspberry Pi 5, a timing-grade u-blox ZED-F9T on a TimeHAT, and an Intel i226 NIC. The playbook in that repo configures gpsd, chrony, and Linux PTP, and it installs a patched Intel driver so the NIC can timestamp the GPS pulse. That path is for nanosecond PTP on a LAN.

This Pi cannot do that. It is a Raspberry Pi 3 Model B v1.2. Its Ethernet controller sits behind USB and has no hardware clock to timestamp packets. PTP is out of scope, and so is Ansible. The part worth reproducing is the time source:

- The GPS pulse is the reference.
- The GPS serial stream tells chrony which second that pulse belongs to.
- Internet NTP is the fallback when the receiver has no fix.
- A battery-backed clock holds the time when both of those are gone, and when the power has been off.

With a satellite fix, the system clock should land in the microsecond range. The NEO-M9N pulse itself is specified at 30 ns RMS (99% within 60 ns). The Pi's interrupt path is what widens that to microseconds. That is still a normal stratum 1 NTP server. It is not a PTP grandmaster.

## Hardware

| Role | Part |
| --- | --- |
| Computer | Raspberry Pi 3 Model B v1.2, Raspberry Pi OS Lite (64-bit) |
| GNSS | SparkFun GPS Breakout NEO-M9N, SMA, Qwiic (GPS-17285) |
| Holdover clock | One DS3231 module with AT24C32 EEPROM and a CR2032 |
| Antenna | Slinkdsco active quadrifilar helix, SMA ([B0GV4RP75S](https://www.amazon.com/dp/B0GV4RP75S)). L1/L2/L5 coverage. This receiver uses L1 only |
| Coax | Boobrie BMR200, SMA male to SMA female, 32.8 ft ([B0F993R55F](https://www.amazon.com/dp/B0F993R55F)). Cable delay 40 ns |

A second DS3231 is on hand and stays in the box. Its I2C address is fixed at `0x68` (datasheet slave address `1101000`). The `A0`–`A2` pads on the module change only the EEPROM address, not the clock. Two of them on the same bus will answer at once. Averaging two free-running chips would not move the system clock anyway. Chrony uses one reference at a time, and the GPS pulse is already far tighter than a ±2 ppm RTC.

After the module is wired and known good, wrap it in non-conductive foam. The DS3231 already temperature-compensates its own crystal. The foam is there to slow the air temperature around that crystal. Do not use conductive foam, and do not wrap the Pi or the GPS board.

## How time moves

```text
satellites
    |
    v
NEO-M9N ---- UART, 38400 8N1 ----> gpsd ----> chrony ----> system clock ----> NTP clients
    |                                 (which second)
    +---- PPS, GPIO 4 ---------------> chrony
                                          |
                                          +---- writes the DS3231 while locked
                                          |
DS3231 -- I2C --> kernel RTC -------------+  (boot time, and holdover across power loss)
```

Chrony picks a source in this order:

1. **PPS**, while the receiver has a fix and the pulse is present. The server is stratum 1. The serial time is only used to number the second. It is not allowed to steer the clock.
2. **Pool NTP**, when the receiver has no fix but the network is up.
3. **Local clock**, when the pulse and the pool are both gone. Chrony keeps serving time from its drift estimate at stratum 10. The DS3231 does not steer the running clock. Its registers resolve to one second, and its square-wave output is not aligned to UTC.

On the next boot the kernel reads the DS3231, then chrony takes over again.

## Wiring, short version

Power the Pi off before connecting anything. Full steps, checks, and the software configuration are in [SETUP.md](SETUP.md).

The GPS board is labeled in silk, not with the schematic designators `J1` and `JP15`. The labels sit next to through-holes. The GPS leads are male-to-female jumper wires. Solder the male pin of each wire into the matching hole, and push the female end onto the Pi. Two rows, top to bottom:

- Left: `PPS`, `RST`, `SAFE`, `INT`, `GND`, `3V3`, `SDA`, `SCL`
- Right: `GND`, `5V`, `3V3`, `CS`, `RX/SDI`, `TX/SDO`, `SCK`

| From | Wire | To Raspberry Pi 3 |
| --- | --- | --- |
| GPS right side, `5V` | red | pin 2, 5 V |
| GPS right side, `GND` | green | pin 9, GND |
| GPS right side, `TX/SDO` | purple | pin 10, GPIO 15, RXD |
| GPS right side, `RX/SDI` | blue | pin 8, GPIO 14, TXD |
| GPS left side, `PPS` | grey | pin 7, GPIO 4 |
| DS3231 `VCC` | black | pin 1, 3.3 V |
| DS3231 `GND` | green | pin 6, GND |
| DS3231 `SDA` | blue | pin 3, GPIO 2 |
| DS3231 `SCL` | purple | pin 5, GPIO 3 |

The clock module already has a male pin header on its left edge. Top to bottom the silk reads `32K`, `SQW`, `SCL`, `SDA`, `VCC`, `GND`. All six get female-to-female jumpers, 8 inches, the same length as the GPS leads. White is `32K` and grey is `SQW`. Those two stay on the module only. Do not plug the free ends into the Pi. `SQW` is not aligned to UTC and must not meet the GPS pulse. Green, blue, purple, and grey are each used on both boards, so follow the board end of the wire, not the color alone.

Leave the GPS `3V3` pins, `SDA`, `SCL`, `CS`, `SCK`, `RST`, `SAFE`, and `INT` open. Do not use the GPS USB-C port or the Qwiic connectors. The black DS3231 wire is power and goes to 3.3 V, not to 5 V. Leave the second DS3231 unconnected.

## What the hardware docs confirmed

The PDFs in [hardware-docs/](hardware-docs/) were checked against this plan. Nothing in them overturns it. A few details are easy to get wrong from the product pages alone:

- `SparkFun_GPS_NEO_M9N_SMA_scgematic.pdf` (SparkFun rev 1.0). The module runs at 3.3 V. The silkscreen `5V` pin and USB VBUS share one net, and an on-board regulator makes 3.3 V from that. Power comes from the Pi's 5 V pin only. Both `3V3` pins are that regulator output, so they stay open. The sheet calls the headers `J1` and `JP15`; those names are not printed on the board. `D_SEL` is pulled up, which selects UART plus I2C. Closing the SPI jumper grounds `D_SEL` and turns the UART pins into SPI. The 7-bit I2C address printed on the sheet is `0x42`.
- `NEO-M9N-00B_DataSheet_UBX-19014285.pdf`. UART default is 38400 baud, 8 data bits, no parity, 1 stop bit, NMEA out. `TXD` is the module output and `RXD` is the module input. All module I/O is referenced to VCC, which this board sets to 3.3 V, so the pulse and the serial lines can go straight to the Pi. The I2C port is Fast-mode only and does not claim Standard-mode 100 kHz compatibility. That is another reason to leave it off the Pi's I2C bus, which runs at 100 kHz for the RTC. The receiver is an L1 standard-precision part. The schematic's note about an L1/L2 antenna is broader than this module.
- `ds3231-maxim-datasheet.pdf`. Supply is 2.3 V to 5.5 V, typical 3.3 V. Accuracy is ±2 ppm from 0 °C to +40 °C. Slave address is `1101000`. The datasheet is the chip. The module adds an AT24C32 EEPROM, which shows up near `0x57` and is not used.
- `RP-008340-DS-1-raspberry-pi-3-b-reduced-schematics.pdf`. Header pins 2 and 4 are the 5 V input rail. The 3.3 V rail feeds the GPIO bank. GPIO 2 and GPIO 3 are SDA1 and SCL1 with pull-ups to 3.3 V. GPIO 14 and GPIO 15 are the UART. GPIO 4 is free and is the PPS input. A 5 V pull-up on SDA or SCL, which is what these RTC modules do when powered from 5 V, is outside that GPIO bank.

## Software

Raspberry Pi OS Lite, chrony, and gpsd. No Ansible, no linuxptp, and no second time daemon. systemd-timesyncd and fake-hwclock are turned off so they cannot fight chrony or overwrite the DS3231.

[SETUP.md](SETUP.md) is the procedure that got gpsd and chrony online. Section 10 of that file is the receiver pass, and section 11 is the kernel attempt for the PPS interrupt. Neither has been run on this board. The monitoring tools, helper scripts, and temperature compensation in this section are still the plan. Debian’s chrony package on this Pi already loads leap seconds with `leapseclist /usr/share/zoneinfo/leap-seconds.list`. Do not add `leapsectz right/UTC`.

### Receiver settings

`ubxtool` (from `gpsd-clients`) talks to the NEO-M9N through the running gpsd. This module is protocol 32.01. [scripts/ubx-receiver-setup.py](scripts/ubx-receiver-setup.py) runs the writes with `-P 32.01` and prints only the checks. The steps are in [SETUP.md](SETUP.md) section 10:

- Stationary dynamic model (`CFG-NAVSPG-DYNMODEL` set to 2). The NEO-M9N integration manual calls that the model for a timing antenna that does not move. The factory model is portable. time-pi does not set this item. On the ZED-F9T it surveys the antenna into TIME mode instead, and this SPG firmware has no such mode.
- Antenna cable delay (`CFG-TP-ANT_CABLEDELAY` set to 40). That is 32.8 ft of BMR200, using the LMR-200 time delay of 1.22 ns/ft. The SPG 4.04 default is 50 ns. The helix listing publishes no LNA group delay, so none is added. The PPS line in chrony gets no matching offset. time-pi’s 82 ns example is 20 m of H155 on a ZED-F9T.
- The UART stays at 38400. That rate is working. A move to 115200 is a separate step in [SETUP.md](SETUP.md): store the new rate in battery-backed RAM and flash while the live port stays at 38400, point gpsd at 115200, then reboot so the module and the serial port come up together. `ubxtool -S` followed by `SAVE` is not that step.

The TIME-mode block in the time-pi README (`CFG-TMODE-*` with `-P 29.20`) stays out. Those keys are the ZED-F9T survey. A wrong fixed position produces wrong time, and this receiver will not take the setting.

### PPS scheduling

time-pi's playbook does not set an interrupt priority for the PPS line or for the DS3231. [SETUP.md](SETUP.md) section 11 tries two runtime changes first: pin the PPS interrupt to CPU 3, and hold the ARM clock with the performance governor. Boot files change only if a trial reduced the PPS jitter. The permanent forms, from Geerling's TrueTime Pi post, are `isolcpus=3` plus that pin reapplied at boot, and `force_turbo=1`. None of this has been applied. The Pi 5 fan, the crystal wrap, and the Pi 5 RTC-battery charge line stay out. The DS3231 square-wave pin is not connected, so there is no RTC interrupt to raise.

### Monitoring

Two tools from the time-pi work, installed on their own rather than through that repo's playbook:

- [chronytop](https://github.com/geerlingguy/chronytop) is Jeff Geerling's terminal UI for chrony. It shows sources, tracking, and server stats.
- [time-status](https://github.com/geerlingguy/time-pi/tree/master/time-status) is the Time Pi status page. Upstream, that page also graphs a NIC hardware clock (`ts2phc` / `phc2sys`). This Pi has no such clock, so the page will be installed for GNSS lock, satellites, and chrony, and the NIC panels will be dropped or left empty when it is actually stood up.

### Helper scripts

[gpsd-and-chrony-helpers](https://github.com/RudeDude/gpsd-and-chrony-helpers) is installed alongside those. The scripts used here:

- `aid-ini.py` and `aid-cache.py` send a position and time hint, and save or restore u-blox aiding data, through gpsd.
- `chrony-gps.py` reads chrony logs and suggests a `refclock` `offset` and `delay`. It does not edit the config.
- `chrony-temp.py` fits a chrony `tempcomp` line from the system-clock rate and a temperature sensor.
- `holdover-estimate.py` estimates how far the clock drifts after GPS and NTP both stop.

### Temperature compensation

Chrony's `tempcomp` directive corrects the system oscillator from a temperature sensor on the Pi. The coefficients will come from `chrony-temp.py`, not from a guess.

The DS3231 becomes the kernel RTC (`/dev/rtc`). `tempcomp` will be added only if the Pi's own clock is still present, and is still the oscillator chrony should correct, after that overlay is loaded. The DS3231 is not compensated by this line. It has its own TCXO, plus the foam wrap above.
