import csv

# ================= CONFIG =================

ALPHABET = [c for c in "ABCDEFGHJKLMNOPQRSTUVWXYZ"]  # sans I, O

PAIRES_INTERDITES = {
    "SS", "WW", "KK", "NS", "SA", "SD",
    "PD", "PQ", "CU", "FU", "FD",
    "FN", "RN", "GA", "GF", "GS"
}

FIN_PREMIERE = "HH"
FIN_NUMERO = 983
FIN_DERNIERE = "NK"

OUTPUT_FILE = "plaques_siv_jusqua_HH_983_NK.csv"

# ================= LOGIQUE =================

def paire_valide(paire: str) -> bool:
    return paire not in PAIRES_INTERDITES

def avant_ou_egal(p1, n, p2):
    if p1 < FIN_PREMIERE:
        return True
    if p1 > FIN_PREMIERE:
        return False
    # p1 == FIN_PREMIERE
    if n < FIN_NUMERO:
        return True
    if n > FIN_NUMERO:
        return False
    # n == FIN_NUMERO
    return p2 <= FIN_DERNIERE

# ================= GENERATION =================

count = 0  # compteur explicite

with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    # Ajouter le champ id
    writer.writerow(["id", "plaque"])

    for l1 in ALPHABET:
        for l2 in ALPHABET:
            debut = l1 + l2
            if not paire_valide(debut):
                continue

            for num in range(1000):
                for l3 in ALPHABET:
                    for l4 in ALPHABET:
                        fin = l3 + l4
                        if not paire_valide(fin):
                            continue

                        if not avant_ou_egal(debut, num, fin):
                            continue

                        count += 1  # incrément du compteur
                        plaque = f"{debut}-{num:03d}-{fin}"
                        # Écrire id et plaque dans le CSV
                        writer.writerow([count, plaque])

print("✅ Génération terminée :", OUTPUT_FILE)
print("Nombre total de plaques générées =", count)
