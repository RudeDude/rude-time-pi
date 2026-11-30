#!/usr/bin/env python3
"""Apply the section 10 NEO-M9N settings and check that the module saved them.

ubxtool prints every UBX frame gpsd happens to be carrying. This script runs
the writes, keeps the item and ACK lines, and exits non-zero unless the
running value and the stored copies match.

It does not change the baud rate, and it does not send CFG-TMODE.
"""

import re
import shutil
import subprocess
import sys

PROTOCOL = "32.01"
MODULE = "NEO-M9N"
SETTINGS = (
    ("CFG-NAVSPG-DYNMODEL", 2),
    ("CFG-TP-ANT_CABLEDELAY", 40),
)
LAYERS = (
    (0, "ram"),
    (1, "bbr"),
    (2, "flash"),
)
LAYER_BY_NUMBER = {0: "ram", 1: "bbr", 2: "flash", 7: "default"}

ITEM_RE = re.compile(r"item\s+(CFG-[A-Z0-9_-]+)/\S+\s+val\s+(-?\d+)", re.I)
LAYER_RE = re.compile(r"layers \(([^)]+)\)", re.I)
VERSION_RE = re.compile(r"version\s+(\d+)\s+layer\s+(\d+)\b", re.I)
ACK_RE = re.compile(
    r"\b(ACK|NAK)\s+to\b.*?(?:(VALSET|VALGET)|ID\s+x0*8([ab]))",
    re.I,
)
PROTVER_RE = re.compile(r"PROTVER=([0-9.]+)")
MOD_RE = re.compile(r"MOD=([A-Za-z0-9-]+)")
FWVER_RE = re.compile(r"FWVER=(\S+(?: \S+)*)")


def run_ubx(args, verbose):
    if shutil.which("ubxtool") is None:
        return 127, "ubxtool: command not found (install gpsd-clients)"
    command = ["timeout", "20", "ubxtool", "-P", PROTOCOL] + list(args)
    try:
        completed = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
        )
    except OSError as exc:
        return 127, "ubxtool: %s" % exc
    text = completed.stdout or ""
    if verbose:
        sys.stderr.write(text)
        if text and not text.endswith("\n"):
            sys.stderr.write("\n")
    return completed.returncode, text


def device_error(text):
    if re.search(r"Type of .* is unknown", text):
        return "gpsd baud and the receiver baud disagree"
    if "command not found" in text:
        return text.strip()
    return None


def parse_identity(text):
    protocols = PROTVER_RE.findall(text)
    modules = MOD_RE.findall(text)
    firmware = FWVER_RE.findall(text)
    return (
        protocols[-1] if protocols else None,
        modules[-1] if modules else None,
        firmware[-1].strip() if firmware else None,
    )


def parse_acks(text):
    found = []
    for line in text.splitlines():
        match = ACK_RE.search(line)
        if not match:
            continue
        kind = match.group(1).upper()
        name = match.group(2)
        if name:
            name = name.upper()
        elif match.group(3):
            name = "VALSET" if match.group(3).lower() == "a" else "VALGET"
        else:
            continue
        found.append((kind, name))
    return found


def parse_values(text, key):
    """Return (layer, value) pairs from UBX-CFG-VALGET responses only."""
    message = None
    layer = None
    found = []
    wanted = key.upper()
    for raw in text.splitlines():
        line = raw.strip()
        if line == "sent:" or line.startswith("UBX-"):
            message = "VALGET" if "UBX-CFG-VALGET" in line else None
            layer = None
        version = VERSION_RE.search(line)
        if message == "VALGET" and version and version.group(1) == "1":
            layer = LAYER_BY_NUMBER.get(int(version.group(2)))
        named = LAYER_RE.search(line)
        if message == "VALGET" and named:
            candidate = named.group(1).strip().lower()
            layer = candidate if candidate in LAYER_BY_NUMBER.values() else None
        item = ITEM_RE.search(line)
        if message == "VALGET" and item and layer and item.group(1).upper() == wanted:
            found.append((layer, int(item.group(2))))
    return found


def value_in_layer(pairs, layer):
    values = [value for name, value in pairs if name == layer]
    if not values:
        return None
    if any(value != values[0] for value in values):
        return "conflict"
    return values[-1]


def check_set(text, key):
    acks = [(kind, name) for kind, name in parse_acks(text) if name == "VALSET"]
    if any(kind == "NAK" for kind, _name in acks):
        return "NAK to CFG-VALSET"
    if not any(kind == "ACK" for kind, _name in acks):
        return "no ACK to CFG-VALSET"
    return None


def check_layer(text, key, layer, expected):
    if any(kind == "NAK" and name == "VALGET" for kind, name in parse_acks(text)):
        if value_in_layer(parse_values(text, key), layer) is None:
            return "NAK to CFG-VALGET"
    got = value_in_layer(parse_values(text, key), layer)
    if got is None:
        return "no %s value in the reply" % layer
    if got == "conflict":
        return "conflicting %s values in the reply" % layer
    if got != expected:
        return "%s value %s, expected %s" % (layer, got, expected)
    return None


def report_lines(text, key):
    lines = []
    for raw in text.splitlines():
        line = raw.strip()
        if (
            "ACK to" in line
            or "NAK to" in line
            or key in line
            or line.startswith("layers ")
            or "unknown" in line
        ):
            lines.append(line)
    return lines


def show_failure(text, key):
    lines = report_lines(text, key)
    if not lines:
        lines = text.splitlines()[-20:]
    for line in lines:
        print("  " + line, file=sys.stderr)


def apply_setting(key, expected, verbose):
    status, text = run_ubx(["-z", "%s,%s" % (key, expected)], verbose)
    problem = device_error(text) or check_set(text, key)
    if problem:
        print("%s set: %s" % (key, problem))
        show_failure(text, key)
        return False
    if status not in (0, 124):
        print("%s set: ubxtool exited %s" % (key, status))
        show_failure(text, key)
        return False
    print("%s set: ACK VALSET" % key)

    saved = True
    for number, layer in LAYERS:
        status, text = run_ubx(["-g", "%s,%s" % (key, number)], verbose)
        problem = device_error(text) or check_layer(text, key, layer, expected)
        if problem:
            print("%s %s: %s" % (key, layer, problem))
            show_failure(text, key)
            saved = False
            continue
        if status not in (0, 124):
            print("%s %s: ubxtool exited %s" % (key, layer, status))
            show_failure(text, key)
            saved = False
            continue
        print("%s %s: %s" % (key, layer, expected))
    return saved


def identify(verbose):
    status, text = run_ubx(["-p", "MON-VER"], verbose)
    problem = device_error(text)
    if problem:
        print("MON-VER: %s" % problem)
        show_failure(text, "MON-VER")
        return False
    protocol, module, firmware = parse_identity(text)
    if protocol is None or module is None:
        print("MON-VER: reply had no PROTVER or MOD")
        show_failure(text, "PROTVER")
        return False
    extra = (" FWVER=%s" % firmware) if firmware else ""
    print("MON-VER: PROTVER=%s MOD=%s%s" % (protocol, module, extra))
    if protocol != PROTOCOL or module != MODULE:
        print(
            "stop: this script writes protocol %s items for a %s"
            % (PROTOCOL, MODULE)
        )
        return False
    if status not in (0, 124):
        print("MON-VER: ubxtool exited %s" % status)
        return False
    return True


def self_test():
    identity = """
UBX-MON-VER:
  extension FWVER=SPG 4.04
  extension PROTVER=32.01
  extension MOD=NEO-M9N
"""
    protocol, module, firmware = parse_identity(identity)
    assert (protocol, module, firmware) == ("32.01", "NEO-M9N", "SPG 4.04"), (
        protocol,
        module,
        firmware,
    )

    set_text = """
sent:
UBX-CFG-VALSET:
 version 0 layer 0x7 transaction 0x0 reserved 0
  layers (ram bbr flash) transaction (Transactionless)
    item CFG-NAVSPG-DYNMODEL/0x20110021 val 2
UBX-ACK-ACK:
  ACK to Class x06 (CFG) ID x8a (VALSET)
UBX-NAV-PVT:
  noise that must be ignored
"""
    assert check_set(set_text, "CFG-NAVSPG-DYNMODEL") is None
    assert parse_values(set_text, "CFG-NAVSPG-DYNMODEL") == []

    flash = """
sent:
UBX-CFG-VALGET:
 version 0 layer 2 position 0
  layers (flash)
UBX-CFG-VALGET:
 version 1 layer 2 position 0
  layers (flash)
    item CFG-TP-ANT_CABLEDELAY/0x30050001 val 40
      size two bytes
UBX-NAV-SAT:
  item CFG-TP-ANT_CABLEDELAY/0x30050001 val 99
"""
    assert parse_values(flash, "CFG-TP-ANT_CABLEDELAY") == [("flash", 40)]
    assert check_layer(flash, "CFG-TP-ANT_CABLEDELAY", "flash", 40) is None

    nak = """
UBX-ACK-NAK:
  NAK to Class x06 (CFG) ID x8b (VALGET)
"""
    assert check_layer(nak, "CFG-NAVSPG-DYNMODEL", "flash", 2) == "NAK to CFG-VALGET"

    rejected = """
UBX-ACK-NAK:
  NAK to CFG-VALSET
"""
    assert check_set(rejected, "CFG-NAVSPG-DYNMODEL") == "NAK to CFG-VALSET"
    print("self-test: ok")
    return 0


def main(argv):
    verbose = "--verbose" in argv
    if "--self-test" in argv:
        return self_test()
    if not identify(verbose):
        return 1
    ok = True
    for key, expected in SETTINGS:
        if not apply_setting(key, expected, verbose):
            ok = False
    if not ok:
        print("receiver settings were not saved")
        return 1
    print("saved: CFG-NAVSPG-DYNMODEL=2 CFG-TP-ANT_CABLEDELAY=40 in ram, bbr, and flash")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
