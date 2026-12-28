"""Test des picross de Zelda (code/ages/balladePicross.s) : en visite sur l'île de Marine (1:5b), elle
propose la musique, un picross, ou rien.

- la 1re fois, la règle ; la grille à l'écran : les bons chiffres, les bonnes cases ;
- A noircit et efface, B met une croix et l'efface, bouton tenu : on continue ; les chiffres d'une ligne
  juste pâlissent ; Start : l'île revient, la grille est gardée ;
- les 20 grilles, jouées au bouton : le sprite apparaît, avec son nom ; A : la suivante ; la 20e : retour,
  Zelda félicite Link ; ensuite elles recommencent.

Usage : python tools/test_picross.py DOSSIER [fr|en]...   (ROM=chemin pour une autre ROM)
"""
import concurrent.futures as cf
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_picross as P  # noqa: E402
from debug_menu import MENU_ACTIVE_STATE, MENU_TYPE, MENU_VOYAGE, PALETTE_THREAD, sheet  # noqa: E402
from test_musiques import DISABLED, Test, sym  # noqa: E402

LEVEL, CURSOR, MODE, DONE = 0xcbb3, 0xcbb4, 0xcbbf, 0xc5bf
GRID = 0xdd00                       # (banque 2)
LINK = 0xd000


class Picross(Test):
    def open(self):
        g, m = self.g, self.g.m
        self.talk()
        g.choose(1)
        g.w(8)
        rules = g.text if m[0xcba0] else 0
        self.rules = rules
        g.text_through()
        ok = g.wait_until(lambda: m[MENU_TYPE] == MENU_VOYAGE and m[MENU_ACTIVE_STATE] == 1 and not m[PALETTE_THREAD], 300)
        g.w(8)
        return ok

    def cell(self, x, y):
        return self.g.m[2, GRID + y * 16 + x]

    def tile(self, tx, ty):
        at = 0x9800 + ty * 32 + tx
        return self.g.m[0, at], self.g.m[1, at]

    def drawn(self, n):
        """L'écran, tuile par tuile : les chiffres et leurs couleurs, les cases."""
        d, m = P.level(n), self.g.m
        cx, cy = m[CURSOR] & 15, m[CURSOR] >> 4
        now = [[self.cell(x, y) for x in range(d['w'])] for y in range(d['h'])]
        for y in range(d['h']):
            for x in range(d['w']):
                want = P.BASE + P.CELLS + 4 * now[y][x] + (x % 5 == 4) + 2 * (y % 5 == 4)
                if self.tile(d['gx'] + x, d['gy'] + y) != (want, 0):
                    return False
        lines = [(d['rows'][y], d['left'], y == cy, [int(v == 1) for v in now[y]] == d['grid'][y],
                  [(d['gx'] - d['left'] + i, d['gy'] + y) for i in range(d['left'])]) for y in range(d['h'])]
        lines += [(d['cols'][x], d['top'], x == cx, all(int(now[y][x] == 1) == d['grid'][y][x] for y in range(d['h'])),
                   [(d['gx'] + x, d['gy'] - d['top'] + i) for i in range(d['top'])]) for x in range(d['w'])]
        for clue, size, here, right, places in lines:
            want = [P.BASE + P.BLANK] * (size - len(clue)) + [P.BASE + P.DIGITS + k for k in clue]
            if [self.tile(*p) for p in places] != [(t, 1 + right + 2 * here) for t in want]:
                return False
        return [self.tile(i, 0)[0] for i in range(3)] == [P.BASE + P.DIGITS + n + 1, P.BASE + P.SLASH, P.BASE + P.DIGITS + 20]

    def go(self, x, y):
        g, m = self.g, self.g.m
        for _ in range(40):
            cx, cy = m[CURSOR] & 15, m[CURSOR] >> 4
            if (cx, cy) == (x, y):
                return
            g.press('right' if cx < x else 'left' if cx > x else 'down' if cy < y else 'up', 2)
            g.w(2)

    def solve(self, n, leave=0):
        """Noircir la solution, une suite à la fois, le bouton tenu ; leave : s'arrêter avant la fin."""
        g, m, d = self.g, self.g.m, P.level(n)
        todo = [(y, x) for y, r in enumerate(d['grid']) for x, v in enumerate(r) if v]
        for y, x in todo[:len(todo) - leave]:
            if self.cell(x, y) == 1:
                continue
            self.go(x, y)
            g.pb.button_press('a')
            g.w(3)
            while x + 1 < d['w'] and d['grid'][y][x + 1] and (y, x + 1) in todo[:len(todo) - leave]:
                x += 1
                g.press('right', 2)
                g.w(2)
            g.pb.button_release('a')
            g.w(3)

    def picture(self, n):
        d = P.level(n)
        for y in range(18):
            for x in range(20):
                if y > 15:
                    want = (0x80 + (y - 16) * 20 + x, 0x0d)
                else:
                    want = (P.BASE + P.SOLID + (d['picture'][y][x - 2] if 2 <= x < 18 else 0), 6)
                if self.tile(x, y) != want:
                    return False
        bank, base = sym('picrossNamesFr' if self.lang == 'fr' else 'picrossNamesEn')
        base += n * 640
        return all(self.g.m[1, 0x8800 + i:0x8800 + i + 15] == self.g.m[bank, base + i:base + i + 15] for i in range(0, 640, 16))


def play(out, lang):
    t = Picross(out, lang)
    g, m = t.g, t.g.m
    t.check(not any(m[2, GRID:GRID + 256]), 'la place de la grille est vide')
    t.check(t.talk() == 0x5c5f, 'Zelda présente son carnet (%04x)' % g.text)
    g.w(100)
    t.shoot('0_carnet', 'son carnet')
    for _ in range(12):
        if not g.wait_until(lambda: g.options_shown() >= 3, 90):
            g.press('a', 4)
    g.w(60)
    t.shoot('1_question', 'Zelda propose')
    g.choose(2)
    g.wait_text()
    g.text_through()
    t.check(t.open() and t.rules == 0x5c59, 'la 1re fois : la règle (%04x), puis la grille' % t.rules)
    t.check(m[LEVEL] == 0 and t.drawn(0), "la 1re grille est à l'écran")
    t.shoot('2_grille', 'la 1re grille')
    for button, want in (('a', 1), ('a', 0), ('b', 2), ('b', 0), ('b', 2), ('a', 1), ('b', 2), ('b', 0)):
        g.press(button, 3)
        g.w(4)
        t.check(t.cell(0, 0) == want and t.drawn(0), '%s : %d' % (button.upper(), t.cell(0, 0)))
    for button, want in (('left', 0x07), ('up', 0x87), ('right', 0x80), ('down', 0x00)):
        g.press(button, 3)
        g.w(4)
        t.check(m[CURSOR] == want and t.drawn(0), '%s : la case %02x' % (button, m[CURSOR]))
    g.pb.button_press('b')
    g.w(3)
    for _ in range(9):
        g.press('right', 3)
        g.w(3)
    g.pb.button_release('b')
    g.w(4)
    t.check([t.cell(x, 0) for x in range(9)] == [2] * 8 + [0] and m[CURSOR] == 7 and t.drawn(0),
            "B tenu : des croix jusqu'au bord, pas plus loin")
    t.solve(0, leave=1)
    t.check(m[MODE] == 0 and t.drawn(0), 'une case manque : rien encore ; les lignes justes pâlissent')
    t.shoot('3_presque', 'presque')
    before = bytes(m[2, GRID:GRID + 256])
    g.press('start', 10)
    g.wait_until(lambda: not m[MENU_TYPE], 300)
    g.w(40)
    g.text_through()
    t.check(g.where() == (1, 0x5b) and not m[DISABLED], "Start : retour sur l'île")
    x = m[LINK + 0x0d]
    g.hold('left', 20)
    t.check(m[LINK + 0x0d] != x, 'Link marche')
    t.shoot('4_retour', "l'île")
    g.warp(1, 0x5c, 0x45)
    g.settled()
    g.warp(1, 0x5b, 0x45)
    g.settled()
    g.w(60)
    g.text_through()
    t.zelda = next(p for p in range(0xd040, 0xe000, 0x100) if m[p] and m[p + 1] == 0xeb and m[p + 2] == 0x24)
    t.check(t.open() and bytes(m[2, GRID:GRID + 256]) == before and t.drawn(0), 'la grille est gardée')
    for n in range(P.COUNT):
        ok = m[LEVEL] == n and t.drawn(n)
        if n in (5, 14, 19):
            t.solve(n, leave=30)
            ok &= t.drawn(n)
            t.shoot('5_%02d' % (n + 1), 'la grille %d' % (n + 1))
        t.solve(n)
        done = g.wait_until(lambda: m[MODE] == 3, 120)
        g.w(4)
        t.check(ok and done and m[DONE] == n + 1 and t.picture(n), 'grille %d : %s' % (n + 1, P.LEVELS[n][5]))
        if n in (5, 14, 19):
            t.shoot('6_%02d' % (n + 1), P.LEVELS[n][5])
        g.press('a', 4)
        if n < P.COUNT - 1:
            # (l'écran s'éteint pendant qu'on charge : le fondu ne repart qu'après)
            g.wait_until(lambda: m[MODE] == 0, 200)
            g.w(30)
            g.wait_until(lambda: not m[PALETTE_THREAD], 200)
            g.w(4)
    g.wait_until(lambda: not m[MENU_TYPE], 300)
    g.wait_text()
    t.check(g.text == 0x5c5a, 'les 20 : Zelda félicite Link (%04x)' % g.text)
    g.w(110)
    t.shoot('7_bravo', 'les vingt')
    g.text_through()
    t.check(t.open() and not t.rules and m[LEVEL] == 0 and t.drawn(0), 'elles recommencent, sans la règle')
    g.press('select', 10)
    g.wait_until(lambda: not m[MENU_TYPE], 300)
    g.w(30)
    t.check(g.text != 0x5c5a or not m[0xcba0], 'rien à fêter cette fois')
    g.text_through()
    m[DONE] = 39
    t.open()
    t.check(m[LEVEL] == 19, 'la 20e, refaite')
    t.solve(19)
    g.wait_until(lambda: m[MODE] == 3, 120)
    t.check(m[DONE] == 20, 'le compte revient à 20 (%d)' % m[DONE])
    g.stop()
    return t.lines, t.shots


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    errors, shots = 0, []
    with cf.ProcessPoolExecutor() as pool:
        for lines, got in pool.map(play, *zip(*[(out, lang) for lang in sys.argv[2:] or ['fr', 'en']])):
            print('\n'.join(lines))
            errors += sum(line.startswith('RAT') for line in lines)
            shots += got
    sheet(shots, os.path.join(out, 'planche.png'), 6)
    print('%d échec(s)' % errors)
    sys.exit(errors > 0)


if __name__ == '__main__':
    main()
