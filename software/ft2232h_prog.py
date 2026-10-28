#!/usr/bin/env python3
"""SPI-NOR flash and I2C EEPROM programmer for the FT2232H breakout board.

The FT2232H has no user firmware: this host tool drives its MPSSE engine
through pyftdi.  Either channel can be used:

    --port A  -> J3 (AOUT)    --port B  -> J4 (BOUT)

SPI (pin = J3/J4 header pin)       I2C (pin = J3/J4 header pin)
  1  xD0  SCK                        1  xD0  SCL
  2  xD1  MOSI -> flash DI           2  xD1  SDA  (SW5/SW6 bridge xD1-xD2 ON)
  3  xD2  MISO <- flash DO           3  xD2  SDA
  4  xD3  CS#
  5  xD4  WP#   (optional, --drive-wp-hold)
  6  xD5  HOLD# (optional, --drive-wp-hold)

Examples:
  ft2232h_prog.py pinout            # board map with every pin labelled
  ft2232h_prog.py --port B pinout spi
  ft2232h_prog.py spi id
  ft2232h_prog.py --port B spi dump bios.bin
  ft2232h_prog.py spi flash new.bin --verify
  ft2232h_prog.py i2c scan
  ft2232h_prog.py i2c dump --chip 24c256 eeprom.bin
  ft2232h_prog.py i2c flash --chip 24c02 --addr 0x50 cfg.bin --verify
"""

import argparse
import sys
import time

from pyftdi.i2c import I2cController, I2cNackError
from pyftdi.spi import SpiController

import pinout

PORTS = {'A': 1, 'B': 2}


def die(msg):
    print(f'error: {msg}', file=sys.stderr)
    sys.exit(1)


def parse_int(s):
    s = s.strip().lower()
    mult = 1
    for suffix, m in (('k', 1 << 10), ('m', 1 << 20)):
        if s.endswith(suffix):
            s, mult = s[:-1], m
    return int(s, 0) * mult


class Progress:
    def __init__(self, label, total):
        self.label, self.total, self.t0 = label, max(total, 1), time.monotonic()
        self.update(0)

    def update(self, done):
        pct = 100 * done / self.total
        bar = '#' * int(pct / 2.5)
        print(f'\r{self.label:8} [{bar:40}] {pct:5.1f}% {done}/{self.total}',
              end='', file=sys.stderr, flush=True)

    def finish(self):
        self.update(self.total)
        print(f'  ({time.monotonic() - self.t0:.1f}s)', file=sys.stderr)


def load_image(path, offset, size):
    with open(path, 'rb') as f:
        data = f.read()
    if offset + len(data) > size:
        die(f'{path}: {len(data)} bytes at offset 0x{offset:x} '
            f'exceeds chip size {size} bytes')
    return data


def report_verify(expected, actual, base):
    if expected == actual:
        print('verify: OK', file=sys.stderr)
        return True
    bad = [i for i in range(len(expected)) if expected[i] != actual[i]]
    print(f'verify: FAILED, {len(bad)} bytes differ, first at '
          f'0x{base + bad[0]:x} (wrote 0x{expected[bad[0]]:02x}, '
          f'read 0x{actual[bad[0]]:02x})', file=sys.stderr)
    return False


# ---------------------------------------------------------------- SPI NOR

class SpiFlash:
    SECTOR = 0x1000
    BLOCK = 0x10000
    PAGE = 0x100
    CHUNK = 0x8000  # stays below pyftdi's 0xFF00 per-transaction limit

    def __init__(self, port, size=None):
        self.port = port
        self.jedec = bytes(port.exchange([0x9F], 3))
        if self.jedec in (b'\x00\x00\x00', b'\xff\xff\xff'):
            die(f'no SPI flash answering (JEDEC ID {self.jedec.hex()}); '
                'check wiring, power and CS# (see: pinout spi)')
        self.size = size or self._sfdp_size() or self._jedec_size()
        if not self.size:
            die(f'cannot determine size for JEDEC ID {self.jedec.hex()}, '
                'pass --size')
        self.addr4 = self.size > 1 << 24
        # 4-byte-address opcodes keep the chip in its default 3-byte mode
        self.op_read = 0x13 if self.addr4 else 0x03
        self.op_pp = 0x12 if self.addr4 else 0x02
        self.op_se = 0x21 if self.addr4 else 0x20
        self.op_be = 0xDC if self.addr4 else 0xD8

    def _addr(self, addr):
        n = 4 if self.addr4 else 3
        return addr.to_bytes(n, 'big')

    def _sfdp_size(self):
        hdr = bytes(self.port.exchange([0x5A, 0, 0, 0, 0], 16))
        if hdr[:4] != b'SFDP':
            return None
        ptr = int.from_bytes(hdr[12:15], 'little')
        bfpt = bytes(self.port.exchange(
            [0x5A, *ptr.to_bytes(3, 'big'), 0], 8))
        density = int.from_bytes(bfpt[4:8], 'little')
        bits = (1 << (density & 0x7FFFFFFF)) if density >> 31 \
            else density + 1
        return bits // 8

    def _jedec_size(self):
        c = self.jedec[2]
        if 0x10 <= c <= 0x1F:
            return 1 << c
        if 0x20 <= c <= 0x22:  # Micron/Winbond >=512Mbit encoding
            return 1 << (c - 6)
        return None

    def status(self):
        return self.port.exchange([0x05], 1)[0]

    def wait(self, timeout):
        end = time.monotonic() + timeout
        while self.status() & 0x01:
            if time.monotonic() > end:
                die('flash stayed busy past timeout')

    def wren(self):
        self.port.write([0x06])
        if not self.status() & 0x02:
            die('write-enable latch did not set (WP# low or chip locked?)')

    def unprotect(self):
        self.wren()
        self.port.write([0x01, 0x00])
        self.wait(1)
        sr = self.status()
        if sr & 0x7C:
            die(f'status register still 0x{sr:02x}; WP# may be held low')

    def read(self, addr, length, progress=None):
        out = bytearray()
        while len(out) < length:
            n = min(self.CHUNK, length - len(out))
            out += self.port.exchange(
                [self.op_read, *self._addr(addr + len(out))], n)
            if progress:
                progress.update(len(out))
        return bytes(out)

    def erase_sector(self, addr):
        self.wren()
        self.port.write([self.op_se, *self._addr(addr)])
        self.wait(2)

    def erase_block(self, addr):
        self.wren()
        self.port.write([self.op_be, *self._addr(addr)])
        self.wait(5)

    def erase_chip(self):
        self.wren()
        self.port.write([0xC7])
        self.wait(600)

    def program(self, addr, data):
        for i in range(0, len(data), self.PAGE):
            page = data[i:i + self.PAGE]
            if page.count(0xFF) == len(page):
                continue
            self.wren()
            self.port.write([self.op_pp, *self._addr(addr + i), *page])
            self.wait(1)

    def write_image(self, base, data):
        """Erase/program only what differs, 64 KiB block at a time."""
        start = base - base % self.SECTOR
        end = -(-(base + len(data)) // self.SECTOR) * self.SECTOR
        prog = Progress('flash', end - start)
        addr = start
        while addr < end:
            span = min(self.BLOCK - addr % self.BLOCK, end - addr)
            cur = self.read(addr, span)
            new = bytearray(cur)
            lo, hi = max(base, addr), min(base + len(data), addr + span)
            new[lo - addr:hi - addr] = data[lo - base:hi - base]
            if new != cur:
                dirty = [s for s in range(0, span, self.SECTOR)
                         if any(c & n != n for c, n in
                                zip(cur[s:s + self.SECTOR],
                                    new[s:s + self.SECTOR]))]
                if span == self.BLOCK and len(dirty) == span // self.SECTOR:
                    self.erase_block(addr)
                else:
                    for s in dirty:
                        self.erase_sector(addr + s)
                for s in range(0, span, self.SECTOR):
                    sec_cur = b'\xff' * self.SECTOR if s in dirty \
                        else cur[s:s + self.SECTOR]
                    sec_new = new[s:s + self.SECTOR]
                    if sec_cur != sec_new:
                        # without erase, programming only clears bits, so
                        # rewriting unchanged bytes is harmless
                        self.program(addr + s, sec_new)
            addr += span
            prog.update(addr - start)
        prog.finish()


def spi_open(args):
    ctrl = SpiController(cs_count=1)
    ctrl.configure(args.url)
    port = ctrl.get_port(cs=0, freq=args.freq, mode=0)
    if args.drive_wp_hold:
        # xD4 = WP#, xD5 = HOLD#, both driven high
        gpio = ctrl.get_gpio()
        gpio.set_direction(0x30, 0x30)
        gpio.write(0x30)
    return ctrl, SpiFlash(port, args.size)


def cmd_spi(args):
    ctrl, flash = spi_open(args)
    try:
        mbit = flash.size * 8 // (1 << 20)
        print(f'JEDEC ID {flash.jedec.hex()}  size {flash.size} bytes '
              f'({mbit} Mbit)  SR 0x{flash.status():02x}  '
              f'{"4" if flash.addr4 else "3"}-byte addressing',
              file=sys.stderr)
        if args.unprotect or (args.action in ('flash', 'erase')
                              and flash.status() & 0x7C):
            print('clearing block-protect bits', file=sys.stderr)
            flash.unprotect()
        off = args.offset
        if args.action == 'id':
            return 0
        if args.action == 'dump':
            length = args.length or flash.size - off
            prog = Progress('dump', length)
            data = flash.read(off, length, prog)
            prog.finish()
            with open(args.file, 'wb') as f:
                f.write(data)
            return 0
        if args.action == 'erase':
            print('chip erase (can take minutes)...', file=sys.stderr)
            flash.erase_chip()
            print('done', file=sys.stderr)
            return 0
        data = load_image(args.file, off, flash.size)
        if args.action == 'flash':
            flash.write_image(off, data)
            if not args.verify:
                return 0
        prog = Progress('verify', len(data))
        readback = flash.read(off, len(data), prog)
        prog.finish()
        return 0 if report_verify(data, readback, off) else 2
    finally:
        ctrl.terminate()


# ------------------------------------------------------------ I2C EEPROM

# name: (size, address bytes, page size)
EEPROMS = {
    '24c01': (128, 1, 8), '24c02': (256, 1, 8), '24c04': (512, 1, 16),
    '24c08': (1024, 1, 16), '24c16': (2048, 1, 16),
    '24c32': (4096, 2, 32), '24c64': (8192, 2, 32),
    '24c128': (16384, 2, 64), '24c256': (32768, 2, 64),
    '24c512': (65536, 2, 128), '24m01': (131072, 2, 256),
    '24m02': (262144, 2, 256),
}


class I2cEeprom:
    CHUNK = 4096  # pyftdi caps reads at ~21 KiB per transaction

    def __init__(self, ctrl, addr, size, abytes, page):
        self.ctrl, self.base = ctrl, addr
        self.size, self.abytes, self.page = size, abytes, page
        # bytes reachable before high address bits spill into the device
        # address (24c04/08/16, 24m01/02)
        self.bank = 1 << (8 * abytes)
        if not ctrl.poll(addr):
            die(f'no ACK from I2C address 0x{addr:02x} '
                '(see: pinout i2c)')

    def _target(self, mem):
        dev = self.base | (mem // self.bank)
        off = (mem % self.bank).to_bytes(self.abytes, 'big')
        return self.ctrl.get_port(dev), off

    def read(self, addr, length, progress=None):
        out = bytearray()
        while len(out) < length:
            mem = addr + len(out)
            n = min(self.CHUNK, length - len(out),
                    self.bank - mem % self.bank)
            port, off = self._target(mem)
            out += port.exchange(off, n)
            if progress:
                progress.update(len(out))
        return bytes(out)

    def _ack_poll(self, port, off):
        end = time.monotonic() + 0.1
        while True:
            try:
                port.write(off)
                return
            except I2cNackError:
                if time.monotonic() > end:
                    die('EEPROM did not finish write cycle (WP pin high?)')

    def write(self, addr, data, progress=None):
        i = 0
        while i < len(data):
            mem = addr + i
            n = min(self.page - mem % self.page, len(data) - i)
            port, off = self._target(mem)
            port.write(off + data[i:i + n])
            self._ack_poll(port, off)
            i += n
            if progress:
                progress.update(i)


def cmd_i2c(args):
    ctrl = I2cController()
    ctrl.configure(args.url, frequency=args.freq)
    try:
        if args.action == 'scan':
            found = [a for a in range(0x08, 0x78) if ctrl.poll(a)]
            for a in found:
                print(f'0x{a:02x}')
            if not found:
                print('no devices ACKed (pull-ups on? SW5/SW6 bridge ON?)',
                      file=sys.stderr)
            return 0
        if args.chip:
            size, abytes, page = EEPROMS[args.chip]
        else:
            if not (args.size and args.addr_bytes and args.page):
                die('pass --chip, or all of --size --addr-bytes --page')
            size, abytes, page = args.size, args.addr_bytes, args.page
        size = args.size or size
        rom = I2cEeprom(ctrl, args.addr, size, args.addr_bytes or abytes,
                        args.page or page)
        off = args.offset
        if args.action == 'dump':
            length = args.length or size - off
            prog = Progress('dump', length)
            data = rom.read(off, length, prog)
            prog.finish()
            with open(args.file, 'wb') as f:
                f.write(data)
            return 0
        data = load_image(args.file, off, size)
        if args.action == 'flash':
            prog = Progress('flash', len(data))
            rom.write(off, data, prog)
            prog.finish()
            if not args.verify:
                return 0
        prog = Progress('verify', len(data))
        readback = rom.read(off, len(data), prog)
        prog.finish()
        return 0 if report_verify(data, readback, off) else 2
    finally:
        ctrl.terminate()


# -------------------------------------------------------------------- CLI

def main():
    ap = argparse.ArgumentParser(
        description=__doc__.split('\n')[0],
        epilog=__doc__.split('\n', 2)[2],
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--port', choices='AB', type=str.upper,
                    help='FT2232H channel: A = J3 (AOUT, default), '
                         'B = J4 (BOUT)')
    ap.add_argument('--device', default='ftdi://ftdi:2232h',
                    help='pyftdi URL prefix, e.g. ftdi://ftdi:2232h:SERIAL '
                         '(default: %(default)s)')
    sub = ap.add_subparsers(dest='bus', required=True)

    def port_opt(p):
        # also accept --port after the subcommand
        p.add_argument('--port', choices='AB', type=str.upper,
                       default=argparse.SUPPRESS, help=argparse.SUPPRESS)

    def common(p, actions, default_freq):
        port_opt(p)
        p.add_argument('action', choices=actions)
        p.add_argument('file', nargs='?', help='image to read/write')
        p.add_argument('--freq', type=parse_int, default=default_freq,
                       help='bus clock in Hz, k/m suffix ok '
                            '(default: %(default)s)')
        p.add_argument('--offset', type=parse_int, default=0)
        p.add_argument('--length', type=parse_int,
                       help='dump length (default: to end of chip)')
        p.add_argument('--size', type=parse_int,
                       help='override detected/preset chip size')
        p.add_argument('--verify', action='store_true',
                       help='read back after flash')

    sp = sub.add_parser('spi', help='SPI NOR flash (25xx series)')
    common(sp, ['id', 'dump', 'flash', 'verify', 'erase'], 6_000_000)
    sp.add_argument('--unprotect', action='store_true',
                    help='clear status-register block protection first')
    sp.add_argument('--drive-wp-hold', action='store_true',
                    help='drive xD4 (WP#) and xD5 (HOLD#) high')

    ip = sub.add_parser('i2c', help='I2C EEPROM (24xx series)')
    common(ip, ['scan', 'dump', 'flash', 'verify'], 100_000)
    ip.add_argument('--chip', choices=sorted(EEPROMS, key=EEPROMS.get),
                    help='EEPROM preset (size/addressing/page size)')
    ip.add_argument('--addr', type=parse_int, default=0x50,
                    help='7-bit device address (default: 0x50)')
    ip.add_argument('--addr-bytes', type=int, choices=(1, 2))
    ip.add_argument('--page', type=parse_int, help='write page size')

    pp = sub.add_parser('pinout', help='show board map and wiring')
    port_opt(pp)
    pp.add_argument('mode', nargs='?', choices=['spi', 'i2c'],
                    help='highlight pins for one bus (default: both)')

    args = ap.parse_args()
    if args.bus == 'pinout':
        pinout.show(args.port, args.mode)
        return 0
    args.port = args.port or 'A'
    if args.action not in ('id', 'scan', 'erase') and not args.file:
        ap.error(f'{args.action} needs a file')
    args.url = f'{args.device}/{PORTS[args.port]}'
    if args.bus == 'spi' and args.action == 'erase':
        if input('erase entire chip? [y/N] ').lower() != 'y':
            return 1
    pinout.hint(args.port, args.bus)
    return cmd_spi(args) if args.bus == 'spi' else cmd_i2c(args)


if __name__ == '__main__':
    sys.exit(main())
