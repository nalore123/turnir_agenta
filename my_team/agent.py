# Ivano Komadina, Lorena Kosić

from config import *
from baza_znanja import BazaZnanja
from pathfinding import bfs
import random

"""
agent s bazom znanja i traženjem puta (BFS)

moduli:
-baza_znanja.py: zajednička karta tima (zidovi, viđena polja, zastave, kandidati za njihovu zastavu)
-pathfinding.py: BFS koji nalazi najkraći put do najbližeg cilja
-agent.py: odluke agenta

agent u svakom koraku radi:
1.upiše ono što vidi u zajedničku bazu znanja
2.ako može pucati i ima municije, a u nekom smjeru vidi neprijatelja prije zida, puca u tom smjeru
3.ako nosi njihovu zastavu, ide kući do naše zastave
4.ako zna gdje je njihova zastava, ide do nje
5.inače traži zastavu: ide do najbližeg kandidata, a ako ih nema, do neviđenog polja na njihovoj polovici
6.ako puta nema, pomakne se nasumično

čitanje vidnog polja:
-visible_world je mreža 9x9, visible_world[y][x] (prvo red, pa stupac)
-naš je agent uvijek u sredini, na [4][4]
-k-to polje u smjeru (dx, dy) je visible_world[4 + dy*k][4 + dx*k]

boja se koristi samo da se odredi tko je neprijatelj, a strana mape iz položaja naše zastave,
pa agent radi isto kao plavi i kao crveni i na bilo kojoj veličini mape

rezultat: protiv random agenta 60/60 pobjeda (30 mapa, svaka s obje strane)
"""
class Agent:
    def __init__(self, color, index):
        self.color = color
        self.index = index
        self.steps = 0#koliko je puta pozvan update
        enemy = "red" if color == "blue" else "blue"
        self.enemy_tiles = (ASCII_TILES[f"{enemy}_agent"], ASCII_TILES[f"{enemy}_agent_f"])#neprijatelj bez zastave(r) i sa zastavom(R) ili b/B ako smo crveni

    def find_target(self, visible_world):
        c = AGENT_VISION_RANGE#sredina, tj. naša pozicija
        for name, (dx, dy) in DIRECTIONS.items():
            for k in range(1, c + 1):#1, 2, 3, 4 polja daleko
                tile = visible_world[c + dy * k][c + dx * k]
                if tile in self.enemy_tiles:
                    return name#neprijatelj u liniji -> pucaj tamo
                if tile in (ASCII_TILES["wall"], ASCII_TILES["unknown"]):
                    break#zid blokira, idi na sljedeći smjer
        return None

    def update(self, visible_world, position, can_shoot, holding_flag, shared_knowledge, hp, ammo):
        self.steps += 1
        if "baza" not in shared_knowledge:#prvi agent koji dođe stvori bazu
            shared_knowledge["baza"] = BazaZnanja(self.color)
        baza = shared_knowledge["baza"]#svi agenti dobiju ISTI objekt
        baza.observe(visible_world, position)

        if can_shoot and ammo > 0:
            direction = self.find_target(visible_world)
            if direction:
                return "shoot", direction

        if holding_flag:
            goals = {baza.own_flag}#nosimo zastavu -> idi kući
        elif baza.enemy_flag is not None:
            goals = {baza.enemy_flag}#znamo gdje je zastava -> idi tamo
        else:
            goals = baza.exploration_goals()#ne znamo -> traži (kandidati ili rezerva)
        direction = bfs(baza, position, goals)
        if direction is not None:
            return "move", direction
        return "move", random.choice(list(DIRECTIONS))#nema puta -> nasumično

    def terminate(self, reason):
        pass