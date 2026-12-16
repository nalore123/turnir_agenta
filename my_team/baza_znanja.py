from config import *
"""
baza znanja: zajednička karta cijelog tima
-svaki agent upisuje ono što vidi, a svi čitaju zajedničku sliku
-pozicije su apsolutne (x, y), a ne relativne kao u visible_world
-pretvorba: x = position_x + (stupac - 4), y = position_y + (red - 4)
"""
class BazaZnanja:
    def __init__(self, color):
        enemy = "red" if color == "blue" else "blue"
        self.own_flag_tile = ASCII_TILES[f"{color}_flag"]#naša zastava ({ ili })
        self.enemy_flag_tile = ASCII_TILES[f"{enemy}_flag"]#njihova zastava
        self.walls = set()#pozicije (x, y) svih zidova koje smo vidjeli
        self.seen = set()#sva polja koja je netko od nas vidio
        self.own_flag = None#None = još ne znamo
        self.enemy_flag = None
        self.flag_candidates = None#polja gdje njihova zastava još može biti

    def observe(self, visible_world, position):
        c = AGENT_VISION_RANGE
        visible = set()#polja koja vidimo u OVOM pogledu
        for red, row in enumerate(visible_world):
            for stupac, tile in enumerate(row):
                if tile == ASCII_TILES["unknown"]:
                    continue
                x = position[0] + (stupac - c)
                y = position[1] + (red - c)
                self.seen.add((x, y))
                visible.add((x, y))
                if tile == ASCII_TILES["wall"]:
                    self.walls.add((x, y))
                elif tile == self.own_flag_tile:
                    if self.own_flag is None:#prvi put vidimo našu zastavu
                        self.own_flag = (x, y)
                        self.set_flag_candidates()
                elif tile == self.enemy_flag_tile:
                    self.enemy_flag = (x, y)
        if self.flag_candidates is not None:
            self.flag_candidates -= visible#vidjeli smo ta polja i zastave nema -> prekriži

    def set_flag_candidates(self):
        #njihova zastava je na suprotnoj strani od naše (pravila iz tournament.py)
        if self.own_flag[0] < WIDTH / 2:#naša je lijevo -> njihova je desno
            stupci = range(WIDTH - 6, WIDTH - 3)#WIDTH-6, WIDTH-5, WIDTH-4
        else:
            stupci = range(3, 6)#3, 4, 5
        redovi = range(4, HEIGHT - 4)#od 4 do HEIGHT-5
        self.flag_candidates = {(x, y) for x in stupci for y in redovi}

    def exploration_goals(self):
        #kamo ići tražiti njihovu zastavu
        if self.flag_candidates:#ima još kandidata -> traži među njima
            return self.flag_candidates
        #rezerva: sva neviđena polja na njihovoj polovici mape
        if self.own_flag[0] < WIDTH / 2:#naša je lijevo -> njihova polovica je desno
            stupci = range(WIDTH // 2, WIDTH - 1)
        else:
            stupci = range(1, WIDTH // 2)
        return {(x, y) for x in stupci for y in range(1, HEIGHT - 1) if (x, y) not in self.seen}

    def heal_tiles(self):
        #polja na kojima se agent liječi: Manhattan udaljenost do naše zastave <= HEAL_RESUPPLY_RANGE
        fx, fy = self.own_flag
        r = HEAL_RESUPPLY_RANGE
        tiles = set()
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                if abs(dx) + abs(dy) <= r and (dx, dy) != (0, 0):#na samu zastavu ne možemo stati
                    p = (fx + dx, fy + dy)
                    if p not in self.walls:
                        tiles.add(p)
        return tiles