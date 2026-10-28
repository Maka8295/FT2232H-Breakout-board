"""Top-view board map for the FT2232H breakout, laid out from flash.kicad_pcb.

J4 (BOUT) runs along the top edge with pin 1 on the right; J3 (AOUT) runs
along the bottom edge with pin 1 on the left; USB-C is on the left edge.
"""

import os
import sys

WIDTH, HEIGHT = 91, 31
TOP, BOTTOM = 3, 27            # board outline rows (J4 / J3 sit on them)
LEFT, RIGHT = 2, 88            # board outline columns
PIN0 = 14                      # column of header pin label at x=142.9 mm

ROLES = {
    'spi': {0: 'SCK', 1: 'MOSI', 2: 'MISO', 3: 'CS#', 4: 'WP#', 5: 'HOLD'},
    'i2c': {0: 'SCL', 1: 'SDA', 2: 'SDA'},
}

STYLES = {'pin': '1;33', 'sw': '1;36', 'pwr': '1;31', 'gnd': '1;32',
          'dim': '2', 'title': '1'}


def pin_col(port, pin):
    """Column of a J3/J4 header pin (1..16) label."""
    slot = pin - 1 if port == 'A' else 16 - pin
    return PIN0 + 4 * slot


def pin_name(port, pin):
    bank = 'D' if pin <= 8 else 'C'
    return f'{port}{bank}{(pin - 1) % 8}'


class Canvas:
    def __init__(self):
        self.cells = [[(' ', None)] * WIDTH for _ in range(HEIGHT)]

    def put(self, row, col, text, style=None):
        for i, ch in enumerate(text):
            if 0 <= col + i < WIDTH:
                self.cells[row][col + i] = (ch, style)

    def render(self, color):
        lines = []
        for row in self.cells:
            out, cur = [], None
            for ch, style in row:
                if color and style != cur:
                    out.append('\033[0m' if cur else '')
                    if style:
                        out.append(f'\033[{STYLES[style]}m')
                    cur = style
                out.append(ch)
            if color and cur:
                out.append('\033[0m')
            lines.append(''.join(out).rstrip())
        return '\n'.join(lines)


def draw(ports, mode):
    """ports: subset of 'AB' to highlight; mode: 'spi', 'i2c' or None."""
    c = Canvas()
    roles = ROLES.get(mode, {})

    # board outline
    c.put(TOP, LEFT, '┌' + '─' * (RIGHT - LEFT - 1) + '┐')
    c.put(BOTTOM, LEFT, '└' + '─' * (RIGHT - LEFT - 1) + '┘')
    for r in range(TOP + 1, BOTTOM):
        c.put(r, LEFT, '│')
        c.put(r, RIGHT, '│')

    # J4 on top edge (pin 1 right), J3 on bottom edge (pin 1 left); role
    # names alternate between two rows so 4-letter names don't touch
    for port, edge, label_row, role_rows, title_row in (
            ('B', TOP, 2, (1, 0), 0), ('A', BOTTOM, 28, (29, 30), 30)):
        hot = port in ports
        for pin in range(1, 17):
            col = pin_col(port, pin)
            role = roles.get(pin - 1) if hot else None
            style = 'pin' if role else ('dim' if mode else None)
            c.put(edge, col + 1, '■' if pin == 1 else '●', style)
            c.put(label_row, col, pin_name(port, pin), style)
            if role:
                c.put(role_rows[(pin - 1) % 2], col, role, 'pin')
        hdr = 'J4 BOUT' if port == 'B' else 'J3 AOUT'
        title = f'{hdr} · channel {port} · --port {port}'
        if port == 'B':
            c.put(title_row, PIN0, title, 'title')
            c.put(label_row, pin_col(port, 1) + 4, '◄ pin 1')
        else:
            c.put(title_row, PIN0 + 32, title, 'title')
            c.put(label_row, PIN0 - 8, 'pin 1 ►')

    i2c = mode == 'i2c'
    # SW1: VVAR select (top-left)
    sw1 = 'sw' if i2c else None
    c.put(5, 4, 'SW1 VVAR (ONE on only)', sw1)
    c.put(6, 4, '▯1V8 ▯2V5 ▯3V3 ▯5V', sw1)
    if i2c:
        c.put(7, 4, '└ I2C: 3V3 on', 'sw')

    # SW6 (channel B I2C) and SW3 (shifter OE), top-right
    for sw, port, row, col in (('SW6', 'B', 5, 61), ('SW5', 'A', 21, 5)):
        style = 'sw' if i2c and port in ports else None
        c.put(row, col, f'{sw} I2C ch.{port}', style)
        c.put(row + 1, col, f'▯ {port}D1→{port}D2 bridge', style)
        c.put(row + 2, col, f'▯ {port}D1 4k7 SDA', style)
        c.put(row + 3, col, f'▯ {port}D0 4k7 SCL', style)
        if style:
            c.put(row + 4, col, '└ I2C: all 3 ON', style)
    c.put(5, 79, 'SW3 ~OE')
    c.put(6, 79, '↑ ISOLATE')
    c.put(7, 79, '↓ enable')

    # J5 / J6 level shifter headers
    c.put(10, 56, 'J5 LSIN', 'title')
    c.put(10, 75, 'J6 LSOUT', 'title')
    for r in range(8):
        a, b = 2 * r + 1, 2 * r + 2
        cell = f'{a:>2}{"■" if a == 1 else "●"} ●{b:<2}'
        c.put(11 + r, 56, cell)
        c.put(11 + r, 75, cell)
    c.put(11, 51, 'LS1')
    c.put(15, 51, 'LS2')
    c.put(12, 66, '─U6─')
    c.put(16, 66, '─U7─')
    c.put(19, 56, '3V3 side')
    c.put(19, 75, 'VVAR side')

    # USB, FT2232H
    for r, t in ((14, '╞════'), (15, '╡USB-C'), (16, '╞════')):
        c.put(r, LEFT, t)
    c.put(12, 28, '┌─────────────┐')
    c.put(13, 28, '│   FT2232H   │')
    c.put(14, 28, '│     U5      │')
    c.put(15, 28, '└─────────────┘')

    # bottom row: RESET, SW2 DIR, J2 power
    c.put(22, 33, '(●) RESET')
    c.put(21, 45, 'SW2 DIR')
    c.put(22, 45, 'LS2 GND◄►3V3')
    c.put(23, 45, 'LS1 GND◄►3V3')
    c.put(21, 64, 'J2 POWER', 'title')
    for col, top, bot, top_style, bot_style in (
            (64, ('PWREN', '●5'), ('●6', 'SUSP'), None, None),
            (70, ('VVAR', '●3'), ('●4', 'GND'), 'pwr', 'gnd'),
            (75, ('3V3', '■1'), ('●2', 'GND'), 'pwr', 'gnd')):
        c.put(22, col, top[0], top_style)
        c.put(23, col + 1, top[1], top_style)
        c.put(24, col + 1, bot[0], bot_style)
        c.put(25, col, bot[1], bot_style)
    return c


def checklist(port, mode):
    hdr = 'J3' if port == 'A' else 'J4'
    sw = 'SW5' if port == 'A' else 'SW6'
    if mode == 'spi':
        lines = [
            f'{hdr}.1 {port}D0 → SCK    (flash pin 6)',
            f'{hdr}.2 {port}D1 → MOSI   (flash DI, pin 5)',
            f'{hdr}.3 {port}D2 ← MISO   (flash DO, pin 2)',
            f'{hdr}.4 {port}D3 → CS#    (flash pin 1)',
            f'{hdr}.5 {port}D4 → WP#  / {hdr}.6 {port}D5 → HOLD#  '
            '(or tie both to VCC; --drive-wp-hold drives them)',
            'J2.2/J2.4 GND → GND (flash pin 4)    '
            'J2.1 3V3 → VCC (flash pin 8), if target is unpowered',
            f'{sw}: all OFF (pull-ups/bridge would load SPI lines)',
        ]
    else:
        lines = [
            f'{hdr}.1 {port}D0 ↔ SCL',
            f'{hdr}.2 {port}D1 ↔ SDA   ({hdr}.3 is bridged to it by {sw})',
            f'{sw}: all three switches ON (bridge + 4k7 pull-ups)',
            'SW1: only 3V3 ON (pull-ups go to VVAR; '
            'direct I2C is 3.3 V only)',
            'J2.2/J2.4 GND → GND    J2.1 3V3 → VCC, if target is unpowered',
        ]
    return lines


SHIFTER_NOTE = [
    'Low-voltage SPI via level shifters (I2C cannot use them):',
    '  SW1: pick VVAR (one switch ON) · SW3: slide to enable (~OE low)',
    '  SW2 LS1 → 3V3 (U6 J5→J6): jumper SCK/MOSI/CS#/WP#/HOLD into J5 1-8,'
    ' target on J6 1-8',
    '  SW2 LS2 → GND (U7 J6→J5): target MISO into J6 9-16, matching J5 pin'
    ' → xD2',
]


def use_color(stream):
    return stream.isatty() and 'NO_COLOR' not in os.environ


def show(port=None, mode=None, stream=sys.stdout):
    ports = port or 'AB'
    color = use_color(stream)
    print(draw(ports, mode).render(color), file=stream)
    print(file=stream)
    for p in ports:
        for m in ([mode] if mode else ['spi', 'i2c']):
            title = f'{m.upper()} on port {p}:'
            print(f'\033[1m{title}\033[0m' if color else title, file=stream)
            for line in checklist(p, m):
                print(f'  {line}', file=stream)
    if mode != 'i2c':
        print(file=stream)
        for line in SHIFTER_NOTE:
            print(line, file=stream)


def hint(port, mode, stream=sys.stderr):
    """One-line wiring reminder printed before each operation."""
    roles = ROLES[mode]
    hdr = 'J3' if port == 'A' else 'J4'
    pins = '  '.join(f'{hdr}.{i + 1}={roles[i]}'
                     for i in sorted(roles) if mode == 'i2c' or i < 4)
    extra = ('  (SW' + ('5' if port == 'A' else '6') + ' all ON)'
             if mode == 'i2c' else '')
    line = f'wiring: {pins}  GND=J2.2{extra}   [map: pinout {mode}]'
    color = use_color(stream)
    print(f'\033[2m{line}\033[0m' if color else line, file=stream)
