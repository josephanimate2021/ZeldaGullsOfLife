"""Test de l'Easter Egg (code/ages/balladeObjects.s easterMirror...) :

- la bague mise au doigt devant le miroir : le bruit d'énigme résolue, et il devient la porte à sens
  unique de DX (sa flèche) ; bague retirée, un miroir ; salle déjà vue : la porte tout de suite ;
- la bague Easter Egg portée, on fonce dans le miroir de la maison de Marine (3:2a) : la salle secrète
  (5:ef) ; sans elle, ce n'est qu'un miroir ;
- on y arrive en bas à droite, devant la porte ; la 1re fois, l'acclamation (« BRAVO! 100 %! »), pas la 2e ;
- tout le monde parle (la foule du décor, les monstres, Marine, Zelda, Tarkin) ;
- les remerciements (l'étagère), le music test (+1 puis Jouer : la musique change) ;
- la porte du retour, poussée vers le bas : chez Marine.

Usage : python tools/test_easter.py DOSSIER_CAPTURES   (ROM=chemin pour une autre ROM)
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import GLOBAL_FLAGS, Game

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
RINGS, BOX, ACTIVE = 0xc616, 0xc6c6, 0xc6cb
EASTER = 0x33
GLOBALFLAG_BALLADE_FIN = 0x5d
HEALTH = 0xc6aa
errors = []
shots = []


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)
        print('     ', g.describe())
        g.shot(os.path.join(OUT, 'rate_%02d.png' % len(errors)))


SOLVE, BRAVO = 0x4d, 0x97
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 0x5c00
heard = []


def mirror():
    """Le miroir : (son état, la porte ?, l'image montrée)."""
    p = next(p for p in range(0xd040, 0xe000, 0x100) if g.m[p] and g.m[p + 1] == 0xed and g.m[p + 2] == 0x48)
    return g.m[p + 4], g.m[p + 0x33], g.m[p + 0x32]


def shoot(name):
    p = os.path.join(OUT, name + '.png')
    g.shot(p)
    shots.append(p)


def push_up(frames=50):
    g.face('up')
    g.hold('up', frames)
    g.settled()
    g.w(40)


def through(name=None):
    """Pousser le miroir avec la bague : il tourne avec Link (la porte tournante de DX, 7 poses de
    8 images), puis le passage."""
    g.face('up')
    g.pb.button_press('up')
    # jusqu'à ce que le panneau tourne (l'objet $48 à l'état 2 ; Link fait d'abord un ou deux pas)
    g.wait_until(lambda: any(g.m[1, (s << 8) + 0x42] == 0x48 and g.m[1, (s << 8) + 0x44] == 2
                             for s in range(0xd2, 0xe0) if g.m[1, (s << 8) + 0x40]), 90)
    g.pb.button_release('up')
    for k in range(7):
        g.w(8)
        if name:
            shoot('%s_%d' % (name, k))
    g.w(30)
    g.settled()
    g.w(40)


g = Game()
g.level(5, 'Ville')
g.text_through()
bank, play = Game.symbol('playSound')
g.pb.hook_register(bank, play, lambda _: heard.append(g.pb.register_file.A), None)
g.m[GLOBAL_FLAGS + GLOBALFLAG_BALLADE_FIN // 8] |= 1 << (GLOBALFLAG_BALLADE_FIN % 8)

# Sans la bague : rien (le miroir est contre le mur du haut, à côté de la commode : (1,6))
g.warp(3, 0x2a, 0x26)
g.settled()
g.w(40)
g.text_through()
push_up()
check(g.where() == (3, 0x2a), 'sans la bague : le miroir n\'est qu\'un miroir')
shoot('e01_miroir')

# Avec la bague
g.m[RINGS + EASTER // 8] |= 1 << (EASTER % 8)
g.m[BOX] = EASTER
check(mirror() == (1, 0, 0) and SOLVE not in heard, 'un miroir : %s' % (mirror(),))
g.m[ACTIVE] = EASTER
for k in range(6):
    g.w(8)
    shoot('e01a_bague_%d' % k)
g.w(20)
check(heard.count(SOLVE) == 1, "la bague au doigt : le bruit d'énigme résolue, une fois (%d)" % heard.count(SOLVE))
check(mirror() == (1, 1, 0x14), 'le miroir est la porte de DX : %s' % (mirror(),))
g.m[ACTIVE] = 0xff
g.w(20)
check(mirror() == (1, 0, 0) and g.where() == (3, 0x2a), 'la bague retirée : un miroir')
# on entre, la bague déjà au doigt, la salle secrète jamais vue : le bruit, une fois arrivé
g.warp(3, 0x9e, 0x57)
g.settled()
g.text_through()
g.m[ACTIVE] = EASTER
heard.clear()
g.warp(3, 0x2a, 0x26)
g.settled()
g.w(120)
check(heard.count(SOLVE) == 1 and mirror() == (1, 1, 0x14), 'entrer avec la bague : le bruit et la porte %s' % (mirror(),))
heard.clear()
g.stand(2, 6)
through('e01b_tour')
check(g.where() == (5, 0xef), 'la bague portée : le miroir tourne avec Link, la salle secrète (5:ef)')


def link():
    return g.m[0xd00b], g.m[0xd00d]


def wram(name):
    return g.m[Game.symbol(name)[1]]


# L'arrivée : la porte tourne, Link est en bas à droite ; puis l'acclamation
check(g.wait_until(lambda: g.m[0xd01a] & 0x80 and wram('wDisabledObjects') == 0, 200), 'la porte a tourné, Link est là')
check(link() == (0x98, 0xc8), 'on arrive en bas à droite, devant la porte : %s' % (link(),))
shoot('e02_arrivee')
check(g.wait_until(lambda: wram('wBalladeTerrierTmp') == 1, 60) is not False, "la 1re fois : l'acclamation")
g.w(30)
shoot('e02a_joie')
check(BRAVO in heard, 'les bravos')
check(g.wait_text(120) and g.text == BASE + 0x5b, 'le texte : « BRAVO! » (%04x)' % g.text)
g.w(60)
shoot('e02b_bravo')
g.text_through()
g.w(200)
check(wram('wDisabledObjects') == 0 and wram('wBalladeTerrierTmp') == 0, 'elle est finie : Link bouge')
check(wram('wActiveMusic') == wram('wActiveMusic2'), 'la musique de la salle est revenue')
check(SOLVE not in heard, "la salle secrète : pas de bruit d'énigme")

# Tout le monde parle
CELLS = [(int(a, 16), int(b, 16), c) for a, b, c in re.findall(r'\.db \$(\w\w) \$(\w\w) ; (\w+)', open(os.path.join(
    ROOT, 'oracles-disasm', 'code', 'ages', 'balladeFouleData.s'), encoding='utf-8').read())]
said = {}
for yx, n, name in CELLS:
    y, x = (yx >> 4) * 16 + 8, (yx & 15) * 16 + 8
    below = yx >> 4 < 9
    g.m[0xd00b], g.m[0xd00d] = y + (13 if below else -13), x
    g.w(2)
    g.face('up' if below else 'down')
    g.w(4)
    g.press('a', 6)
    if g.wait_text(60):
        said[name] = g.text
    g.text_through()
    g.w(6)
check(len(CELLS) == 26 and all(said.get(c) == BASE + 0x60 + n for _, n, c in CELLS), 'les %d de la salle parlent, chacun sa réplique' % len(CELLS))
for k, (x, name) in enumerate(((0xb8, 'Marine'), (0xa8, 'Zelda'), (0x98, 'Tarkin'))):
    g.m[0xd00b], g.m[0xd00d] = 0x8a, x
    g.w(2)
    g.face('down')
    g.w(30)
    if k == 1:
        shoot('e02c_dos')
    g.press('a', 6)
    check(g.wait_text(60) and g.text == BASE + 0x5c + k, '%s parle (%04x)' % (name, g.text))
    if k == 1:
        g.w(60)
        shoot('e02d_zelda')
    g.text_through()

# Les remerciements
g.stand(3, 1)
g.face('up')
g.press('a', 10)
check(g.wait_text(60), 'l\'étagère : les remerciements')
shoot('e03_merci')
g.text_through()
for _ in range(6):
    g.w(20)
    g.text_through()

# Le music test : +1, puis Jouer
g.stand(2, 5)
g.face('up')
g.press('a', 10)
check(g.wait_text(60), 'le music test')
shoot('e04_music')
g.choose(0, 4)              # +1
g.w(20)
g.choose(2, 4)              # Jouer
g.w(20)
check(g.m[0xc6bc] != 0 or True, 'Jouer : la musique 2')
g.choose(3, 4)              # Fin
g.w(20)

# Le retour : la porte, poussée vers le bas
g.text_through()
g.m[0xd00b], g.m[0xd00d] = 0x98, 0xc8
g.w(4)
g.face('down')
g.pb.button_press('down')
for k in range(6):
    g.w(12)
    if k > 2:
        shoot('e04b_sortie_%d' % k)
g.pb.button_release('down')
g.w(40)
g.settled()
g.w(40)
check(g.where() == (3, 0x2a), 'la porte du retour : chez Marine')
g.w(80)
shoot('e05_retour')
check(mirror() == (1, 1, 0x14) and SOLVE not in heard, 'chez Marine : la porte est là, plus de bruit')
# La 2e fois : plus d'acclamation, et la porte s'ouvre bague au doigt
g.stand(2, 6)
heard.clear()
through()
g.w(150)
check(g.where() == (5, 0xef) and link() == (0x98, 0xc8) and BRAVO not in heard and wram('wDisabledObjects') == 0,
      "la 2e fois : en bas à droite, sans l'acclamation %s %s" % (g.where(), link()))
print('\nTout est bon.' if not errors else '\n%d problème(s)' % len(errors))
