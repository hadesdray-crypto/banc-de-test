"""Lit un fichier de mémoire (format hprof standard) et compte les objets par classe : nombre et taille.
Usage : python3 histogramme.py fichier.hprof [n]"""
import struct
import sys
from collections import defaultdict


def lire(chemin, n=40):
    with open(chemin, "rb") as f:
        data = f.read()
    i = data.index(b"\0") + 1
    taille_id = struct.unpack(">I", data[i:i + 4])[0]
    i += 12
    fid = ">I" if taille_id == 4 else ">Q"

    def lid(p):
        return struct.unpack(fid, data[p:p + taille_id])[0]

    chaines = {}
    classe_nom = {}       # id objet classe -> id chaîne
    taille_inst = {}      # id classe -> taille d'instance
    compte = defaultdict(int)
    octets = defaultdict(int)
    tab_obj = defaultdict(int)
    tab_prim = defaultdict(int)
    TYPES = {2: taille_id, 4: 1, 5: 2, 6: 4, 7: 8, 8: 1, 9: 2, 10: 4, 11: 8}
    NOMS_PRIM = {4: "boolean[]", 5: "char[]", 6: "float[]", 7: "double[]", 8: "byte[]", 9: "short[]", 10: "int[]", 11: "long[]"}
    fin = len(data)
    while i < fin:
        tag = data[i]
        lng = struct.unpack(">I", data[i + 5:i + 9])[0]
        corps = i + 9
        if tag == 0x01:
            chaines[lid(corps)] = data[corps + taille_id:corps + lng].decode("utf-8", "replace")
        elif tag == 0x02:
            classe_nom[lid(corps + 4)] = lid(corps + 8 + taille_id)
        elif tag in (0x0C, 0x1C):
            p = corps
            fs = corps + lng
            while p < fs:
                st = data[p]
                p += 1
                if st == 0xFF:
                    p += taille_id
                elif st in (0x01,):
                    p += 2 * taille_id
                elif st in (0x02, 0x03):
                    p += taille_id + 8
                elif st in (0x04, 0x07, 0x8B, 0x8D, 0x8E, 0x89, 0x8A, 0x90):
                    p += taille_id + (8 if st == 0x8E else 0)
                elif st in (0x05,):
                    p += taille_id
                elif st == 0x06:
                    p += taille_id + 4
                elif st == 0x08:
                    p += taille_id + 8
                elif st == 0xFE:
                    p += 4 + taille_id
                elif st == 0xC3:  # tableau primitif « nul » (format Android)
                    p += taille_id + 4
                    nb = struct.unpack(">I", data[p:p + 4])[0]
                    p += 4 + 1
                elif st == 0x20:  # classe
                    cid = lid(p)
                    p += taille_id + 4 + 6 * taille_id
                    taille_inst[cid] = struct.unpack(">I", data[p:p + 4])[0]
                    p += 4
                    nc = struct.unpack(">H", data[p:p + 2])[0]
                    p += 2
                    for _ in range(nc):
                        t = data[p + 2]
                        p += 3 + TYPES[t]
                    ns = struct.unpack(">H", data[p:p + 2])[0]
                    p += 2
                    for _ in range(ns):
                        t = data[p + taille_id]
                        p += taille_id + 1 + TYPES[t]
                    ni = struct.unpack(">H", data[p:p + 2])[0]
                    p += 2 + ni * (taille_id + 1)
                elif st == 0x21:  # instance
                    cid = lid(p + taille_id + 4)
                    nb = struct.unpack(">I", data[p + 2 * taille_id + 4:p + 2 * taille_id + 8])[0]
                    compte[("i", cid)] += 1
                    octets[("i", cid)] += nb
                    p += 2 * taille_id + 8 + nb
                elif st == 0x22:  # tableau d'objets
                    nb = struct.unpack(">I", data[p + taille_id + 4:p + taille_id + 8])[0]
                    cid = lid(p + taille_id + 8)
                    compte[("o", cid)] += 1
                    octets[("o", cid)] += nb * taille_id
                    p += taille_id + 8 + taille_id + nb * taille_id
                elif st == 0x23:  # tableau primitif
                    nb = struct.unpack(">I", data[p + taille_id + 4:p + taille_id + 8])[0]
                    t = data[p + taille_id + 8]
                    compte[("p", t)] += 1
                    octets[("p", t)] += nb * TYPES[t]
                    p += taille_id + 9 + nb * TYPES[t]
                else:
                    print("sous-type inconnu", hex(st), "à", p, file=sys.stderr)
                    break
        i = corps + lng

    def nom(k):
        if k[0] == "p":
            return NOMS_PRIM.get(k[1], "?[]")
        n = chaines.get(classe_nom.get(k[1], 0), "?")
        return n + ("[]" if k[0] == "o" else "")

    res = defaultdict(lambda: [0, 0])
    for k in compte:
        r = res[nom(k)]
        r[0] += compte[k]
        r[1] += octets[k]
    return res


if __name__ == "__main__":
    res = lire(sys.argv[1])
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    total = sum(v[1] for v in res.values())
    print("TOTAL %d Ko" % (total // 1024))
    for nom, (c, o) in sorted(res.items(), key=lambda x: -x[1][1])[:n]:
        print("%10d Ko %9d  %s" % (o // 1024, c, nom))
    print("--- par nombre ---")
    for nom, (c, o) in sorted(res.items(), key=lambda x: -x[1][0])[:n]:
        print("%10d Ko %9d  %s" % (o // 1024, c, nom))
