# UGREEN LED Complete v1.0.5 — Guide français

**NAS testé :** UGREEN NASync DXP6800 Pro · **OS :** Debian 13 / OpenMediaVault 8 · **Paquet :** `ugreen-led-complete 1.0.5` (amd64)  
**Mise à jour vérifiée :** 21 décembre 2026 (1.0.4 → 1.0.5 sur NAS réel)  
**Publication GitHub :** [v1.0.5 publiée en version stable](https://github.com/Damien91070/ugreen-led-control/releases/tag/v1.0.5) le 21 décembre 2026, avec le paquet Debian en pièce jointe.

Ce document complète la [documentation exhaustive v1.0.4](Documentation%20UGREEN%20LED%20Complete%201.0.4.md), qui conserve l'historique des premières versions, de la gestion des disques, du SATA hotplug et du DKMS.

## 1. Nouveauté : couleur personnalisable de la LED Power

La v1.0.5 ajoute un réglage **facultatif** dans `/etc/ugreen-leds.conf` :

```ini
# Violet par défaut ; absence de la ligne = même résultat
#COLOR_POWER="255 0 255"

# Exemple de couleur bleue :
COLOR_POWER="0 0 255"
```

**Une seule ligne `COLOR_POWER` active** est recommandée. Les valeurs sont trois entiers RGB compris entre **0 et 255**, séparés par des espaces. Une configuration absente ou invalide entraîne un retour au violet `255 0 255`. Le script lit le paramètre comme une donnée ; il n'exécute pas le fichier de configuration.

Pour conserver le violet d'origine, ne renseigner aucune ligne `COLOR_POWER` active.

| Commande | LED Power | Disques / réseau |
|---|---|---|
| `ugreen-led-control day` / `on` | Couleur configurée, luminosité **50** | Surveillance active |
| `ugreen-led-control night` | Couleur configurée, luminosité **10** | Surveillance inactive |
| `ugreen-led-control off` | Luminosité **0** | Surveillance inactive |
| `ugreen-led-control restart` | Réapplique le mode mémorisé et la couleur | Services suivant le mode |
| `ugreen-led-control status` | Affiche mode et services | Diagnostic |

La luminosité n'est pas exprimée en pourcentage : il s'agit de la valeur exposée par le pilote (`brightness`).

### Architecture Power inchangée

```text
ugreen-led-control day / night / off / restart
    └── ugreen-led-manager-power.service (systemd)
          └── /usr/libexec/ugreen-led-set-power
                ├── /var/lib/ugreen-led-complete/ (état DAY/NIGHT/OFF)
                ├── /etc/ugreen-leds.conf (COLOR_POWER facultatif)
                └── /sys/class/leds/power/{color,brightness}
```

**Ne pas supprimer `ugreen-led-set-power`** : ce script réalise l'application effective de la couleur et de la luminosité. L'unité systemd Power n'a pas besoin d'être modifiée.

## 2. Mise à niveau depuis 1.0.4

Conserver une sauvegarde de la configuration existante :

```bash
cp -a /etc/ugreen-leds.conf "/root/ugreen-leds.conf.bak.$(date +%Y%m%d-%H%M%S)"
```

Télécharger le [paquet Debian v1.0.5 officiel](https://github.com/Damien91070/ugreen-led-control/releases/download/v1.0.5/ugreen-led-complete_1.0.5_amd64.deb), puis vérifier son empreinte :

```bash
sha256sum ugreen-led-complete_1.0.5_amd64.deb
# Attendu :
# 6440e5a8f5b373bdcf7b9f9809380b63254a47604bc59c0bd52c8fe699088091
```

Puis simuler, installer et contrôler :

```bash
apt -s install ./ugreen-led-complete_1.0.5_amd64.deb
apt install ./ugreen-led-complete_1.0.5_amd64.deb
ugreen-led-control restart
ugreen-led-control status
dpkg-query -W ugreen-led-complete
cat /sys/class/leds/power/color
cat /sys/class/leds/power/brightness
```

La configuration locale et les modes enregistrés doivent être conservés. Une installation neuve peut nécessiter la procédure `ugreen-led-complete-setup` ; **ne pas la relancer automatiquement sur un NAS déjà configuré**.

Le paquet nécessite DKMS et les en-têtes correspondant exactement au noyau actif. Si les LED ne fonctionnent plus après une mise à jour du noyau, vérifier :

```bash
uname -r
dkms status -m led-ugreen -v 0.3
ls -ld "/lib/modules/$(uname -r)/build"
systemctl status ugreen-probe-leds.service --no-pager -l
```

Consulter les procédures DKMS du README ou du dossier technique v1.0.4 avant toute modification des paquets noyau.

## 3. Modifier la couleur sans changer de version

```bash
# Exemple : choisir du bleu (sauvegarder avant)
cp -a /etc/ugreen-leds.conf /root/ugreen-leds.conf.before-rgb
sed -i '/^[[:space:]]*COLOR_POWER[[:space:]]*=/d' /etc/ugreen-leds.conf
printf '\nCOLOR_POWER="0 0 255"\n' >> /etc/ugreen-leds.conf
ugreen-led-control restart
cat /sys/class/leds/power/color
```

Pour revenir au violet :

```bash
sed -i '/^[[:space:]]*COLOR_POWER[[:space:]]*=/d' /etc/ugreen-leds.conf
ugreen-led-control restart
cat /sys/class/leds/power/color
# Attendu : 255 0 255 en DAY/NIGHT
```

La LED Power est éteinte en mode OFF, indépendamment de la couleur mémorisée.

## 4. Validations réelles sur le NAS

| Vérification | Résultat observé |
|---|---|
| `COLOR_POWER="0 0 255"`, DAY | Bleu `0 0 255`, luminosité `50`, service Power actif |
| NIGHT | Bleu `0 0 255`, luminosité `10` |
| OFF (deuxième essai) | Luminosité `0`, service Power inactif, stable après deux secondes |
| Retour DAY | Bleu `0 0 255`, luminosité `50` |
| `COLOR_POWER` absent | Violet `255 0 255`, luminosité `50` |
| Redémarrage NAS avec script modifié manuellement | Réussite signalée |
| Installation paquet v1.0.5 sur v1.0.4 | Réussite APT, aucune suppression de paquet |
| `dpkg-query -W` | `ugreen-led-complete 1.0.5` |
| Cinq services LED après mise à niveau | Tous `active` en DAY |
| Couleur après installation | Violet `255 0 255`, luminosité `50` |

**Limites :** la persistance après un nouveau redémarrage spécifiquement avec le paquet 1.0.5 installé n'a pas été documentée séparément ; le comportement avec des RGB malformés a été couvert par tests hors ligne, pas par un relevé de matériel ; la compatibilité avec d'autres NAS UGREEN et une installation OMV vierge n'est pas validée.

### Message APT non bloquant

`apt-listchanges` peut signaler qu'il ne trouve pas le changelog dans un dépôt APT lors d'une installation depuis un `.deb` local. Un avertissement `_apt` peut aussi apparaître lorsque le paquet est dans `/root`. Ce ne sont pas des preuves d'échec si `Paramétrage de ugreen-led-complete (1.0.5)` aboutit et que la version est confirmée par `dpkg-query`.

## 5. Dépannage moniteur réseau

Un démarrage à 07:00 a précédemment échoué avec `ugreen-netdevmon already running!`, puis le service est revenu `active` après transition des modes. Le fichier `/run/ugreen-netdevmon.lock` est utilisé lors du fonctionnement. **Ne pas supprimer ce verrou pendant qu'un processus utilise le moniteur.** Identifier d'abord les processus :

```bash
pgrep -af 'ugreen-netdevmon'
systemctl status ugreen-netdevmon@enp89s0.service --no-pager -l
journalctl -b -u ugreen-netdevmon@enp89s0.service -n 50 --no-pager
```

Le mécanisme exact de l'échec horaire n'a pas encore été établi : il ne faut pas le présenter comme définitivement corrigé.

## 6. Liens et crédits

- [Sources du projet](https://github.com/Damien91070/ugreen-led-control)
- [Releases GitHub](https://github.com/Damien91070/ugreen-led-control/releases)
- [Notes v1.0.5](../RELEASE_NOTES_v1.0.5.md) · [SHA-256 v1.0.5](../SHA256SUMS_v1.0.5.txt)
- Contrôleur initial : [miskcoo/ugreen_leds_controller](https://github.com/miskcoo/ugreen_leds_controller), licence MIT.
- Suggestion RGB : [@lordbeniel](https://github.com/lordbeniel), [fork](https://github.com/lordbeniel/ugreen-led-control) ; l'intégration ajoute validation stricte RGB et tests.
