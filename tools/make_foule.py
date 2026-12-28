"""La salle secrète de l'île de Marine (5:ef) : tout le monde y est (Denis, 28/12/2026 : « mets tous les
PNJ rencontrés, et Tarkin, Zelda et Marine dans cette salle si possible ! »).

La console n'affiche que 40 sprites (10 par ligne) : la foule et les monstres du bestiaire sont peints
dans le décor, une brique chacun, immobiles ; la salle a son décor à elle, le $7a, copie du $2b (les
intérieurs). Marine, Zelda et Tarkin, animés, sont de vrais personnages (code/ages/balladeFoule.s).
Pas de doublons (Denis) : beaucoup d'habitants des îles ont le même dessin (le garçon : neuf fois !), un
seul vient par dessin.

art/foule.png : une case de 16 x 16 par personnage (leurs sprites du jeu, tels quels) ; noir = le
tapis, puis les couleurs 1 à 3.

Écrit : le décor $7a (gfx_tileset7a.png, tilesetMappings7a.bin, tilesetCollisions7a.bin), et
code/ages/balladeFouleData.s (qui est où). Vérifie la salle (story/salles/ile_marine.txt) et ses
couleurs (paletteDataFoule, paletteData.s).
Lancé par build.sh. Usage : python tools/make_foule.py [APERÇU.png]
"""
import os
import re
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_maison_ile import DISASM, ROOT  # noqa: E402

SOURCE, DECOR = 0x2b, 0x7a
# les cases d'art/foule.png, dans l'ordre, et leur palette (5 bleu, 6 rouge, 7 orange)
CELLS = [('aubergiste', 5), ('pinceau', 6), ('noe', 5), ('bonnet', 7), ('gaspard', 5), ('marchand', 5),
         ('lila', 6), ('heloise', 7), ('bulle1', 5), ('bulle2', 5), ('facteur', 6), ('brasia', 6),
         ('beche', 5), ('sonneur', 6), ('roi', 5), ('tic', 7), ('meunier', 7), ('fee', 5), ('lynel', 6),
         ('darknut', 6), ('moblin', 6), ('stalfos', 5), ('octorok', 6), ('ghini', 6), ('rope', 7),
         ('keese', 5)]
MONSTERS = 8                # (les derniers : ils disent tous la même chose)
# La salle, 15 x 11 : le nom d'une case, ou une brique du décor $2b
ROOM = '''
b8 b0 b0 b0 b0 b0 b0 b0 b0 b0 b0 b0 b0 b0 b9
b3 6a 5a a0 a0 1c a0 a0 a0 1c a0 a0 6a 5a b1
b3 6b 6c a0 a0 a0 a0 a0 a0 a0 a0 a0 6b 6c b1
b3 a0 aubergiste tapis pinceau tapis tapis roi tapis tapis facteur tapis sonneur a0 b1
b3 a0 tapis marchand tapis noe tapis fee tapis lila tapis tic tapis a0 b1
b3 a0 a0 a0 a0 a0 a0 a0 a0 a0 a0 a0 a0 a0 b1
b3 a0 bonnet tapis brasia tapis tapis tapis tapis tapis bulle1 bulle2 tapis a0 b1
b3 a0 tapis meunier tapis tapis gaspard heloise tapis beche tapis tapis tapis a0 b1
b3 a0 a0 a0 a0 a0 a0 a0 a0 a0 a0 a0 a0 a0 b1
b3 lynel darknut moblin stalfos octorok ghini rope keese tapis tapis tapis tapis a0 b1
ba b2 b2 b2 b2 b2 b2 b2 b2 b2 b2 b2 b2 b2 bb
'''
# les briques sans effet dans une salle d'intérieur (ni pot, ni trou, ni glace... : data/ages/tile_properties)
POOL = [*range(0x8b, 0xa0), *range(0xa1, 0xae), *range(0xc5, 0xda)]
RUG = (13, 6, 15)           # le tapis, sous les pieds
PEOPLE = {p: [RUG, (0, 0, 0), c, (31, 26, 17)] for p, c in ((5, (3, 16, 31)), (6, (31, 1, 5)), (7, (31, 15, 1)))}


def palettes():
    """Les palettes 2 à 7 : les trois premières sont celles du décor $2b (paletteData5600)."""
    data = open(os.path.join(DISASM, 'data', 'ages', 'paletteData.s'), encoding='utf-8').read()

    def read(name):
        text = data.split('\n%s:' % name)[1]
        return [tuple(int(v, 16) for v in m) for m in re.findall(r'm_RGB16 \$(\w+) \$(\w+) \$(\w+)', text)[:24]]
    base = read('paletteData5600')[:12]
    want = base + [c for p in (5, 6, 7) for c in PEOPLE[p]]
    if '\npaletteDataFoule:' not in data or read('paletteDataFoule') != want:
        sys.exit('foule : paletteDataFoule (paletteData.s) doit être\n' + '\n'.join(
            '\tm_RGB16 $%02x $%02x $%02x' % c for c in want))
    return {p + 2: want[p * 4:p * 4 + 4] for p in range(6)}


def main():
    lay = os.path.join(DISASM, 'tileset_layouts_expanded', 'ages', 'tileset%s%02x.bin')
    path = os.path.join(DISASM, 'gfx', 'ages', 'gfx_tileset%02x.png')
    original = Image.open(path % SOURCE)
    source = original.convert('L')
    maps = bytearray(open(lay % ('Mappings', SOURCE), 'rb').read())
    cols = bytearray(open(lay % ('Collisions', SOURCE), 'rb').read())
    grid = [line.split() for line in ROOM.strip().split('\n')]
    assert len(grid) == 11 and all(len(r) == 15 for r in grid)
    names = [n for n, _ in CELLS]
    placed = [c for r in grid for c in r if c in names]
    bricks = dict(zip(names, POOL), tapis=POOL[len(names)])
    assert sorted(placed) == sorted(names), 'il manque %s' % (set(names) - set(placed))

    # le décor $7a : les tuiles des briques de la salle d'abord, puis la foule, d'un bloc
    gfx, moved, count = Image.new('L', source.size, 255), {}, 0

    def put(n, pixels):
        for i, v in enumerate(pixels):
            gfx.putpixel((n % 16 * 8 + i % 8, n // 16 * 8 + i // 8), v)
    for mt in sorted({int(c, 16) for r in grid for c in r if c not in bricks}):
        for q in range(4):
            if maps[mt * 8 + 4 + q] & 0x08:
                n = maps[mt * 8 + q] ^ 0x80
                if n not in moved:
                    moved[n] = count
                    put(count, [source.getpixel((n % 16 * 8 + i % 8, n // 16 * 8 + i // 8)) for i in range(64)])
                    count += 1
                maps[mt * 8 + q] = moved[n] ^ 0x80
    art = Image.open(os.path.join(ROOT, 'art', 'foule.png')).convert('L')
    assert art.size == (16 * len(CELLS), 16)
    for i, (name, pal) in enumerate(CELLS):
        mt = bricks[name]
        cols[mt] = 0x0f
        for q in range(4):
            put(count, [255 - art.getpixel((i * 16 + q % 2 * 8 + p % 8, q // 2 * 8 + p // 8)) for p in range(64)])
            maps[mt * 8 + q] = count ^ 0x80
            maps[mt * 8 + 4 + q] = 0x08 | pal
            count += 1
    # le tapis : on marche dessus
    put(count, [255] * 64)
    cols[bricks['tapis']] = 0
    maps[bricks['tapis'] * 8:bricks['tapis'] * 8 + 8] = [count ^ 0x80] * 4 + [0x08 | 5] * 4
    count += 1
    assert count <= 256, 'foule : %d tuiles' % count

    rows = [' '.join('%02x' % (bricks[c] if c in bricks else int(c, 16)) for c in r) for r in grid]
    colors = palettes()
    if len(sys.argv) > 1:
        im = Image.new('RGB', (240, 176))
        for r in range(22):
            for c in range(30):
                mt = int(rows[r // 2].split()[c // 2], 16)
                q = r % 2 * 2 + c % 2
                n, f = maps[mt * 8 + q] ^ 0x80, maps[mt * 8 + 4 + q]
                for y in range(8):
                    for x in range(8):
                        v = gfx.getpixel((n % 16 * 8 + (7 - x if f & 0x20 else x), n // 16 * 8 + (7 - y if f & 0x40 else y)))
                        im.putpixel((c * 8 + x, r * 8 + y), tuple(k * 255 // 31 for k in colors[max(2, f & 7)][3 - v // 85]))
        im.resize((720, 528), 0).save(sys.argv[1])
        print('\n'.join(rows))
        return
    text = open(os.path.join(ROOT, 'story', 'salles', 'ile_marine.txt'), encoding='utf-8').read()
    if text.split('salle 5:ef decor %02x\n' % DECOR)[-1].split('\n')[:11] != rows:
        sys.exit('foule : la salle 5:ef decor %02x (story/salles/ile_marine.txt) doit être\n' % DECOR + '\n'.join(rows))
    out = gfx.convert('P')
    out.putpalette(original.getpalette())
    out.putdata([{255: 0, 170: 1, 85: 2, 0: 3}[v] for v in gfx.tobytes()])
    out.save(path % DECOR)
    open(lay % ('Mappings', DECOR), 'wb').write(maps)
    open(lay % ('Collisions', DECOR), 'wb').write(cols)

    head = '; Généré par tools/make_foule.py (ne pas modifier à la main) : la foule de la salle secrète'
    where = {c: r * 16 + x for r, line in enumerate(grid) for x, c in enumerate(line)}
    L = [head, '', "; La case de chacun (yx), et son texte (TX_5c60 et la suite) ; Bulle a deux cases", 'fouleCells:']
    n = 0
    for name in names:
        L += ['\t.db $%02x $%02x ; %s' % (where[name], n, name)]
        n += name != 'bulle1' and name not in names[-MONSTERS:]
    L += ['\t.db $ff']
    with open(os.path.join(DISASM, 'code', 'ages', 'balladeFouleData.s'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(L) + '\n')
    print('foule : %d habitants et %d monstres, %d tuiles, dans le décor %02x' % (n, MONSTERS, count, DECOR))


if __name__ == '__main__':
    main()
