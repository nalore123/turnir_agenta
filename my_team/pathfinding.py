from collections import deque
from config import *
"""
traženje puta: BFS (pretraživanje u širinu)
-od agenta se širimo kao val: prvo polja udaljena 1, pa 2, pa 3...
-prvi put kad dođemo do cilja, to je sigurno najkraći put
-zidove znamo iz baze znanja, a polja koja još nismo vidjeli smatramo prohodnima
-kad agent otkrije novi zid, sljedeći BFS ga zaobiđe
"""

def is_free(baza, p):
    #može li se stati na polje p
    x, y = p
    if not (0 < x < WIDTH - 1 and 0 < y < HEIGHT - 1):
        return False#rub mape je uvijek zid
    if p in baza.walls:
        return False#poznati zid
    if p == baza.own_flag:
        return False#kroz svoju zastavu ne možemo proći
    return True#prazno ili neviđeno -> pretpostavimo da je prolazno

def bfs(baza, start, goals):
    #vraća smjer prvog koraka prema najbližem cilju, ili None ako puta nema
    if start in goals:
        return None#već smo na cilju
    queue = deque([start])#polja koja tek trebamo obraditi
    came_from = {start: None}#odakle smo došli u svako polje
    while queue:
        p = queue.popleft()#uzmi najbliže neobrađeno polje
        if p in goals:
            while came_from[p] != start:#vraćaj se unatrag do polja odmah do starta
                p = came_from[p]
            for name, (dx, dy) in DIRECTIONS.items():#koji smjer vodi na to polje
                if (start[0] + dx, start[1] + dy) == p:
                    return name
        for name, (dx, dy) in DIRECTIONS.items():
            n = (p[0] + dx, p[1] + dy)#susjed
            if n not in came_from and (n in goals or is_free(baza, n)):#cilj je uvijek dopušten
                came_from[n] = p
                queue.append(n)
    return None#nema puta

def distance_map(baza, goals):
    #BFS unatrag: krene od svih ciljeva odjednom i za svako polje zapiše koliko je koraka do najbližeg cilja
    dist = {}
    queue = deque()
    for g in goals:
        dist[g] = 0#ciljevi su udaljeni 0
        queue.append(g)
    while queue:
        p = queue.popleft()
        for name, (dx, dy) in DIRECTIONS.items():
            n = (p[0] + dx, p[1] + dy)
            if n not in dist and is_free(baza, n):
                dist[n] = dist[p] + 1#susjed je jedan korak dalje
                queue.append(n)
    return dist