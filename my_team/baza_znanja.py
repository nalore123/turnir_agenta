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
        self.enemy_tiles = (ASCII_TILES[f"{enemy}_agent"], ASCII_TILES[f"{enemy}_agent_f"])#neprijatelj bez i sa zastavom
        self.enemies = {}#pozicija neprijatelja -> korak kad je zadnji put viđen
        self.step = 0#zadnji korak koji je baza obradila
        self.bullets = set()#metci viđeni u ovom koraku (naši i njihovi)
        self.bullets_prev = set()#njihovi metci iz prošlog koraka
        self.own_bullets = []#naši metci: (pozicija, smjer)

    def observe(self, visible_world, position, step):
        if step > self.step:#prvi agent u novom koraku -> "okreni stranicu"
            self.new_step(step)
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
                elif tile in self.enemy_tiles:
                    self.enemies[(x, y)] = step#zapamti gdje i kada smo ga vidjeli
                elif tile == ASCII_TILES["bullet"]:
                    self.bullets.add((x, y))#metak (još ne znamo je li naš ili njihov)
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

    def recent_enemies(self, step):
        #neprijatelji viđeni u zadnja 2 koraka, starije sightinge brišemo
        for p in [p for p, s in self.enemies.items() if step - s > 1]:
            del self.enemies[p]
        return list(self.enemies)

    def clear_line(self, a, b):
        #mogu li a i b pucati jedan na drugoga: isti red ili stupac, unutar dometa i bez zida između
        if a[0] != b[0] and a[1] != b[1]:
            return False#nisu u istom redu ni stupcu
        d = abs(a[0] - b[0]) + abs(a[1] - b[1])
        if d == 0 or d > AGENT_VISION_RANGE:
            return False#isto polje ili predaleko
        dx = (b[0] > a[0]) - (b[0] < a[0])#smjer od a prema b: -1, 0 ili 1
        dy = (b[1] > a[1]) - (b[1] < a[1])
        for k in range(1, d):#provjeri sva polja između
            if (a[0] + dx * k, a[1] + dy * k) in self.walls:
                return False#zid blokira
        return True

    def new_step(self, step):
        #počeo je novi korak: ovokoračni metci postaju prošlokoračni, a naše metke pomičemo
        self.bullets_prev = self.enemy_bullets()#zapamti njihove metke za usporedbu
        self.bullets = set()
        self.step = step
        moved = []
        for (x, y), (dx, dy) in self.own_bullets:
            p = (x + dx, y + dy)#naš metak se pomaknuo jedno polje
            if p not in self.walls and 0 < p[0] < WIDTH - 1 and 0 < p[1] < HEIGHT - 1:
                moved.append((p, (dx, dy)))#udario u zid -> više ga nema
        self.own_bullets = moved

    def record_shot(self, position, direction):
        #agent je upravo pucao: zapamti naš metak da ga ne bismo izbjegavali
        self.own_bullets.append((position, DIRECTIONS[direction]))

    def enemy_bullets(self):
        #svi viđeni metci osim naših
        own = {p for p, d in self.own_bullets}
        return self.bullets - own

    def bullet_danger(self):
        #polja na kojima bi agent bio pogođen ako tamo završi potez
        danger = set()
        prev_enemies = {p for p, s in self.enemies.items() if s == self.step - 1}#neprijatelji iz prošlog koraka
        for b in self.enemy_bullets():
            #1.metak je prošli korak bio jedno polje iza -> leti u tom smjeru
            dirs = [d for d in DIRECTIONS.values() if (b[0] - d[0], b[1] - d[1]) in self.bullets_prev]
            if not dirs:
                #2.novi metak: ispalio ga je neprijatelj koji je prošli korak stajao iza njega
                dirs = [d for d in DIRECTIONS.values() if (b[0] - d[0], b[1] - d[1]) in prev_enemies]
            if not dirs:
                #3.ne znamo smjer -> za svaki slučaj pretpostavi sve smjerove
                dirs = list(DIRECTIONS.values())
            danger.add(b)#opasno stati na metak
            for dx, dy in dirs:
                danger.add((b[0] + dx, b[1] + dy))#opasno stajati tamo kamo metak leti
        return danger