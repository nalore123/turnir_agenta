# Ivano Komadina, Lorena Kosić

from config import *
from baza_znanja import BazaZnanja
from pathfinding import distance_map, is_free
import random

"""
agent s bazom znanja, traženjem puta (BFS) i borbom (pametno kretanje i izmicanje metcima)

moduli:
-baza_znanja.py: zajednička karta tima (zidovi, viđena polja, zastave, kandidati za njihovu zastavu,
 neprijatelji viđeni u zadnja 2 koraka, provjera linije pucanja, metci i zaključivanje o njihovom smjeru)
-pathfinding.py: BFS do najbližeg cilja i karta udaljenosti (BFS unatrag od ciljeva do svakog polja)
-agent.py: odluke agenta

agent u svakom koraku radi:
1.upiše ono što vidi u zajedničku bazu znanja i od nje dobije opasna polja (gdje će metak pogoditi)
2.ako može pucati i ima municije, a u nekom smjeru vidi neprijatelja prije zida, puca u tom smjeru
  (osim ako metak leti na agenta, tada prvo izmiče)
3.ako ima 1 HP, a naša zastava je blizu, vraća se liječiti dok ne ozdravi
4.izabere cilj:
  -ako nosi njihovu zastavu, ide kući do naše zastave
  -ako se liječi, ide do najbližeg polja za liječenje
  -ako zna gdje je njihova zastava, ide do nje
  -inače traži zastavu: najbliži kandidat, a ako ih nema, neviđeno polje na njihovoj polovici
5.svaki mogući potez (stani, gore, dolje, lijevo, desno) ocijeni bodovima i izabere najbolji:
  --10 po koraku udaljenosti do cilja
  --500 ako će metak pogoditi to polje
  --25 ako je polje u liniji s neprijateljem, a agent nije spreman pucati
  -+4 ako je polje u liniji s neprijateljem, a agent je spreman (može pucati, ima municije i barem 2 HP)
  -mali slučajni dodatak razbija izjednačenja

čitanje vidnog polja:
-visible_world je mreža 9x9, visible_world[y][x] (prvo red, pa stupac)
-naš je agent uvijek u sredini, na [4][4]
-k-to polje u smjeru (dx, dy) je visible_world[4 + dy*k][4 + dx*k]

boja se koristi samo da se odredi tko je neprijatelj, a strana mape iz položaja naše zastave,
pa agent radi isto kao plavi i kao crveni i na bilo kojoj veličini mape

rezultati (50 mapa, svaka s obje strane, osim gdje piše drugačije):
-protiv random agenta: 60/60 pobjeda (30 mapa)
-pametno kretanje protiv verzije bez borbe: 93/100
-izmicanje metcima protiv verzije bez izmicanja: 74 pobjede, 25 neriješenih, 1 poraz
"""
HEAL_DISTANCE = 8#liječi se samo ako je naša zastava ovoliko blizu (parametar strategije)

class Agent:
    def __init__(self, color, index):
        self.color = color
        self.index = index
        self.steps = 0#koliko je puta pozvan update
        enemy = "red" if color == "blue" else "blue"
        self.enemy_tiles = (ASCII_TILES[f"{enemy}_agent"], ASCII_TILES[f"{enemy}_agent_f"])#neprijatelj bez zastave(r) i sa zastavom(R) ili b/B ako smo crveni
        self.retreating = False#True dok se agent vraća liječiti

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
        baza.observe(visible_world, position, self.steps)
        danger = baza.bullet_danger()

        if can_shoot and ammo > 0 and position not in danger:#ako metak leti na nas, prvo izmakni
            direction = self.find_target(visible_world)
            if direction:
                baza.record_shot(position, direction)#zapamti naš metak
                return "shoot", direction

        home = abs(position[0] - baza.own_flag[0]) + abs(position[1] - baza.own_flag[1])#udaljenost do naše zastave
        if hp <= 1 and home <= HEAL_DISTANCE:
            self.retreating = True#ranjen sam, a dom je blizu -> idi se liječiti
        elif hp == AGENT_MAX_HP:
            self.retreating = False#ozdravio -> natrag u akciju

        if holding_flag:
            goals = {baza.own_flag}#nosimo zastavu -> idi kući
        elif self.retreating:
            goals = baza.heal_tiles()#liječenje -> idi do najbližeg polja za liječenje
        elif baza.enemy_flag is not None:
            goals = {baza.enemy_flag}#znamo gdje je zastava -> idi tamo
        else:
            goals = baza.exploration_goals()#ne znamo -> traži (kandidati ili rezerva)
        
        return self.choose_move(baza, position, goals, can_shoot and ammo > 0 and hp >= 2, danger)

    def choose_move(self, baza, position, goals, ready, danger):
        #ocijeni svaki mogući potez bodovima i izaberi najbolji
        #ready = možemo pucati i imamo dovoljno HP-a da prihvatimo dvoboj
        dist = distance_map(baza, goals)
        enemies = baza.recent_enemies(self.steps)
        options = [("", "", position)]#opcija: ostani na mjestu
        for name, (dx, dy) in DIRECTIONS.items():
            p = (position[0] + dx, position[1] + dy)
            if is_free(baza, p) or p in goals:
                options.append(("move", name, p))
        best, best_score = ("", ""), None
        for action, direction, p in options:
            score = -10 * dist.get(p, 1000)#bliže cilju = bolje (1000 = nema puta)
            if p in danger:
                score -= 500#metak će pogoditi to polje -> skoro nikad ne idi tamo
            for e in enemies:
                if baza.clear_line(p, e):#na tom polju smo u liniji s neprijateljem
                    score += 4 if ready else -25#spremni -> malo bolje, nespremni -> jako loše
            score += random.random() * 0.5#mali slučajni dodatak razbija izjednačenja
            if best_score is None or score > best_score:
                best, best_score = (action, direction), score
        return best

    def terminate(self, reason):
        pass