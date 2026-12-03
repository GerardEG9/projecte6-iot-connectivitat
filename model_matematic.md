# Projecte 6 — Model matemàtic

Optimització de la connectivitat d'una xarxa IoT agrícola (LoRaWAN).
És el mateix model que la secció 3 de l'informe.

## 1. El problema en paraules

Una finca de 2 km × 2 km té 120 dispositius (100 sensors de sòl i 20 estacions meteorològiques) que envien mesures per ràdio. Perquè les dades arribin al servidor, cada dispositiu necessita una passarel·la (antena) a prop. Hi ha 8 llocs on es pot instal·lar una passarel·la, però només hi ha pressupost per a 3, i cada passarel·la pot atendre una quantitat limitada de missatges.

**Pregunta:** a quins 3 llocs posem les passarel·les, i quin dispositiu es connecta a quina, perquè quedin connectats el màxim de dispositius possible?

## 2. Conjunts

| Símbol | Què és | Mida |
|---|---|---|
| I | Dispositius, numerats i = 1, …, n | n = 120 |
| J | Ubicacions candidates, numerades j = 1, …, m | m = 8 |

## 3. Paràmetres (el que sabem; són dades fixes)

| Símbol | Significat | Valor |
|---|---|---|
| d_ij | Distància entre el dispositiu i i la ubicació j (m) | Es calcula amb les coordenades |
| R | Abast d'una passarel·la (m) | 800 |
| a_ij | 1 si d_ij ≤ R (el dispositiu i arriba a la ubicació j); 0 si no | Es calcula a partir de d_ij i R |
| t_i | Trànsit del dispositiu i (missatges/hora) | 6 (sensor de sòl) o 12 (estació) |
| T | Capacitat d'una passarel·la (missatges/hora) | 300 |
| K | Nombre màxim de passarel·les | 3 |
| w_i | Importància del dispositiu i | 1 (sensor de sòl) o 2 (estació) |

## 4. Variables de decisió (el que el model ha de trobar)

- **y_j** = 1 si s'instal·la una passarel·la a la ubicació j; 0 si no. N'hi ha 8.
- **x_ij** = 1 si el dispositiu i es connecta a la passarel·la de la ubicació j; 0 si no. N'hi ha 120 · 8 = 960.

Total: 968 variables, totes binàries.

## 5. Funció objectiu

    maximitzar  Z = Σ_{i∈I} Σ_{j∈J} w_i · x_ij

Cada connexió feta (x_ij = 1) suma la importància del dispositiu. Z és, doncs, el nombre de dispositius connectats, comptant doble les estacions. El valor màxim imaginable és 100·1 + 20·2 = 140 (tots connectats).

## 6. Restriccions

**(R1) Una sola connexió per dispositiu**

    Σ_{j∈J} x_ij ≤ 1        per a cada i ∈ I        (120 restriccions)

Un dispositiu es connecta a una passarel·la o a cap. Sense això, un mateix dispositiu podria sumar diverses vegades a Z. És "≤" i no "=" perquè acceptem que algun dispositiu quedi sense connexió.

**(R2) Només a passarel·les instal·lades i a l'abast**

    x_ij ≤ a_ij · y_j        per a cada i ∈ I, j ∈ J        (960 restriccions)

Si no hi ha passarel·la a j (y_j = 0) o el dispositiu és massa lluny (a_ij = 0), la part dreta val 0 i obliga x_ij = 0. Només quan totes dues valen 1 la connexió és possible.

**(R3) Capacitat de trànsit de cada passarel·la**

    Σ_{i∈I} t_i · x_ij ≤ T · y_j        per a cada j ∈ J        (8 restriccions)

La suma dels missatges/hora dels dispositius connectats a j no pot passar de 300. És la restricció que gestiona el trànsit de la xarxa.

**(R4) Pressupost**

    Σ_{j∈J} y_j ≤ K        (1 restricció)

Com a màxim 3 passarel·les.

**(R5) Variables binàries**

    x_ij ∈ {0, 1},  y_j ∈ {0, 1}

No es pot instal·lar mitja passarel·la ni connectar mig dispositiu.

Total: 1089 restriccions (sense comptar R5).

## 7. Tipus de problema

- La funció objectiu i totes les restriccions són **lineals** (sumes de variables multiplicades per constants).
- Totes les variables són **binàries**.

És un problema de **programació lineal entera binària**. A la literatura es coneix com a *maximal covering location problem* amb capacitats: triar on posar un nombre limitat d'instal·lacions per cobrir la màxima demanda.

## 8. Comprovació amb un exemple petit

Dades: 6 dispositius, tots amb w = 1 i t = 1; 3 ubicacions amb T = 3; K = 2.
Abast: la ubicació 1 arriba als dispositius {1, 2, 3, 4}; la 2 als {3, 4, 5}; la 3 als {5, 6}.

| Passarel·les triades | Millor assignació | Z |
|---|---|---|
| 1 i 2 | passarel·la 1: {1, 2, 3}; passarel·la 2: {4, 5} | 5 |
| 1 i 3 | passarel·la 1: tres de {1, 2, 3, 4}; passarel·la 3: {5, 6} | 5 |
| 2 i 3 | passarel·la 2: {3, 4}; passarel·la 3: {5, 6} | 4 |

**Òptim: Z = 5.** Amb les ubicacions 1 i 3 tots sis dispositius són a l'abast, però la passarel·la 1 només en pot atendre 3 dels 4 que té a prop: la capacitat (R3) fa perdre un dispositiu. Sense R3 sortiria Z = 6.

## 9. Variant: cobertura total

Pregunta inversa: quantes passarel·les calen com a mínim per connectar **tots** els dispositius?

    minimitzar  Σ_{j∈J} y_j
    subjecte a  Σ_{j∈J} x_ij = 1        per a cada i   (tothom connectat)
                R2, R3 i R5 com abans   (sense R4)

A diferència del model principal, aquest pot **no tenir solució**: n'hi ha prou que un dispositiu no tingui cap ubicació a l'abast.

## 10. Simplificacions assumides

- L'abast és de tot o res: dins de 800 m hi ha connexió perfecta i fora no n'hi ha gens. A la realitat el senyal es degrada de mica en mica i depèn dels obstacles.
- La xarxa és estàtica: els dispositius no es mouen i el trànsit és constant.
- No es modelen les interferències entre dispositius ni el consum de bateria.
- Totes les passarel·les tenen la mateixa capacitat i el mateix cost.
