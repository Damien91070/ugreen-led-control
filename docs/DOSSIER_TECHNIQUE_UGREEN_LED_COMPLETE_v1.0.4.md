# UGREEN LED Complete — Dossier technique et historique du projet 

**Version logicielle documentée :** `1.0.4`  
**État du projet :** v1.0.4 développée et testée ; **v1.0.5 non développée**  
**Plateforme de référence :** UGREEN NASync DXP6800 Pro — Debian 13 (Trixie) / OpenMediaVault 8  
**Période documentée :** développements v1.0.1 à v1.0.4 et incident DKMS du 26 novembre 2026  
**Dépôt :** <https://github.com/Damien91070/ugreen-led-all-in-one-install>  
**Projet d'origine :** <https://github.com/miskcoo/ugreen_leds_controller> (licence MIT)

> **Périmètre et traçabilité.** Ce dossier récapitule les développements, les commandes, les essais et les corrections consignés pendant le projet. Il complète le `README.md`, le `CHANGELOG.md`, les notes de version et la documentation détaillée déjà présents dans le dépôt. Les valeurs et résultats indiqués comme « observés » concernent le NAS de référence ; ils ne sont pas des garanties de compatibilité sur tous les modèles. Certaines étapes anciennes sont décrites à partir de l'historique disponible et non d'un journal Git exhaustif. L'état actuel des tags, des Releases GitHub et la correspondance binaire/source du `.deb` ne sont pas certifiés dans ce document.

---

## 1. Objet du projet

### 1.1. Besoin initial

Le DXP6800 Pro est utilisé sous **Debian 13 + OMV 8**, et non sous UGOS. L'objectif était de restaurer les fonctions des LED de façade (Power, disques, réseau), puis de les rendre plus faciles à installer, piloter, superviser et maintenir.

Le besoin a progressivement évolué :

1. Regrouper le pilote noyau, les utilitaires et les services de surveillance dans **un seul paquet Debian `.deb`**.
2. Mettre en place une installation reproductible et des contrôles de diagnostic.
3. Faire correspondre les états des disques et du réseau aux LED physiques, y compris les alertes et la veille HDD.
4. Gérer les ajouts/retraits SATA sans relancer manuellement tous les moniteurs.
5. Ajouter des modes globaux **DAY / NIGHT / OFF** avec persistance et commande **RESTART**.
6. Rendre l'ensemble documenté et maintenable après une évolution du noyau Linux.

### 1.2. Principes retenus

- Utiliser le pilote `led-ugreen` construit avec **DKMS** plutôt qu'un module lié définitivement à un noyau.
- S'appuyer sur **systemd** pour les services, **udev** pour les événements de disques et **SMART** pour les informations HDD.
- Ne pas modifier le fonctionnement du RAID, de Docker ni la surveillance SMART propre à OMV.
- Ne pas forcer les disques d'un RAID actif à s'endormir pour tester les LED.
- Distinguer les **fonctionnalités validées matériellement** des fonctions documentées mais non retestées.

## 2. Plateforme de validation

| Composant | Configuration de référence |
|---|---|
| NAS | UGREEN NASync DXP6800 Pro |
| Système | Debian 13 (Trixie), OpenMediaVault 8 |
| Architecture | `amd64` / `x86_64` |
| RAM | 32 Go DDR5 |
| Disque système | NVMe 256 Go, partition système d'environ 70 Go |
| Données | RAID 10 Linux, quatre HDD HGST 6 To, environ 12 To utiles |
| Docker | RAID 1 de deux SSD SATA d'environ 500 Go |
| Interface réseau surveillée | `enp89s0` sur le NAS testé |
| Noyau testé lors du développement | `7.2.12+deb13-amd64` |
| Noyau testé après incident | `7.3.4+deb13-amd64` |
| Pilote LED | `led-ugreen/0.3` via DKMS |
| Version intégrée | `ugreen-led-complete` `1.0.4` |

**Précaution :** les noms `/dev/sdX` peuvent changer entre deux démarrages ; ils ne constituent pas une identification persistante d'un disque ou d'une baie. Les correspondances physiques doivent être vérifiées sur chaque installation.

## 3. Origine du code et consolidation

Le projet reprend et intègre des éléments du projet communautaire **`miskcoo/ugreen_leds_controller`**, soumis à la licence MIT, avec attribution à son auteur. UGREEN LED Complete reste un projet **non officiel** et ne prétend pas être un remplacement d'UGOS.

La consolidation a réuni les fonctions précédemment réparties entre :

- `led-ugreen-dkms` version `0.3` : module du noyau ;
- `led-ugreen-utils` version `0.3` : utilitaires de pilotage ;
- `ugreen-led-manager` version `1.0.0` : gestion et surveillance des LED.

**Résultat :** une archive Debian unique, avec arborescence de paquet, scripts d'installation/migration, unités systemd, utilitaires et scripts de diagnostic. Les trois `.deb` historiques ne sont **pas** imbriqués dans l'archive : leurs fonctions ont été intégrées.

Le dépôt contient des utilitaires utilisateurs précompilés hérités de l'amont. **Reconstruire le `.deb` n'équivaut donc pas à recompiler intégralement tous les outils utilisateurs depuis leurs sources.** En revanche, le module DKMS est construit pour le noyau correspondant lors de l'installation ou de la mise à jour des en-têtes.

## 4. Architecture technique

### 4.1. Chaîne fonctionnelle

```text
Debian 13 / OpenMediaVault 8
      |
      +-- Paquet ugreen-led-complete 1.0.4
      |     |
      |     +-- DKMS led-ugreen/0.3
      |     |      +-- module noyau : led_ugreen
      |     |      +-- interface sysfs : /sys/class/leds/*
      |     |
      |     +-- Configuration : /etc/ugreen-leds.conf
      |     +-- Commande : /usr/sbin/ugreen-led-control
      |     +-- Diagnostic et installation : setup / check
      |     |
      |     +-- Services systemd
      |            +-- ugreen-probe-leds.service
      |            +-- ugreen-led-manager-power.service
      |            +-- ugreen-diskiomon.service
      |            +-- ugreen-netdevmon@enp89s0.service
      |            +-- ugreen-led-manager-hotplug.service
      |
      +-- I²C / LED physiques du NAS
      +-- SMART / disques SATA / événements udev
```

La présence des nœuds `/dev/i2c-*` confirme l'existence des interfaces I²C, mais **ne prouve pas** à elle seule que le module LED est disponible. L'interface `/sys/class/leds/` est utile pour vérifier les contrôleurs effectivement exposés et les valeurs appliquées.

### 4.2. Services

| Unité systemd | Fonction | État attendu en DAY sur le NAS testé |
|---|---|---|
| `ugreen-probe-leds.service` | Détection / initialisation matérielle du contrôleur | `active` |
| `ugreen-led-manager-power.service` | Politique de luminosité / couleur Power | `active` |
| `ugreen-diskiomon.service` | Couleurs et états HDD | `active` |
| `ugreen-netdevmon@enp89s0.service` | Surveillance LED réseau | `active` |
| `ugreen-led-manager-hotplug.service` | Écoute des événements SATA | `active` |

Le nom de l'interface réseau doit être adapté sur les autres machines : `enp89s0` est spécifique au système testé.

### 4.3. Détection SATA

Le service `ugreen-led-manager-hotplug.service` utilise le flux des événements udev, notamment :

```bash
udevadm monitor --udev --property --subsystem-match=block
```

Il actualise la supervision disque après les événements SATA pertinents, avec une temporisation de l'ordre de trois secondes. **Aucune règle `.rules` additionnelle n'était nécessaire** pour le fonctionnement documenté. La supervision automatique des disques par hotplug fonctionne lorsque le mode DAY est actif.

### 4.4. Détection de veille HDD

L'outil `/usr/bin/ugreen-check-standby`, exploité par la surveillance des disques, utilise notamment :

```bash
smartctl -n standby -i /dev/sdX
```

Cette interrogation vise à connaître l'état d'alimentation **sans réveil volontaire du disque**. La fréquence de vérification est bornée à **au moins 30 secondes**, même si une ancienne configuration fixe `STANDBY_CHECK_INTERVAL=1`.

Les alertes de santé ou d'indisponibilité ne doivent pas être masquées par une indication de veille. Les couleurs exactes restent configurables dans `/etc/ugreen-leds.conf`.

## 5. Évolution fonctionnelle des versions

### 5.1. Versions 1.0.1 et 1.0.2 — fondations

Les premières itérations ont posé le fonctionnement du paquet autonome : intégration du pilote, utilitaires, unités systemd, installation/migration, vérifications I²C et diagnostic initial.

Les validations anciennes consignées comprennent l'installation / mise à niveau, le chargement du pilote, les services, la persistance après redémarrage et la détection SATA hotplug. Le détail chronologique de chaque changement des premières versions est à consulter dans les documents historiques du dépôt et dans l'historique Git.

La v1.0.2 a notamment introduit ou fiabilisé l'installation autonome et les contrôles du système I²C, avec la nécessité déjà identifiée de disposer des **en-têtes exacts du noyau en cours** pour DKMS.

### 5.2. Version 1.0.3 — veille et réveil HDD

Ajout du mécanisme de détection de veille du disque et de gestion de la LED correspondante. Un test réel a été documenté sur un disque SATA identifié à ce moment-là comme **`/dev/sde`**, associé à **`disk6`**.

| Situation observée | Couleur RGB observée |
|---|---|
| Disque sain, actif | Vert `0 255 0` |
| Mise en veille vérifiée via SMART | Bleu `0 0 255` |
| Réveil du disque | Retour au vert `0 255 0` |
| Alerte SMART / indisponibilité | Rouge `255 0 0` configuré, sous réserve de l'état détecté |

**Conditions de test :** ces couleurs sont celles de la configuration du NAS de référence, pas nécessairement les valeurs livrées sur toutes les machines. Le scénario de veille/réveil et le hotplug SATA ont été **testés sur matériel réel en v1.0.3**. Aucun forçage de veille ne doit être réalisé sur un disque membre du RAID actif.

### 5.3. Version 1.0.4 — politique globale des LED

Mise en place de `ugreen-led-control` avec trois modes persistants et une commande de réapplication. Le mode courant est conservé via des fichiers d'état sous `/var/lib/ugreen-led-complete/`.

| Commande | Fonction |
|---|---|
| `ugreen-led-control day` | Active le mode DAY |
| `ugreen-led-control on` | Alias de DAY |
| `ugreen-led-control night` | Active le mode NIGHT |
| `ugreen-led-control off` | Éteint les LED |
| `ugreen-led-control restart` | Réapplique le mode mémorisé sans forcer DAY |
| `ugreen-led-control status` | Affiche le mode et l'état des services |

| Mode | LED Power | LED HDD / réseau | Supervision HDD / réseau / hotplug |
|---|---|---|---|
| **DAY** | Violet `255 0 255`, intensité `50/255` | Actives | Active |
| **NIGHT** | Violet `255 0 255`, intensité `10/255` | Éteintes | Inactive |
| **OFF** | Intensité `0` | Éteintes | Inactive |

**Détails d'implémentation observés :**

- Le fichier `/var/lib/ugreen-led-complete/night` matérialise NIGHT et `/var/lib/ugreen-led-complete/disabled` matérialise OFF ; en leur absence, le mode est DAY.
- `restart` redémarre la politique de gestion sans effacer le mode sauvegardé.
- Le service de sonde `ugreen-probe-leds.service` peut rester actif quel que soit le mode.
- Le service Power reste actif en NIGHT, mais est arrêté en OFF.
- L'arrêt des moniteurs LED en NIGHT ou OFF **n'arrête pas** la surveillance SMART d'OMV, le RAID ou les conteneurs Docker.

### 5.4. Tests de la v1.0.4

Les essais documentés sur le NAS comprennent :

| Vérification | Résultat consigné |
|---|---|
| Migration v1.0.3 → v1.0.4 | Réussie |
| DAY | Power 50, cinq services LED actifs |
| NIGHT | Power 10, moniteurs HDD/réseau/hotplug inactifs |
| `restart` depuis DAY | DAY préservé |
| `restart` depuis NIGHT | NIGHT préservé |
| OFF | Power 0, LED éteintes |
| OFF → DAY | Retour des LED et services actifs |
| Redémarrage complet en NIGHT | NIGHT conservé, Power 10 |
| RAID10 `/dev/md1` après redémarrage testé | `[4/4] [UUUU]` |
| Persistance de OFF après redémarrage complet | **Non testée séparément** |
| Ajout / retrait SATA physique après installation v1.0.4 | **Non retesté** ; essai existant en v1.0.3 |
| Compatibilité autres modèles UGREEN | **Non validée** |
| Installation totalement vierge OMV 8 | **Non validée comme scénario complet** |

**Point de version :** les évolutions après ces essais concernent la configuration Debian/OMV, la documentation et le dépannage. **Aucune v1.0.5 n'a été développée dans l'historique décrit.**

## 6. Installation et mise à niveau

La procédure documentée pour une installation ou mise à niveau du paquet v1.0.4 est :

```bash
apt update
apt install ./ugreen-led-complete_1.0.4_amd64.deb
ugreen-led-complete-setup
ugreen-led-complete-check
ugreen-led-control status
```

**Avant installation :** sauvegarder les réglages existants et vérifier les paquets nécessaires, l'interface réseau réelle, la présence du matériel I²C et les en-têtes de la version de noyau utilisée.

```bash
cp -a /etc/ugreen-leds.conf "/root/ugreen-leds.conf.bak.$(date +%Y%m%d-%H%M%S)"
uname -r
ls -ld "/lib/modules/$(uname -r)/build"
```

L'outil `ugreen-led-complete-setup` et le script de construction du paquet sont fournis dans le dépôt ; le premier doit être relu pour tout système différent du DXP6800 Pro (en particulier pour le choix de l'interface réseau).

Pour inspecter les services :

```bash
systemctl status ugreen-probe-leds.service --no-pager
systemctl status ugreen-led-manager-power.service --no-pager
systemctl status ugreen-diskiomon.service --no-pager
systemctl status ugreen-netdevmon@enp89s0.service --no-pager
systemctl status ugreen-led-manager-hotplug.service --no-pager
```

## 7. Incident majeur : nouveau noyau sans en-têtes (26 novembre 2026)

### 7.1. Constat après extinction / redémarrage du NAS

Le NAS redémarre en mode DAY, mais les LED ne sont plus opérationnelles. La commande :

```bash
ugreen-led-control status
```

retourne :

```text
Mode: DAY
ugreen-probe-leds.service: failed
ugreen-led-manager-hotplug.service: active
ugreen-diskiomon.service: inactive
ugreen-netdevmon@enp89s0.service: inactive
ugreen-led-manager-power.service: inactive
```

Le journal du service identifie sans ambiguïté le blocage :

```text
modprobe: FATAL: Module led-ugreen not found in directory /lib/modules/7.3.4+deb13-amd64
```

Un autre message apparaît ponctuellement :

```text
lsmod: ERROR: could not open '/sys/module/sunrpc/holders': No such file or directory
```

**Interprétation :** l'échec bloquant est l'absence de `led-ugreen` pour le noyau actif ; le message `sunrpc/holders`, à lui seul, ne démontre pas la cause du défaut LED.

### 7.2. Preuves du décalage entre noyau et pilote

```bash
uname -r
# 7.3.4+deb13-amd64

ls -ld /lib/modules/$(uname -r)/build
# Aucun fichier ou dossier de ce nom

dkms status -m led-ugreen -v 0.3
# led-ugreen/0.3, 7.2.12+deb13-amd64, x86_64: installed
```

Un essai de compilation DKMS est refusé avec :

```text
Error! Your kernel headers for kernel 7.3.4+deb13-amd64 cannot be found
```

**Diagnostic confirmé :** le noyau installé est `7.3.4`, mais les en-têtes `linux-headers-7.3.4+deb13-amd64` ne sont pas présents. Le pilote ne pouvait donc pas être compilé pour le nouveau noyau. Le périphérique I²C était disponible (`i2c_dev` chargé et `/dev/i2c-*` présents) : l'hypothèse initiale d'une initialisation I²C trop précoce a été écartée pour cet incident.

### 7.3. Réparation immédiate effectuée

Les en-têtes spécifiques au noyau actif et les outils nécessaires ont été installés :

```bash
apt update
apt install "linux-headers-$(uname -r)" build-essential dkms
```

APT a installé :

- `linux-headers-7.3.4+deb13-common` ;
- `linux-kbuild-7.3.4+deb13` ;
- `linux-headers-7.3.4+deb13-amd64`.

Pendant la configuration des en-têtes, le hook Debian DKMS s'est exécuté **automatiquement** :

```text
Autoinstall of module led-ugreen/0.3 for kernel 7.3.4+deb13-amd64 (x86_64)
Building module(s)... done.
Signing module /var/lib/dkms/led-ugreen/0.3/build/led-ugreen.ko
Installing /lib/modules/7.3.4+deb13-amd64/updates/dkms/led-ugreen.ko.xz
Running depmod.... done.
Autoinstall on 7.3.4+deb13-amd64 succeeded for module(s) led-ugreen.
```

Les services ont ensuite été rétablis :

```bash
modprobe led-ugreen
systemctl reset-failed ugreen-probe-leds.service
systemctl restart ugreen-probe-leds.service
ugreen-led-control restart
ugreen-led-control status
```

### 7.4. Résultat vérifié

```text
Mode: DAY
ugreen-probe-leds.service: active
ugreen-led-manager-hotplug.service: active
ugreen-diskiomon.service: active
ugreen-netdevmon@enp89s0.service: active
ugreen-led-manager-power.service: active
```

La vérification DKMS a confirmé :

```text
led-ugreen/0.3, 7.2.12+deb13-amd64, x86_64: installed
led-ugreen/0.3, 7.3.4+deb13-amd64, x86_64: installed
```

Les contrôles ont également montré que `led_ugreen` était chargé et que la luminosité Power valait `50`.

**Conclusion de l'incident :** le paquet LED v1.0.4 n'avait pas besoin d'être réinstallé ou modifié. La cause était la **non-installation des en-têtes du nouveau noyau**, empêchant la reconstruction DKMS.

## 8. Correction durable : synchronisation noyau / headers avec OMV 8

### 8.1. Vérification des dépôts

Avant d'agir, la configuration Debian/OMV a été examinée. Les fichiers suivants existaient déjà :

```text
/etc/apt/sources.list.d/openmediavault-kernel-backports.list
/etc/apt/preferences.d/openmediavault-kernel-backports.pref
```

Le premier déclarait le dépôt `trixie-backports`. Le second appliquait une priorité APT de `500` aux familles `linux-headers-*`, `linux-image-*`, ainsi qu'à d'autres composants du noyau. Aucune modification des dépôts ou préférences APT n'était nécessaire.

La politique APT montrait :

```text
linux-image-amd64:
  Installé : 7.3.4-1~bpo13+1
  Candidat : 7.3.4-1~bpo13+1

linux-headers-amd64:
  Installé : (aucun)
  Candidat : 7.3.4-1~bpo13+1
```

Le **métapaquet de noyau était installé**, mais pas le **métapaquet d'en-têtes**, ce qui explique que les futures versions de headers ne soient pas suivies automatiquement avec le noyau.

### 8.2. Installation préventive réalisée

Une simulation a d'abord été validée :

```bash
apt -s install linux-headers-amd64
```

Elle annonçait **1 installation, 0 mise à niveau, 0 suppression** et sélectionnait la version `7.3.4-1~bpo13+1` depuis Debian Backports. La commande a ensuite été exécutée :

```bash
apt install linux-headers-amd64
dpkg-query -W linux-image-amd64 linux-headers-amd64
```

Résultat :

```text
linux-headers-amd64     7.3.4-1~bpo13+1
linux-image-amd64       7.3.4-1~bpo13+1
```

Après cette opération :

- aucun paquet n'était bloqué par `apt-mark showhold` ;
- le module DKMS était `installed` pour les noyaux 7.2.12 et 7.3.4 ;
- les cinq services étaient actifs en mode DAY.

**Conséquence attendue :** les futures mises à jour du noyau par `linux-image-amd64` devraient entraîner le suivi des en-têtes via `linux-headers-amd64`, permettant au hook DKMS de reconstruire le module. **Ce n'est pas une garantie absolue** : une incompatibilité du pilote avec un futur noyau peut toujours faire échouer la compilation.

### 8.3. Contrôles recommandés après une future mise à jour

```bash
uname -r
ls -ld "/lib/modules/$(uname -r)/build"
dkms status -m led-ugreen -v 0.3
ugreen-led-control status
```

Si le module n'est pas installé pour le noyau actif :

```bash
# Vérifier la simulation avant toute installation
apt -s install "linux-headers-$(uname -r)"

# Installer les en-têtes adaptés si absents
apt install "linux-headers-$(uname -r)"

# Si l'autoinstall DKMS n'a pas suffi
dkms install -m led-ugreen -v 0.3 -k "$(uname -r)"

# Puis restaurer les LED si le module est bien compilé
modprobe led-ugreen
systemctl reset-failed ugreen-probe-leds.service
systemctl restart ugreen-probe-leds.service
ugreen-led-control restart
```

En cas d'erreur de compilation, identifier le journal avant de relancer des modifications :

```bash
find /var/lib/dkms/led-ugreen/0.3 -name make.log -print
journalctl -b -u ugreen-probe-leds.service -n 100 --no-pager
```

**À éviter :** `dkms remove --all`, `apt autoremove` non contrôlé ou réinstallation de l'ensemble du paquet LED comme premier réflexe. Les noyaux antérieurs peuvent servir de solution de retour arrière si leur conservation a été décidée.

## 9. Paramètres, commandes et vérifications utiles

### 9.1. Modes

```bash
ugreen-led-control day
ugreen-led-control on
ugreen-led-control night
ugreen-led-control off
ugreen-led-control restart
ugreen-led-control status
```

### 9.2. Vérification des LED

```bash
for led in /sys/class/leds/{disk*,netdev,power}; do
    [ -f "$led/color" ] && echo "$(basename "$led"): $(cat "$led/color")"
done

cat /sys/class/leds/power/brightness
cat /sys/class/leds/power/color
```

### 9.3. Supervision HDD et SATA

```bash
pgrep -af ugreen-check-standby
journalctl -u ugreen-diskiomon.service -n 50 --no-pager
journalctl -u ugreen-led-manager-hotplug.service -n 50 --no-pager

# Sur un disque identifié, après vérification de son utilisation :
smartctl -n standby -i /dev/sdX
```

### 9.4. Diagnostic système

```bash
ugreen-led-complete-check
dkms status -m led-ugreen -v 0.3
lsmod | grep led_ugreen
ls -l /dev/i2c*
ls /sys/class/leds/
```

## 10. Structure documentaire et éléments du dépôt

Les fichiers et ensembles suivants ont été utilisés ou modifiés pendant le développement et la documentation :

| Chemin | Usage |
|---|---|
| `README.md` | Présentation générale, installation, référence rapide, dépannage DKMS |
| `CHANGELOG.md` | Historique des évolutions |
| `RELEASE_NOTES_v1.0.4.md` | Notes spécifiques à la v1.0.4 |
| `docs/Documentation UGREEN LED Complete 1.0.4.md` | Guide détaillé français et procédures de dépannage |
| `package/DEBIAN/control` | Métadonnées du paquet Debian |
| `package/usr/sbin/ugreen-led-control` | Contrôle des modes et du statut LED |
| `package/usr/sbin/ugreen-led-complete-setup` | Mise en place / configuration |
| `package/usr/bin/ugreen-check-standby` | Détection d'état de veille HDD |
| `package/usr/bin/ugreen-diskiomon` | Monitoring des disques |
| `package/usr/libexec/ugreen-led-manager-hotplug` | Traitement des événements udev |
| `package/usr/libexec/ugreen-led-set-power` | Application de l'état Power |
| `package/usr/libexec/ugreen-led-power-enabled` | Vérification de l'activation Power |
| `scripts/build-deb.sh` | Reconstruction de l'archive `.deb` à partir de l'arborescence du paquet |
| `tests/test_modes.py` | Tests liés aux modes LED |
| `SHA256SUMS` | Sommes de contrôle distribuées dans le dépôt |

**Remarque sur les chemins :** l'organisation ci-dessus reflète les éléments de travail consignés ; vérifier les noms et la présence actuelle de chaque fichier avant toute automatisation externe fondée sur ce tableau.

### 10.1. Actualisations documentaires après l'incident

Le problème DKMS / headers a été ajouté dans :

- La section **Quick reference — LED control and troubleshooting** du `README.md` ;
- La section **11.8** du guide français `docs/Documentation UGREEN LED Complete 1.0.4.md`.

Commits documentaires consignés :

- [`6bb9de8d128d192eb7fcee5e752d3c90d3f3ba6a`](https://github.com/Damien91070/ugreen-led-all-in-one-install/commit/6bb9de8d128d192eb7fcee5e752d3c90d3f3ba6a) — README : procédure de réparation DKMS / headers ;
- [`95829db252b6942b00f727e4b946cb0fe06b17aa`](https://github.com/Damien91070/ugreen-led-all-in-one-install/commit/95829db252b6942b00f727e4b946cb0fe06b17aa) — guide français : section détaillée de dépannage.

Ces opérations ont **modifié la documentation**, pas le pilote ni le binaire du paquet v1.0.4.

## 11. Limites, risques et points non validés

| Sujet | État / risque |
|---|---|
| Modèles UGREEN autres que DXP6800 Pro | Compatibilité non validée |
| Interface réseau `enp89s0` | Spécifique au NAS testé ; adaptation nécessaire ailleurs |
| Identification `/dev/sdX` et `diskN` | Peut varier après reboot ; vérifier mapping réel |
| Modes DAY/NIGHT | Comportement et persistance NIGHT validés |
| Persistance OFF au redémarrage complet | Non testée individuellement |
| Hotplug SATA après passage à la v1.0.4 | Non retesté matériellement ; tests antérieurs en v1.0.3 |
| Installation vierge complète sur un autre système | Non validée |
| Futurs noyaux Backports | Compatibilité DKMS à vérifier après chaque évolution |
| Reproductibilité exacte source / binaire `.deb` | À auditer avant une Release officielle |
| Création de tag ou Release GitHub v1.0.4 | Ne pas déduire leur existence du présent dossier |
| Fonction Home Assistant via SSH | Non déployée et volontairement exclue du guide technique |
| Version v1.0.5 | **Non développée, non publiée dans le périmètre documenté** |

**Remarque de sûreté :** toute intervention concernant SMART, les disques, le bus I²C ou les unités systemd doit être faite en connaissance de l'état du NAS et des données. Ne jamais utiliser un test de mise en veille forcée sur un membre du RAID actif.

## 12. Bilan du projet et état final

L'objectif d'origine — **restaurer et centraliser les LED du UGREEN DXP6800 Pro sous Debian 13 / OMV 8** — a abouti à un paquet intégré version **1.0.4**, avec :

- Pilotage global des LED Power, HDD et réseau.
- Surveillance d'activité, de santé et de veille HDD.
- Rafraîchissement du moniteur lors des événements SATA pertinents.
- Gestion centralisée et persistante des modes DAY, NIGHT et OFF.
- Services systemd, diagnostics et documentation d'installation / dépannage.
- Récupération réussie d'un incident réel DKMS lors d'un passage de noyau `7.2.12` à `7.3.4`.
- Correction durable de la configuration de suivi des en-têtes Debian Backports sur le NAS testé.

**Dernier état vérifié dans les échanges :** mode **DAY**, cinq services LED **actifs**, module `led_ugreen` chargé, pilote DKMS `installed` pour les noyaux 7.2.12 et 7.3.4, métapaquets `linux-image-amd64` et `linux-headers-amd64` tous deux en version `7.3.4-1~bpo13+1`.

**Aucune v1.0.5 n'a été développée à ce stade.** Une éventuelle prochaine version devrait faire l'objet d'un périmètre, de tests et de notes de publication distincts, plutôt que d'être assimilée aux simples correctifs de configuration du NAS ou aux mises à jour de documentation.

---

## 13. Références

- [Dépôt UGREEN LED Complete](https://github.com/Damien91070/ugreen-led-all-in-one-install)
- [README — Quick reference and troubleshooting](https://github.com/Damien91070/ugreen-led-all-in-one-install#quick-reference--led-control-and-troubleshooting)
- [Documentation française détaillée v1.0.4](https://github.com/Damien91070/ugreen-led-all-in-one-install/blob/main/docs/Documentation%20UGREEN%20LED%20Complete%201.0.4.md)
- [Projet amont : miskcoo/ugreen_leds_controller](https://github.com/miskcoo/ugreen_leds_controller)
- [README : correction de l'incident DKMS](https://github.com/Damien91070/ugreen-led-all-in-one-install/commit/6bb9de8d128d192eb7fcee5e752d3c90d3f3ba6a)
- [Guide FR : correction de l'incident DKMS](https://github.com/Damien91070/ugreen-led-all-in-one-install/commit/95829db252b6942b00f727e4b946cb0fe06b17aa)

*Document de synthèse technique — version initiale datée du 2 décembre 2026.*
