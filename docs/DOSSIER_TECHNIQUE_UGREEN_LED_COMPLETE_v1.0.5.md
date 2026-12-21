# UGREEN LED Complete — Dossier technique v1.0.5

**Plateforme :** DXP6800 Pro — Debian 13 / OMV 8. **Version testée :** 1.0.5, 21 décembre 2026.
**GitHub :** [Release stable v1.0.5](https://github.com/Damien91070/ugreen-led-control/releases/tag/v1.0.5) publiée le 21 décembre 2026, avec l'asset Debian `ugreen-led-complete_1.0.5_amd64.deb`.

Ce document complète le [dossier historique v1.0.4](DOSSIER_TECHNIQUE_UGREEN_LED_COMPLETE_v1.0.4.md) et le [guide utilisateur v1.0.5](GUIDE_V1.0.5_FR.md).

## 1. Évolution

Le seul changement fonctionnel de v1.0.5 est le réglage facultatif de la couleur RGB de la LED Power. L'idée vient de [@lordbeniel](https://github.com/lordbeniel/ugreen-led-control), avec validation renforcée des canaux RGB lors de l'intégration. Le pilote et les outils d'origine proviennent de [miskcoo](https://github.com/miskcoo/ugreen_leds_controller), licence MIT.

| Composant | Effet |
|---|---|
| /usr/libexec/ugreen-led-set-power | Lit et valide COLOR_POWER ; applique RGB et luminosité |
| /etc/ugreen-leds.conf | Configuration locale préservée |
| /etc/ugreen-leds.example.conf | Exemple avec option COLOR_POWER commentée |
| ugreen-led-manager-power.service | Unité systemd inchangée |
| ugreen-led-control | Modes DAY/NIGHT/OFF inchangés |
| led-ugreen/0.3 | Module DKMS inchangé |

## 2. Fonctionnement

La commande ugreen-led-control sélectionne le mode persistant. En DAY et NIGHT, le service Power lance /usr/libexec/ugreen-led-set-power, qui consulte /etc/ugreen-leds.conf comme un **fichier de données** sans exécuter son contenu. Seuls trois entiers RGB compris entre 0 et 255 sont acceptés ; la valeur par défaut est le violet 255 0 255. En DAY la luminosité est 50, en NIGHT 10 et en OFF 0. Le script Power reste indispensable et le service systemd existant est conservé.

Exemple d'option : **COLOR_POWER="0 0 255"**. La ligne peut rester absente pour conserver le violet.

## 3. Paquet Debian v1.0.5

- Architecture amd64, nom ugreen-led-complete, version 1.0.5.
- Script de construction : scripts/build-deb.sh.
- Différence du contenu par rapport à v1.0.4 : script Power et configuration d'exemple uniquement ; pas de service systemd ajouté.
- SHA-256 du paquet local vérifié : **6440e5a8f5b373bdcf7b9f9809380b63254a47604bc59c0bd52c8fe699088091**.
- La configuration locale /etc/ugreen-leds.conf est conservée. Les états mémorisés sous /var/lib/ugreen-led-complete/ ne sont pas changés.

## 4. Recette de validation sur le NAS

| Test | Relevé / état |
|---|---|
| Couleur bleue personnalisée, DAY | 0 0 255 ; luminosité 50 ; validé |
| NIGHT | 0 0 255 ; luminosité 10 ; validé |
| OFF | Luminosité 0, service Power arrêté ; stable après 2 s ; validé |
| Retour DAY | 0 0 255 ; luminosité 50 ; validé |
| Option COLOR_POWER retirée | 255 0 255 ; luminosité 50 ; validé |
| Reboot avec script modifié manuellement | Réussite rapportée |
| Installation APT 1.0.4 → 1.0.5 | Mise à niveau terminée sans suppression d'autre paquet ; validée |
| Après ugreen-led-control restart | DAY, cinq services LED actifs ; validé |
| dpkg-query -W | ugreen-led-complete 1.0.5 |
| Couleur finale après installation | Violet 255 0 255 ; luminosité 50 |
| Redémarrage complet après installation du paquet 1.0.5 | Pas de relevé distinct ; non confirmé |
| RGB malformé | Fallback testé hors ligne, pas sur matériel |
| Autres NAS UGREEN / OMV fraîchement installé | Non validés |

## 5. Risques et diagnostic

**DKMS :** vérifier la présence des en-têtes pour le noyau réellement lancé. L'incident antérieur sur 7.3.4+deb13-amd64 venait d'un module absent après une mise à niveau du noyau ; le paquet v1.0.5 n'y change rien.

**Réseau :** un démarrage automatique à 07:00 a précédemment échoué avec « ugreen-netdevmon already running! ». Le service est redevenu actif lors d'une transition DAY. La cause exacte (double processus ou verrou) n'a pas été prouvée : ne pas effacer de verrou actif à l'aveugle.

**Changelog APT local :** apt-listchanges et l'avertissement de permission _apt sur un fichier dans /root ont été observés, sans empêcher la configuration du paquet.

## 6. Références

- [README principal](../README.md)
- [CHANGELOG](../CHANGELOG.md)
- [Notes de version 1.0.5](../RELEASE_NOTES_v1.0.5.md)
- [SHA-256](../SHA256SUMS_v1.0.5.txt)
- [Documentation historique v1.0.4](DOSSIER_TECHNIQUE_UGREEN_LED_COMPLETE_v1.0.4.md)