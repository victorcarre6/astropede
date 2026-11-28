# PlantAI — Étage de puissance de la pompe

> Dernière mise à jour : **05:09**  
> Procédure de branchement : [`SCHEME.md`](SCHEME.md) · BOM et inventaire : [`HARDWARE.md`](HARDWARE.md) · contrat firmware : [`backend/esp/README.md`](../../backend/esp/README.md).

Le circuit qui laisse un GPIO de 3,3 V commander une pompe qu'il serait incapable d'alimenter, et ce que fait chacun de ses composants.

| Grandeur | Valeur | Conséquence |
|---|---|---|
| Ce que fournit `GPIO21` | 3,3 V, **~20 mA** | un signal, aucune puissance |
| Ce que consomme la pompe | 3–5 V, **~200 mA** (pointe ×2–3 au démarrage) | environ **10 à 30×** ce qu'un GPIO peut sortir |
| Type de commutation | **low-side** | c'est le retour de masse qui est commuté, pas l'alimentation |
| État au repos | pompe **OFF** | imposé matériellement par `R2`, pas par le firmware |

> [!tldr] Le principe en une phrase
> Le MOSFET se pilote en **tension** et non en courant : sa gate ne consomme quasiment rien, ce qui est exactement pourquoi un GPIO peut la commander alors qu'il ne pourrait jamais alimenter le moteur.

---

## Schéma complet

Deux alimentations distinctes, **une seule masse**. Le rail `+5 V` et le signal logique ne se rencontrent jamais : le GPIO ne touche que la gate du MOSFET.

```mermaid
flowchart LR
    PSU["Alim. 5 V >= 1 A"] --> FUSE["F1 · fusible 1 A"]
    FUSE --> RAIL["rail +5 V"]
    RAIL --> PUMP["M · pompe 3-5 V"]
    RAIL --> DIODE["D1 · 1N4007<br/>cathode au +"]
    RAIL --> CAPS["3 x 100 uF + 100 nF"]
    PUMP -- "(-) pompe" --> DRAIN["DRAIN"]
    DIODE -- "anode" --> DRAIN

    ESP["ESP32-S3"] -- "GPIO21" --> R1["R1 · 220 ohms"]
    R1 --> GATE["GATE"]
    GATE --- R2["R2 · 10 kohms"]
    DRAIN --> Q1["Q1 · MOSFET N logic-level"]
    GATE --> Q1
    Q1 -- "SOURCE" --> GND["GND commun"]
    R2 --> GND
    CAPS --> GND
    PSU -- "GND" --> GND
    ESP -- "GND" --> GND
```

### Câblage exact

```text
                                    F1 · 1 A
      ┌────────────┐ +5 V          ┌─────┐
      │  ALIM 5 V  ├───────────────┤ ═╪═ ├────┬────────┬──────────┬────────┐
      │   ≥ 1 A    │               └─────┘    │        │          │        │
      └─────┬──────┘                       (+)│     (K)│       (+)│        │
            │                             ┌───┴───┐   ─┴─        ═╪═      ═╪═
            │                             │   M   │    ▲  1N4007 ═╪═      ═╪═
            │                             │ pompe │   ─┬─ 3×100 µF│ 100 nF │
            │                             └───┬───┘ (A)│          │        │
            │                              (-)│        │          │        │
            │                                 ├────────┘          │        │
            │                                 │ DRAIN             │        │
            │   ┌───────────┐                 │                   │        │
            │   │ ESP32-S3  │   R1 · 220 Ω    │                   │        │
            │   │           │                 │                   │        │
            │   │    GPIO21 ├────[▭]────┬──G──┤ Q1 · MOSFET N     │        │
            │   │           │           │     │                   │        │
            │   │           │          [▭]    │ SOURCE            │        │
            │   │           │ R2 · 10 kΩ│     │                   │        │
            │   │       GND ├───┐       │     │                   │        │
            │   └───────────┘   │       │     │                   │        │
            │                   │       │     │                   │        │
            └───────────────────┴───────┴─────┴───────────────────┴────────┴──  GND commun
```

**Propriété** : la pompe est câblée en permanence au `+5 V`. Son `(+)` reste sous tension même pompe à l'arrêt — seul son retour de masse est ouvert ou fermé par le MOSFET.

⚠️ **« Alimentation séparée » ne veut pas dire « masse séparée »** !
→ Les 3,3 V de la gate n'ont de sens que **par rapport à la source** du MOSFET, qui est sur la masse de l'alim pompe. Masses non reliées = MOSFET impilotable. Seuls les rails **positifs** restent séparés.

---

## Repérage du MOSFET

L'ordre des broches varie selon le boîtier et le fabricant. Sur un TO-220 standard (`IRLB8721`, `IRLZ44N`), face sérigraphiée vers soi :

```text
                 ┌─────┐
                 │     │ ← languette métallique,
                 │  ▪  │   électriquement reliée au DRAIN
                 └┬─┬─┬┘
                  │ │ │
                  │ │ └── S  SOURCE  → GND commun
                  │ └──── D  DRAIN   → (-) pompe
                  └────── G  GATE    → R1 puis GPIO21
```

⚠️ **Ne jamais déduire le brochage d'une photo ou d'un schéma générique** !
→ Vérifier la référence imprimée sur le composant, puis son datasheet. Une inversion `D`/`S` met la pompe en court-circuit permanent à travers la diode de structure du MOSFET.

> [!warning] Le piège du « logic-level »
> Le `Rds(on)` doit être spécifié à **`Vgs ≤ 4,5 V`** dans le datasheet. S'il n'est donné qu'à `Vgs = 10 V`, le composant ne conduira quasiment pas sous 3,3 V. C'est le cas des **IRF520 / IRF540 / IRF3205**, omniprésents dans les kits Arduino et pourtant inutilisables ici.

---

## La logique ON / OFF

Le même circuit dans ses deux états. La seule chose qui change est la tension de gate ; tout le reste en découle.

| | `GPIO21 = LOW` | `GPIO21 = HIGH` |
|---|---|---|
| Tension imposée par le GPIO | 0 V | 3,3 V |
| `Vgs` (gate ↔ source) | ≈ **0 V** | ≈ **3,3 V** |
| Canal drain–source | **bloqué** | **conducteur** |
| Chemin `+5 V → GND` | ouvert | fermé |
| Pompe | **OFF** | **ON** |

```text
   GPIO21 = LOW                              GPIO21 = HIGH

     +5 V ───┬─────                            +5 V ───┬─────
             │                                         ▼ courant
          ┌──┴──┐                                   ┌──┴──┐
          │  M  │                                   │  M  │
          └──┬──┘  pompe OFF                        └──┬──┘  pompe ON
             │ D                                       ▼ D
   0 V ──┬───╳  bloqué                     3,3 V ──┬────║  conducteur
         │   │ S                                   │    │ S
        [▭]  │                                    [▭]   ▼
      R2 │   │                                  R2 │    │
   GND ──┴───┴─────                           GND ─┴────┴─────
```

> [!important] L'état au repos compte autant que l'état commandé
> Pendant le boot, un reset ou un plantage du firmware, `GPIO21` passe en **haute impédance** : il ne tient plus aucune tension. Sans `R2`, la gate flotterait et pourrait dériver assez haut pour amorcer le MOSFET — la pompe démarrerait toute seule.
>
> `R2` la ramène de force à 0 V. C'est la **seule pièce du montage** qui garantit « pompe OFF par défaut », et elle doit être physiquement au plus près de la gate.

---

## Rôle de chaque élément

| Repère | Valeur | Rôle en une phrase |
|---|---|---|
| `GPIO21` | ESP32-S3 | Émet l'ordre logique 0 V / 3,3 V et rien d'autre : il ne fournit aucune puissance à la pompe. |
| `R1` | 220 Ω | Limite la pointe de courant qui charge la capacité de gate à l'instant de la commutation, ce qui protège la broche du microcontrôleur. |
| `R2` | 10 kΩ | Force la gate à 0 V dès que le GPIO cesse de la tenir — boot, reset, firmware planté — et garantit donc la pompe à l'arrêt par défaut. |
| `Q1` | MOSFET N logic-level | C'est l'interrupteur commandé : il relie le `(-)` de la pompe à la masse tant que sa gate est à 3,3 V. |
| `M` | pompe 3–5 V | La charge à piloter, câblée en permanence au `+5 V` puisque c'est son retour de masse que le montage commute. |
| `D1` | 1N4007 | Offre un chemin de retour au courant que l'inductance du moteur continue de pousser à la coupure, énergie qui détruirait sinon le MOSFET. |
| `F1` | fusible 1 A | Coupe physiquement le circuit si la pompe cale ou si un fil se met en court-circuit, avant que le câblage ne chauffe. |
| `C1`–`C3` | 3 × 100 µF | Réservoir de charge local qui absorbe l'appel de courant au démarrage du moteur et empêche la tension du rail de s'effondrer. |
| `C4` | 100 nF | Court-circuite vers la masse les parasites haute fréquence du moteur, que les électrolytiques sont trop lents à absorber. |
| `ALIM` | 5 V ≥ 1 A | Fournit la puissance de la pompe sur un rail distinct de celui de l'ESP32, pour qu'un creux de tension au démarrage ne provoque pas de brownout-reset. |
| `GND` | masse commune | Donne à la gate la référence par rapport à laquelle ses 3,3 V ont un sens — sans elle, le MOSFET ne peut pas être piloté du tout. |

> [!tip] Pourquoi la 1N4007 plutôt que la 1N5819 prévue
> La 1N4007 est une diode de redressement, pas une Schottky : `Vf` plus élevée (~0,7 V contre ~0,3 V) et recouvrement plus lent. Acceptable pour une commande en tout-ou-rien telle qu'implémentée sur `GPIO21`. À remplacer par une Schottky **si la pompe passe un jour en PWM**.

---

## Avant la première mise sous tension

Contrôles **hors tension**, au multimètre :

- aucune continuité entre `+5 V` et `GND`, ni entre `3V3` et `GND` ;
- continuité franche entre la masse de l'alimentation pompe et celle de l'ESP32 ;
- gate ramenée à la masse par environ **10 kΩ** ;
- bague de la `1N4007` côté `(+)` de la pompe — montée à l'envers, elle court-circuite l'alimentation ;
- polarité correcte sur **chacun** des trois 100 µF ;
- rails positifs `+5 V` et `3V3` jamais reliés entre eux ;
- pompe et réservoir physiquement **sous** l'électronique.

Puis, sous tension et dans cet ordre : ESP32 seul → vérifier pompe OFF au boot et au reset → brancher l'alim pompe → vérifier pompe encore OFF → première impulsion en boucle hydraulique fermée, via `lab/scripts/mount_check.sh --mode smoke --without-light`.
