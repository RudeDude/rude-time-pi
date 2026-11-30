# Setup

Build the time server described in [README.md](README.md). Do the board sections with the Pi unplugged. Do the software section after it boots.

The wiring, gpsd, and chrony steps below are what is running. PPS and NMEA have been tested. The GPS wires are pushed into the through-holes and make contact, but those five pins are not soldered yet. Do that with the Pi unplugged. Section 10 is the receiver pass. Run `scripts/ubx-receiver-setup.py` there; a raw `ubxtool` transcript is too noisy to check by eye, and that script has not been confirmed on this Pi yet. Section 11 is the jitter trial for the PPS interrupt. It starts with changes that last only until the next reboot, and it has not been applied. Still not written here: the foam wrap, chronytop, the time-status page, the helper scripts, and chrony `tempcomp` if the Pi's own clock is still in use after the DS3231 is installed.

The PDFs behind the pin and voltage choices are in [hardware-docs/](hardware-docs/). Where a board is silkscreened, trust the printed name if it disagrees with a counted pin.

## Parts for this build

- Raspberry Pi 3 Model B v1.2, already running Raspberry Pi OS Lite (64-bit), powered by its micro-USB socket.
- SparkFun NEO-M9N SMA breakout, GPS-17285.
- One DS3231 module (the common board with the AT24C32 EEPROM and a coin-cell holder) and a CR2032.
- Slinkdsco active quadrifilar helix, SMA, [B0GV4RP75S](https://www.amazon.com/dp/B0GV4RP75S). The listing covers GPS L1/L2/L5, GLONASS G1/G2, BDS B1/B2a/B2b/B3i, and Galileo E1/E5a/E5b, with a built-in LNA. This NEO-M9N receives the L1 band only. The listing does not publish LNA voltage, current, gain, or group delay.
- Boobrie BMR200 coax, SMA male to SMA female, 32.8 ft (10 m), 50 ohm, [B0F993R55F](https://www.amazon.com/dp/B0F993R55F). The listing calls it an LMR-200 equivalent and does not print a velocity factor. The delay used below is the Times Microwave LMR-200 figure.
- Male-to-female jumper wires, 8 inches, for the GPS. Solder the male end into the through-hole and plug the female end onto the Pi. Colors: red `5V`, green `GND`, blue `RX/SDI`, purple `TX/SDO`, grey `PPS`. Twist the grey PPS wire with the GPS green ground wire for the run to the Pi.
- Female-to-female jumper wires, 8 inches, for the DS3231. The module already has male pins. Colors: white `32K`, grey `SQW`, purple `SCL`, blue `SDA`, black `VCC`, green `GND`. The white and grey wires stay attached to the module and are not plugged into the Pi. Green, blue, purple, and grey are also used on the GPS, so match each wire by which board it leaves, not by color alone. The GPS grey wire is the pulse. The RTC grey wire is `SQW` and must not land on a Pi pin.

Leave the second DS3231 unwired.

## Wiring diagrams

The pictures match the wires below. A color is not enough on its own: green, blue, purple, and grey are each used on both boards. The drawing files are `docs/wiring-gps.svg`, `docs/wiring-ds3231.svg`, and `docs/wiring-pi.svg`.

![GPS jumper wiring. Grey PPS to Pi pin 7, green ground to pin 9, red 5V to pin 2, blue RX/SDI to pin 8, purple TX/SDO to pin 10.](docs/wiring-gps.png)

![DS3231 jumper wiring. White 32K and grey SQW stay unplugged. Purple SCL to pin 5, blue SDA to pin 3, black VCC to pin 1, green ground to pin 6.](docs/wiring-ds3231.png)

![Pi 3 header. Pin 1 is the square pad nearest the SD card. The female ends land on pins 1, 2, 3, 5, 6, 7, 8, 9, and 10. Pin 4 is empty.](docs/wiring-pi.png)

## 1. DS3231 module

The Maxim datasheet is the chip. This module adds the EEPROM, the coin cell, a male pin header, and pull-up resistors from SDA and SCL to whatever you connect to `VCC`.

The header is already fitted on the left edge. Top to bottom the silk reads `32K`, `SQW`, `SCL`, `SDA`, `VCC`, `GND`. Use female-to-female jumpers. Do not solder these wires.

| Silk, top to bottom | Wire | Pi pin |
| --- | --- | --- |
| `32K` | white | No Pi pin. Leave the free end unconnected |
| `SQW` | grey | No Pi pin. Leave the free end unconnected. This 1 Hz square wave is not aligned to UTC, and it must not meet the GPS pulse |
| `SCL` | purple | pin 5, GPIO 3 |
| `SDA` | blue | pin 3, GPIO 2 |
| `VCC` | black | pin 1, 3.3 V |
| `GND` | green | pin 6, GND |

1. Fit the CR2032 with the positive face up. Without it the clock dies when the Pi loses power, which removes the holdover this board is here for.
2. Power this module from the Pi's 3.3 V pin, not from 5 V. The black wire is `VCC`. The green wire is `GND`. The chip accepts 2.3 V to 5.5 V, but its high level tracks `VCC`. At 5 V the on-board pull-ups put about 5 V on the Pi's I2C pins. The Pi 3 GPIO bank is 3.3 V.
3. Do not bridge `A0`, `A1`, or `A2`. Those pads move the EEPROM (normally `0x57`), not the RTC. The RTC address is fixed at `1101000`, which is `0x68`.
4. After the module is wired and `i2cdetect` shows it, wrap the module in non-conductive foam. Leave the Pi and the GPS board unwrapped. That wrap is for temperature stability and is easy to redo, so it can wait until the clock is known to answer on I2C.

## 2. SparkFun NEO-M9N

Schematic: `hardware-docs/SparkFun_GPS_NEO_M9N_SMA_scgematic.pdf`, rev 1.0. Module datasheet: `hardware-docs/NEO-M9N-00B_DataSheet_UBX-19014285.pdf`.

The schematic calls the headers `J1` and `JP15`. Those designators are not on the board. Match the silk. The labels are plated through-holes, not a connector that is already on the board. Solder the male pin of a male-to-female jumper into each hole that is used. The female end of that wire goes on the Pi. There are two rows.

Left side, top to bottom: `PPS`, `RST`, `SAFE`, `INT`, `GND`, `3V3`, `SDA`, `SCL`.

Right side, top to bottom: `GND`, `5V`, `3V3`, `CS`, `RX/SDI`, `TX/SDO`, `SCK`.

| Silk | Side | Wire | Use |
| --- | --- | --- | --- |
| `5V` | right, second from the top | red | Wire to the Pi. Do not feed this pin more than 6 V |
| `GND` | right, top | green | Wire to the Pi. The left-side `GND` is the same net |
| `TX/SDO` | right | purple | Wire to the Pi's RXD. This pin is an output from the GPS |
| `RX/SDI` | right | blue | Wire to the Pi's TXD. This pin is an input to the GPS |
| `PPS` | left, top | grey | Wire to the Pi. 3.3 V time pulse, default 1 Hz |
| `3V3` | both sides | none | Leave open. Regulator output |
| `SDA`, `SCL` | left, bottom two | none | Leave open |
| `CS`, `SCK` | right | none | Leave open |
| `RST`, `SAFE`, `INT` | left | none | Leave open |

The schematic names `TXO` and `RXI` are the silk names `TX/SDO` and `RX/SDI`. `SDA` and `SCL` are the I2C pair on the left. `CS` and `SCK` are the SPI names on the right. None of those four are used.

### Before it is wired

1. Solder the male pin of each GPS jumper into its through-hole, on the back of the board: red into `5V`, green into the right-side `GND`, purple into `TX/SDO`, blue into `RX/SDI`, and grey into `PPS`. The female ends stay free for the Pi. Do not solder the other holes. A friction fit in those five holes is enough to bring the link up, which is how this board was first tested. Solder them before treating the connection as permanent. Unplug the Pi first.
2. Look at the back of the board. Leave the SPI jumper **open**. Closing it grounds `D_SEL` and replaces UART and I2C with SPI, and the serial link in this build stops working. Factory state is open, with `D_SEL` pulled up to 3.3 V.
3. Leave the I2C pull-up jumper and the LED jumpers in their factory state. The power LED and the PPS LED are the quick health check.
4. Do not plug in USB-C. USB VBUS and the right-side `5V` pin are the same net. Using both lets two supplies fight.
5. Do not plug in a Qwiic cable. Those connectors are 3.3 V, ground, SDA, and SCL. They have no pulse, and this build does not talk to the receiver over I2C. The module's I2C port is Fast-mode only (the datasheet says Standard-mode 100 kHz is not supported), and the Pi's I2C bus stays at 100 kHz for the DS3231. The printed 7-bit address is `0x42`, which would not collide with `0x68`, but gpsd on the Pi wants a serial port.
6. Connect the antenna through the BMR200 cable before the first power-up. The end with the center pin (SMA male) screws into the SparkFun jack. The end with the socket (SMA female) screws onto the antenna. If the antenna’s connector also has a socket, this cable will not mate. Put the helix upright where it can see sky. It does not need a ground plane. A first fix from a cold start is on the order of 24 to 29 seconds outdoors, and can be much longer indoors or with a blocked view. The PPS LED blinks only after the receiver has a time solution. The small cell on the board is a hot-start backup for the receiver, not the holdover clock. The hookup guide says a full charge of that cell takes about 48 hours of powered operation.

The SMA center pin is the antenna supply. On this board the module runs at 3.3 V, and the datasheet sets `VCC_RF` at `VCC − 0.1` V with an operating current of 50 mA. That is about 3.2 V. The absolute-maximum current of 200 mA is the damage line, not the budget. The Slinkdsco page never states what the LNA wants. An antenna that needs 5 V, or more than 50 mA, will not run from this bias, and no `ubxtool` key changes that voltage. The helix also covers L2 and L5. This module has no receiver for those bands, so they stay unused.

## 3. Raspberry Pi 3, wiring

Schematic: `hardware-docs/RP-008340-DS-1-raspberry-pi-3-b-reduced-schematics.pdf`. Pin 1 is the pin with the square solder pad, at the header end nearest the SD card.

Unplug the Pi. Connect only these nine wires.

| Signal | Board pin | Pi physical pin | Pi function |
| --- | --- | --- | --- |
| RTC power | black, DS3231 `VCC` | 1 | 3.3 V |
| RTC ground | green, DS3231 `GND` | 6 | GND |
| RTC data | blue, DS3231 `SDA` | 3 | GPIO 2, SDA1 |
| RTC clock | purple, DS3231 `SCL` | 5 | GPIO 3, SCL1 |
| GPS power | red, GPS right side `5V` | 2 | 5 V |
| GPS ground | green, GPS right side `GND` | 9 | GND |
| GPS transmit | purple, GPS right side `TX/SDO` | 10 | GPIO 15, RXD |
| GPS receive | blue, GPS right side `RX/SDI` | 8 | GPIO 14, TXD |
| GPS pulse | grey, GPS left side `PPS` | 7 | GPIO 4 |

TX and RX cross. The purple wire is the GPS talking. Its female end goes on the Pi's receive pin. The blue wire is the GPS listening. Its female end goes on the Pi's transmit pin.

```text
Pi header, pin 1 nearest the SD card

            outer row                         inner row
  3.3 V   1  * black, RTC VCC      *  2   5 V     red, GPS 5V
  SDA     3  * blue, RTC SDA       *  4   5 V
  SCL     5  * purple, RTC SCL     *  6   GND     green, RTC GND
  GPIO 4  7  * grey, GPS PPS       *  8   GPIO 14 blue, GPS RX/SDI
  GND     9  * green, GPS GND      * 10   GPIO 15 purple, GPS TX/SDO
```

Check this list before you apply power:

- Neither GPS `3V3` pin is connected to the Pi.
- GPS `SDA`, `SCL`, `CS`, and `SCK` are not connected.
- GPS `RST`, `SAFE`, and `INT` are not connected.
- GPS USB-C is empty.
- The black DS3231 wire is on pin 1 (3.3 V), not on pin 2 or pin 4.
- The white `32K` wire and the grey `SQW` wire are on the module only. Neither free end is on a Pi pin. The grey wire on Pi pin 7 is the GPS pulse, not `SQW`.
- The RTC blue and purple wires are on pins 3 and 5. The GPS blue and purple wires are on pins 8 and 10.
- Nothing is plugged into pins 27 or 28. Those are the HAT ID EEPROM pins.
- The antenna is on the SMA jack.

Then power the Pi from its micro-USB port as usual. The red LED on the GPS board should light. The PPS LED stays dark until there is a fix.

## 4. Pi boot configuration

Current Raspberry Pi OS keeps boot files in `/boot/firmware/`. If that directory does not exist, the same files are in `/boot/`.

On a Pi 3 the Bluetooth modem owns the real UART, and the mini-UART presented on pins 8 and 10 changes its baud rate when the core clock changes. Disable Bluetooth so pins 8 and 10 get the PL011 UART (`/dev/ttyAMA0`). The GPS datasheet allows only about ±2.5% baud error on receive. The mini-UART is a poor fit.

1. Run `sudo raspi-config`.
2. Open **Interface Options**, then **Serial Port**.
3. Answer **No** to a login shell on the serial port.
4. Answer **Yes** to enabling the serial hardware.
5. Finish and do not reboot yet if it offers to.

Edit the boot config:

```bash
sudo nano /boot/firmware/config.txt
```

Leave any existing `decode_MPG2` and `decode_WVC1` lines as they are. At the end of the file, add:

```text
dtparam=i2c_arm=on
dtoverlay=i2c-rtc,ds3231

enable_uart=1
dtoverlay=disable-bt

dtoverlay=pps-gpio,gpiopin=4
```

Confirm the serial console is gone. `cmdline.txt` must remain a single line.

```bash
grep console=serial /boot/firmware/cmdline.txt
```

If that prints `console=serial0,115200` or `console=ttyAMA0,115200`, delete that one token and save. Do not break the line into two lines.

Reboot:

```bash
sudo reboot
```

## 5. Packages

systemd-timesyncd is the default clock sync on Raspberry Pi OS. fake-hwclock restores a file timestamp at boot and can step on the DS3231. Remove both from the time path, then install gpsd, chrony, and the test tools.

```bash
sudo apt update
sudo apt install -y gpsd gpsd-clients chrony pps-tools i2c-tools
sudo apt remove -y fake-hwclock
sudo systemctl disable --now systemd-timesyncd
sudo systemctl disable --now hciuart
sudo systemctl disable --now bluetooth
```

Ignore "unit not found" for `hciuart` or `bluetooth`. Some Lite images do not ship those units. `disable-bt` in `config.txt` is the part that frees the UART.

## 6. Check the hardware before configuring chrony

### Real-time clock

```bash
sudo i2cdetect -y 1
```

Expect `UU` at address `0x68`. That means the kernel owns the DS3231. Expect `57` at `0x57`, which is the EEPROM. Ignore it.

```bash
timedatectl
sudo hwclock --verbose
```

`timedatectl` should list an RTC. The time will be wrong until the GPS or the network has set the system clock and chrony has copied it back. That copy happens in the chrony section below.

If `0x68` shows `68` instead of `UU`, the overlay did not bind. Check `dmesg | grep -i rtc` and the `dtoverlay=i2c-rtc,ds3231` line.

### UART

```bash
ls -l /dev/serial0 /dev/ttyAMA0
```

`/dev/serial0` should point at `ttyAMA0`. If it points at `ttyS0`, `disable-bt` did not take effect. Stop here and fix that before continuing. The mini-UART will corrupt the GPS stream.

With the antenna able to see sky:

```bash
sudo stty -F /dev/ttyAMA0 38400 raw -echo
sudo timeout 5 cat /dev/ttyAMA0
```

You want readable NMEA sentences, for example lines starting with `$GNGGA` or `$GNRMC`. The receiver defaults to 38400 baud, 8N1, NMEA only, and that is the rate the rest of this procedure uses. A fix is not required for some of those sentences, but a position fix is required before the PPS LED blinks.

Garbage characters mean the baud rate or the TX/RX wiring is wrong. Silence means TX/RX is swapped, the ground is missing, or the SPI jumper got closed.

### Pulse

Once the PPS LED on the GPS board is blinking:

```bash
sudo ppstest /dev/pps0
```

A working pulse prints a new line about once a second, with a sequence number that increases. `connection timed out` means GPIO 4 is not seeing the edge. Check the wire on the left-side `PPS` pin and `dtoverlay=pps-gpio,gpiopin=4`.

No blink from the PPS LED means no satellite time yet. Move the antenna. Do not continue to chrony until both NMEA and `ppstest` work. Chrony cannot invent a fix.

## 7. gpsd

gpsd reads the serial port and hands the time of the sentence to chrony. It does not open `/dev/pps0`. Chrony timestamps that pulse itself.

Edit `/etc/default/gpsd`:

```bash
sudo nano /etc/default/gpsd
```

Set it to:

```text
START_DAEMON="true"
DEVICES="/dev/ttyAMA0"
GPSD_OPTIONS="-n"
USBAUTO="false"
```

`-n` makes gpsd open the receiver at startup instead of waiting for a client. `USBAUTO="false"` keeps it off the empty USB port.

Debian and Raspberry Pi OS also ship a socket unit that starts gpsd only when something connects, and that path drops `-n`. Turn the socket off and run the service directly. Chrony has to be up first so its socket exists when gpsd starts.

```bash
sudo mkdir -p /etc/systemd/system/gpsd.service.d
sudo tee /etc/systemd/system/gpsd.service.d/after-chrony.conf >/dev/null <<'EOF'
[Unit]
After=chrony.service
Wants=chrony.service
EOF

sudo systemctl daemon-reload
sudo systemctl disable --now gpsd.socket
sudo systemctl enable --now gpsd.service
```

Check it:

```bash
cgps -s
```

You want a 3D fix, a mode of 3, and NMEA or u-blox sentences updating. `cgps` talks to gpsd, so this also proves the daemon is running. Leave it with Ctrl-C.

If `cgps` is silent while `cat /dev/ttyAMA0` showed NMEA, gpsd is not opening the port. Check `systemctl status gpsd` and `/etc/default/gpsd`.

## 8. chrony

Chrony is the only time daemon. It prefers the GPS pulse, falls back to the Debian NTP pool, and keeps serving time from the local oscillator when both are gone.

Raspberry Pi OS puts the config in `/etc/chrony/chrony.conf`. Edit it. Do not delete the whole file. Apply these changes:

1. Comment out `sourcedir /run/chrony-dhcp` if it is present. DHCP can inject an NTP server that chrony will follow instead of the GPS. This is the same class of problem called out in the time-pi notes.
2. Leave one `pool` line so the network is the fallback. The default is fine:

   ```text
   pool 2.debian.pool.ntp.org iburst maxsources 4
   ```

3. Add the two reference clocks and the holdover line. `NMEA` is `noselect` on purpose. It numbers the PPS second and must not discipline the clock. `prefer` keeps the pool from beating a locked pulse.

   ```text
   refclock SOCK /run/chrony.ttyAMA0.sock refid NMEA noselect precision 1e-1 offset 0
   refclock PPS /dev/pps0 refid PPS lock NMEA poll 3 precision 1e-7 prefer

   # Used only when the pulse and the pool are both unreachable.
   local stratum 10
   ```

   Leave both lines like that. On this receiver the NMEA `offset` is 0. The sentence time already falls in the same second as the pulse, which is what `lock NMEA` needs, and the running server behaves best that way. Do not put a guessed serial lag such as 0.125 on that line. The PPS line has no `offset` either. Section 10 advances the pulse inside the receiver by the 40 ns cable delay, and a second copy here would apply that delay twice. The helix type does not add a chrony option. L2 and L5 on the antenna are invisible to this module.

4. Keep, or add, these lines. `rtcsync` copies the system clock into the DS3231 about every 11 minutes, which is how the battery clock tracks GPS time:

   ```text
   driftfile /var/lib/chrony/chrony.drift
   makestep 1.0 3
   rtcsync
   ```

   Leave the package’s leap-second line in place:

   ```text
   leapseclist /usr/share/zoneinfo/leap-seconds.list
   ```

   Do not add `leapsectz right/UTC`. On this Debian install that file is already how chrony learns leap seconds, and the timezone directive is the other way to do the same job.

5. If other machines on your LAN should use this Pi, add their subnet. Do not open UDP port 123 to the internet unless you intend to run a public server.

   ```text
   allow 192.168.1.0/24
   ```

Restart, in order:

```bash
sudo systemctl restart chrony
sudo systemctl restart gpsd
```

Wait a few minutes with the PPS LED blinking, then:

```bash
chronyc sources -v
chronyc tracking
```

What you want in `sources`:

- `PPS` with a `*` in front of it once chrony has accepted the pulse. That is the selected source. Reach should climb toward `377`.
- `NMEA` with a `?` or similar, not a `*`. It is information for the pulse, not a selected clock.
- One or more pool servers with a `+` or `-`. They are backups.

`tracking` should show a reference ID of `PPS` and a system time offset that settles well under a millisecond. The stratum of this server, as seen by a client, is 1 while PPS is selected.

Then confirm the RTC was set from that clock:

```bash
sudo hwclock --verbose
timedatectl
```

The RTC time and the system time should agree within about a second. `rtcsync` keeps them that way afterward. You can force one copy with `sudo hwclock --systohc` if you do not want to wait.

### If PPS never becomes the selected source

- `chronyc sources` has no `PPS` line: `/dev/pps0` is missing, or chrony could not open it. Recheck `ppstest` and the `refclock PPS` line.
- `NMEA` is missing and PPS stays unusable: gpsd did not connect to `/run/chrony.ttyAMA0.sock`. Confirm the device in `/etc/default/gpsd` is `/dev/ttyAMA0` (the socket name is the basename of that path), that `gpsd.socket` is disabled, and that `gpsd.service` starts after `chrony.service`. Then restart chrony, then gpsd.
- Pool servers are selected (`*`) while the PPS LED is blinking: the pulse is not locked to a valid NMEA second yet, or `prefer` was left off the PPS line. Give it a few minutes after a fresh fix. The receiver needs a real fix, not just power.
- `NMEA` is selected: remove any missing `noselect` on that `refclock` line and restart chrony.

## 9. What the three operating cases look like

| Situation | What chrony selects | What a client sees |
| --- | --- | --- |
| PPS LED blinking, NMEA valid | `PPS` | Stratum 1 |
| No fix, network up | a pool server | Stratum 2 or 3 |
| No fix, network down, Pi stays up | `local` | Stratum 10, drifting with the Pi's oscillator and the saved drift file |
| Power was off | kernel reads the DS3231 at boot, then the rows above apply | Time is only as fresh as the last `rtcsync` before power-off, plus about ±2 ppm afterward |

The DS3231 is the clock for the third case's next boot, and for any boot that happens with no network and no sky. It is not in the steering loop while the Pi is running. That is a limit of this part, not a configuration miss. Its time registers step in whole seconds, and nothing in this build disciplines its crystal.

## 10. Receiver settings

Do this after section 8 is healthy. gpsd has to be running and holding `/dev/ttyAMA0`, because `ubxtool` (from `gpsd-clients`) sends UBX through gpsd. It does not open the serial port itself.

`ubxtool` prints every frame gpsd is carrying, so the pass is [scripts/ubx-receiver-setup.py](scripts/ubx-receiver-setup.py). From a checkout of this repo on the Pi:

```bash
python3 scripts/ubx-receiver-setup.py
```

The script passes `-P 32.01` itself. It runs `ubxtool -p MON-VER`, then writes the two configuration items, then reads each one back from RAM, battery-backed RAM, and flash. A run is good only when the last line is:

```text
saved: CFG-NAVSPG-DYNMODEL=2 CFG-TP-ANT_CABLEDELAY=40 in ram, bbr, and flash
```

Anything short of that is a failed save. The script prints the ACK or the NAK and the item line it used, and it drops the rest. `python3 scripts/ubx-receiver-setup.py --verbose` keeps the full `ubxtool` transcript on stderr. The parser check, with no receiver attached, is `python3 scripts/ubx-receiver-setup.py --self-test`.

time-pi’s GPS notes cover two receivers. The baud recipe was worked out on a NEO-M9N at protocol 32.01 ([time-pi issue 11](https://github.com/geerlingguy/time-pi/issues/11)), and the playbook’s cable-delay task uses whatever `PROTVER` `MON-VER` reports. The survey-in block further down that README is for a ZED-F9T at protocol 29.20. This SparkFun board is the NEO-M9N case. The script stops before any write unless `MON-VER` reports `PROTVER=32.01` and `MOD=NEO-M9N`. Geerling’s NEO-M9N on the same protocol also reported `FWVER=SPG 4.04`. A different `FWVER` is printed and is not a failure. A different `PROTVER` is a stop.

If the script says the gpsd baud and the receiver baud disagree, `ubxtool` answered `Type of /dev/ttyAMA0 is unknown`. The working pair is a receiver at 38400 and `GPSD_OPTIONS="-n"` with no `-s`. Put that back, restart gpsd, and run the script again. A later baud change is a separate section and is not part of this pass.

### Stationary mode

The antenna does not move. The NEO-M9N integration manual (UBX-19014286) lists the stationary platform for a timing application: velocity is held at 0 m/s. The factory model is portable, value 0. Value 2 is stationary. time-pi does not set this. Its ZED-F9T path is TIME mode, which SPG 4.04 does not implement.

The script writes `CFG-NAVSPG-DYNMODEL,2` with `-z` and no layer argument. That is the gpsd form that stores the item in RAM, battery-backed RAM, and flash together. It then reads layers 0, 1, and 2, and each one has to come back `val 2`. A NAK on a layer after the write means that copy was not stored. A NAK on the write itself means the receiver refused the item. Leave the model alone in that case and do not keep retrying by hand.

Leave the time-pulse rate, polarity, and enable bits as they are. The factory pulse is 1 Hz on a rising edge, aligned to UTC, which is what chrony’s PPS source expects. The script does not touch those items.

### Antenna cable delay

`CFG-TP-ANT_CABLEDELAY` is in the M9 SPG 4.04 interface description (UBX-21022436), in nanoseconds. The same table lists the factory value as 50. A positive value advances the pulse by the delay in the coax. This build’s cable is the Boobrie BMR200 assembly, SMA male to SMA female, listed as 32.8 ft. The listing calls the cable an LMR-200 equivalent and does not print a velocity factor. Times Microwave’s LMR-200 sheet gives a velocity of propagation of 83% and a time delay of 1.22 ns/ft (4.02 ns/m):

32.8 ft × 1.22 ns/ft = 40.016 ns

The same length is 9.997 m, and the metric figure on that sheet is 4.02 ns/m, which gives 40.2 ns. The register is an integer, so the value to write is 40. The two SMA connectors add well under a nanosecond and are left out. The Slinkdsco listing publishes no LNA group delay, so none is added on top of 40. time-pi’s worked example is 82 ns, about 20 m of H155, and the playbook only writes the key when `gnss_cable_delay_ns` is set. Do not copy 82.

For a different cable, nanoseconds are length in meters × 3.336 ÷ velocity factor:

| Cable | Velocity factor | ns per meter |
| --- | --- | --- |
| RG-174, RG-58 | 0.66 | 5.05 |
| LMR-195 | 0.80 | 4.17 |
| Belden H155 | 0.81 | 4.12 |
| LMR-200, BMR200 as used here | 0.83 | 4.02 |
| LMR-240 | 0.84 | 3.97 |
| LMR-400 | 0.85 | 3.92 |

At GPS L1 the same LMR-200 sheet is 42.4 dB per 100 m at 1500 MHz, so this 10 m run drops a bit over 4 dB. That is a normal loss for an active antenna. The NEO-M9N operating table also caps external gain at the RF input at 30 dB. The cable accounts for about 4 dB of that budget. The helix LNA gain is not on the listing, so the remaining headroom is unknown. A fix that is strong outdoors and still will not lock, or a C/N0 that sits pinned at the top of the scale, is the sign to look at that gain. There is no `ubxtool` key for it.

This Pi timestamps the pulse in software, and that path is microseconds (see the README). Forty nanoseconds will not show up in `chronyc sourcestats`. The value is still the right one to store, and the PPS `refclock` line stays without an `offset` so the 40 ns is applied once.

The script writes `CFG-TP-ANT_CABLEDELAY,40` the same way it writes the dynamic model, then requires `val 40` from RAM, battery-backed RAM, and flash. A value of 50 on a read is still the factory default, which means the write did not land. If the write or the flash read is NAK’d, leave the pulse configuration alone. There is no `ts2phc` correction to fall back on. This Pi has no NIC hardware clock.

### Baud rate

Leave the link at 38400. That is the receiver default. Section 6 checks the port at that rate, and section 7 leaves gpsd with `GPSD_OPTIONS="-n"` and no `-s`. That pair is working. The receiver script does not change the rate and does not cold-boot the module. time-pi mentions 115200 for a crowded NMEA stream. That change is not part of this pass.

Do not run `ubxtool -S`, `ubxtool -p SAVE`, or `ubxtool -p COLDBOOT` to change the rate. `-S` switches the live UART while gpsd is still at 38400, so a SAVE sent after it can miss the module. On this module class a SAVE with no `-P 32.01` did not survive reboot, and `ubxtool -c SAVE -f devFlash` is not a valid target.

#### Changing the rate later

This is an isolated step. Do it only when `cgps` shows gaps or checksum errors while `ppstest` stays clean, and finish all four parts before any other command talks to the receiver. The order is the stored baud on the module, then the serial port gpsd will open next, then one reboot so both sides come up together.

1. Store 115200 in battery-backed RAM and flash, and leave the running UART alone. On a VALSET the layer argument is a bitmap: 1 is RAM, 2 is battery-backed RAM, 4 is flash. Bitmap 6 is battery-backed RAM plus flash. RAM is left out, so the port stays at 38400 and `ubxtool` can still read the answer.

   ```bash
   ubxtool -P 32.01 -z CFG-UART1-BAUDRATE,115200,6
   ubxtool -P 32.01 -g CFG-UART1-BAUDRATE,0
   ubxtool -P 32.01 -g CFG-UART1-BAUDRATE,1
   ubxtool -P 32.01 -g CFG-UART1-BAUDRATE,2
   ```

   The set has to ACK `CFG-VALSET`. In the noise, the lines that matter are `item CFG-UART1-BAUDRATE`. RAM (layer 0) must still be 38400. Battery-backed RAM (layer 1) and flash (layer 2) must be 115200. If the set is NAK'd, or flash is not 115200, stop. The live link is still 38400. Do not reboot.

2. Point the next gpsd start at that saved rate. Do not restart gpsd in this step. The running daemon still has the port at 38400, which matches the receiver until the module loses power.

   In `/etc/default/gpsd` change only the options line:

   ```text
   GPSD_OPTIONS="-s 115200 -n"
   ```

   Leave `DEVICES="/dev/ttyAMA0"` and `USBAUTO="false"`.

3. Reboot the Pi. The receiver is powered from the Pi's 5 V pin, so it loads the flash baud as the board comes back, and gpsd opens `/dev/ttyAMA0` at 115200. That is the permanent save and the serial-port change landing together. There is no baud line to add to `config.txt`, and no `/dev/ttyS10` symlink. That name belonged to the TimeHAT serial wiring, not to this GPIO UART.

   ```bash
   sudo reboot
   ```

4. After it is back, confirm both sides. RAM and flash should both show 115200, and `cgps` should still update:

   ```bash
   ubxtool -P 32.01 -g CFG-UART1-BAUDRATE,0
   ubxtool -P 32.01 -g CFG-UART1-BAUDRATE,2
   cgps -s
   ```

   `ubxtool -P 32.01 -p CFG-PRT` is the same fact in the port report: UART1 `baudRate` 115200.

   If `cgps` is silent, the two sides did not meet. Do not send another baud command. When step 1 had already shown flash at 115200, set `GPSD_OPTIONS="-s 115200 -n"` and run `sudo systemctl restart gpsd`. When step 1 never stored 115200, put `GPSD_OPTIONS="-n"` back and restart gpsd.

### Left out on purpose

Do not run the TIME-mode commands from the time-pi README:

```text
ubxtool -P 29.20 -z CFG-TMODE-SVIN_MIN_DUR,86400
ubxtool -P 29.20 -z CFG-TMODE-SVIN_ACC_LIMIT,10000
ubxtool -P 29.20 -z CFG-TMODE-MODE,1
```

and the later fixed-position writes of `CFG-TMODE-ECEF_*` and `CFG-TMODE-MODE,2`. Those are survey-in and fixed TIME mode on a ZED-F9T. Protocol 29.20 is that receiver’s `PROTVER`. A wrong fixed position gives wrong time, and the warning in that README is the reason to leave the block unused here. The script does not send it. Stationary mode above is the setting this module documents for a fixed timing antenna.

chronytop, time-status, the helper scripts, and `tempcomp` are still described in the README and are not steps yet.

**Serving the LAN.** Point other machines at this Pi with `iburst`, and keep at least one other NTP server in their configs so they are not stuck if this Pi is down.

**Drift across a long outage.** Chrony's drift file is the holdover while the Pi stays powered. The DS3231 is the holdover across power loss. Neither one matches the GPS pulse. A longer outage means a larger error, on the order of a tenth of a second per day for the RTC at room temperature (±2 ppm from 0 °C to +40 °C).

## 11. Jitter on the PPS edge

Nothing in this section has been applied. Section 8 has to be healthy first. The number to watch is the `Std Dev` of the `PPS` row in `chronyc sourcestats`. Record a day of that, and of `chronyc tracking`, before changing anything. Geerling's note on this class of tweak is that a change needs 6–12 hours to settle, and that a day is the measurement that means anything. Try one option, then wait a day, then decide.

The timestamp that matters is the GPIO edge on pin 7 (`pps-gpio`, GPIO 4, `/dev/pps0`). Two things spread that timestamp around. The ARM clock steps up and down with load, and the crystal sits next to the SoC, so the time base moves with it. Other interrupts and tasks run on whichever CPU happens to take the pulse, so the handler waits. [time-pi issue 39](https://github.com/geerlingguy/time-pi/issues/39) is the first of those: GPIO pulse latency gets worse while the SoC is free to drop its clocks. The TrueTime Pi writeup, [Rebuilding a 1995 GPS Time Server so I don't get Telstra'd](https://www.jeffgeerling.com/blog/2026/truetime-xl-gps-time-server-restomod/), is the second: pin the PPS interrupt to one CPU, and keep other work off that CPU. The time-pi playbook itself does neither. Its Pi config task sets a Pi 5 PCIe overlay, turns on the UART, and strips the serial console.

The DS3231 is not a third source. The grey SQW lead is not on the Pi, so the kernel is not taking a pulse from the RTC. The chip is read once at boot and written by `rtcsync` about every 11 minutes, over I2C. That bus should stay off the CPU that handles the GPS edge. Leave `chronyd` and `gpsd` on the other CPUs too. Their work is not the edge.

### Options

Each row is one idea. The one-shot column is what to try while the system is up. The boot column is the same idea written down so it is still there after a reboot. Do the one-shot first. Edit a boot file only in [Keep what helped](#keep-what-helped), and only for a trial that actually reduced the PPS `Std Dev`.

| Idea | What moves | One-shot, lost at reboot | Boot form, if the one-shot helped |
| --- | --- | --- | --- |
| Steer the pulse | Which CPU runs the PPS interrupt | Write that interrupt's `smp_affinity_list` to `3` | `isolcpus=3` and `irqaffinity=0-2` on `cmdline.txt`, plus a oneshot that pins the interrupt again |
| Hold the ARM clock | The cpufreq governor, then the firmware clocks | Set the governor to `performance` | `force_turbo=1` in `config.txt` |

`isolcpus=3` is the TrueTime token. It keeps ordinary tasks off CPU 3, which is the fourth core on this four-core Pi. `isolcpus=4` is not a core here. `isolcpus` does not move interrupts. `irqaffinity=0-2` is the extra token, and it is not in that post. It is the default place for every other interrupt, including the I2C controller that serves the DS3231. The pin of the PPS line is what puts the pulse on CPU 3.

`force_turbo=1` is the TrueTime clock lock. On the Pi 5 that holds 2.4 GHz. On this Pi 3 Model B it holds the stock 1.2 GHz, from power-on, including clocks the cpufreq governor does not cover. The governor trial is the part of that idea that does not need a reboot. It only holds the ARM cores at the top of the cpufreq table.

Two other tick settings show up in timing notes and are not in the table. `nohz=off` keeps the scheduler tick so an idle CPU wakes quickly. `nohz_full` removes that tick, and only while a core has a single runnable task. Both require `cmdline.txt` and a reboot, and both at once cancel out. Leave them out of the trial and out of the permanent line.

Leave the Pi 5 pieces of the TrueTime post on the Pi 5. The `fan-control` utility in the time-pi repo, a fixed fan duty, foam under the Pi's crystal, the TrueTime enclosure, `dtparam=rtc_bbat_vchg` for the Pi 5 clock battery, `hwtimestamp` in chrony, and a PREEMPT_RT kernel are not options on this board.

### Try the pulse pin

This does not edit `cmdline.txt` or install a service. Other tasks and other interrupts may still run on CPU 3. That is the point of the trial: find out whether steering the pulse alone changes the jitter, before a core is taken away from the system.

Find the one PPS line and write down its current mask. On this overlay the name is usually `pps@4` under `pinctrl-bcm2835`. Stop if the count is anything but one.

```bash
grep -i pps /proc/interrupts
irq=$(awk 'NR>1 && $NF ~ /pps/ { sub(":","",$1); print $1 }' /proc/interrupts)
echo "irq $irq"
cat /proc/irq/$irq/smp_affinity_list
```

The value printed by `cat` is the mask to restore. Then send the interrupt to CPU 3:

```bash
echo 3 | sudo tee /proc/irq/$irq/smp_affinity_list
```

The columns of `/proc/interrupts` are CPU0, CPU1, CPU2, CPU3. On the PPS line, the CPU3 count should climb by about one per second, and the other three should sit still:

```bash
watch -n 1 grep -i pps /proc/interrupts
```

Leave chrony for a day, then compare the PPS `Std Dev` with the baseline:

```bash
chronyc sourcestats
chronyc tracking
```

On the Pi 5, pinning this interrupt was a visible improvement in the jitter, and still the same kind of clock. If the CPU3 count does not climb, or the Pi becomes sluggish, or the `Std Dev` does not improve, put the old mask back. The usual original value is `0-3`:

```bash
echo 0-3 | sudo tee /proc/irq/$irq/smp_affinity_list
```

A reboot also clears the pin. Leave `dtoverlay=pps-gpio,gpiopin=4` in place, and leave gpsd on `/dev/ttyAMA0` only.

### Try the clock governor

Do this on a later day, with the pulse pin either still in place from a trial that helped or put back if it did not. Read the current governor before changing it:

```bash
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor
```

That string is what to restore. Set all four cores to `performance`:

```bash
echo performance | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor
vcgencmd measure_clock arm
vcgencmd get_throttled
```

`measure_clock arm` should stay at 1200000000, the stock 1.2 GHz. `get_throttled` prints `throttled=0x0` when the ARM clock has not been capped. A set low bit (under-voltage, frequency capped, or currently throttled) means the clock is still moving, and the governor is not doing the job. Put the saved governor back in that case.

The board will run warmer while `performance` is set. After a day, compare the PPS `Std Dev` again. To undo the trial:

```bash
echo ondemand | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor
```

Use the governor you wrote down if it was not `ondemand`. A reboot clears this too. The GPS serial port is the PL011 from section 4, so holding the ARM clock does not move the baud rate.

### Keep what helped

Skip this whole subsection if neither trial moved the PPS `Std Dev`. In that case leave `config.txt` and `cmdline.txt` as they are.

If the governor trial helped, keep a locked clock across boot with `force_turbo=1`. Add no `arm_freq` and no `over_voltage`. On older Pi firmware, `force_turbo=1` combined with `over_voltage` set the warranty bit. With `over_voltage` left unset, this is only the clock lock. At the end of `/boot/firmware/config.txt`, after the lines from section 4:

```text
# Hold the ARM clock. Delete this line to revert.
force_turbo=1
```

Reboot. Check `vcgencmd measure_clock arm` and `vcgencmd get_throttled` again. If a low throttle bit is set, delete the line and reboot. The governor setting from the trial does not survive this reboot. `force_turbo` replaces it. This reboot also clears a one-shot PPS pin. The next part puts that pin back only if its own trial had helped. Give chrony another day before judging the PPS `Std Dev`.

If the pulse-pin trial helped, keep that steering across boot. Two boot tokens do the work the one-shot could not: `isolcpus=3` keeps ordinary tasks off CPU 3, and `irqaffinity=0-2` keeps every other interrupt, including the DS3231's I2C controller, on CPUs 0–2. The PPS pin itself is still a write to `/proc`, and that write is forgotten at reboot, so a oneshot service puts it back after each boot.

`cmdline.txt` is one line. Copy it before editing:

```bash
sudo cp -a /boot/firmware/cmdline.txt /boot/firmware/cmdline.txt.bak
```

Append these two tokens to the end of that same line, with a space before each. Do not insert a newline. Leave `nohz=off` and `nohz_full` off the line.

```text
isolcpus=3 irqaffinity=0-2
```

A damaged `cmdline.txt` can stop the Pi from booting. Put the SD card in another machine, restore `cmdline.txt.bak`, or delete those two tokens and leave the file as one line.

Reboot, then confirm the tokens took effect:

```bash
cat /proc/cmdline
cat /sys/devices/system/cpu/isolated
```

The command line should contain both tokens. `isolated` should print `3`.

Install the pin so it comes back on its own. `RemainAfterExit=yes` is the one addition to the TrueTime unit, so a successful run stays visible as active.

```bash
sudo tee /usr/local/sbin/pin-pps-irq.sh >/dev/null <<'EOF'
#!/bin/sh
irq=$(awk 'NR>1 && $NF ~ /pps/ { sub(":","",$1); print $1 }' /proc/interrupts)
set -- $irq
if [ "$#" -ne 1 ]; then
  echo "expected one pps interrupt, found: ${irq:-none}" >&2
  exit 1
fi
echo 3 > /proc/irq/$1/smp_affinity_list
echo "pps irq $1 -> cpu 3"
EOF
sudo chmod 755 /usr/local/sbin/pin-pps-irq.sh
```

```bash
sudo tee /etc/systemd/system/pin-pps-irq.service >/dev/null <<'EOF'
[Unit]
Description=Pin PPS GPIO IRQ to isolated CPU 3
After=multi-user.target

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/local/sbin/pin-pps-irq.sh

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable --now pin-pps-irq.service
```

If the status is failed and the message is that no PPS interrupt was found, confirm `/dev/pps0` exists and run `sudo systemctl restart pin-pps-irq.service`. `systemctl status pin-pps-irq.service` should include `pps irq <number> -> cpu 3`, and the CPU3 column of the PPS line should be the one that climbs. Give chrony another day.

To drop the permanent pin, disable the service and delete the two tokens from the single line in `cmdline.txt`, then reboot:

```bash
sudo systemctl disable --now pin-pps-irq.service
```

Leave the PPS overlay and the gpsd device list as sections 4 and 7 set them.
