# Heishamon by Lutarym

[English](README.md) · [Deutsch](README.de.md) · **Français** · [日本語](README.ja.md)

Intégration Home Assistant pour les pompes à chaleur Panasonic Aquarea via HeishaMon, sans MQTT, directement par l'interface HTTP.

Version 1.9.0

## Ce que fait l'intégration

Elle lit `http://<ip>/json` et crée un capteur pour chacun des 144 topics HeishaMon. Si la carte les fournit, elle ajoute les valeurs de puissance précises (XTOP), les valeurs de la carte optionnelle (OPT), les sondes de température 1-Wire et les compteurs S0. Les commandes d'écriture passent par `http://<ip>/command?Commande=Valeur`.

Tous les noms de topics, commandes, plages de valeurs et codages proviennent du code source et de la documentation du micrologiciel HeishaMon (`decode.h`, `commands.h`, `commands.cpp`, `MQTT-Topics.md`, `OptionalPCB.md` dans [heishamon/HeishaMon](https://github.com/heishamon/HeishaMon)), ils ne sont pas devinés.

## Prérequis

- Home Assistant 2024.11.0 ou plus récent
- Carte HeishaMon accessible sur le réseau

## Installation

### Manuelle

1. Copier le dossier `custom_components/heishamon_lutarym` dans `<config>/custom_components/`
2. Redémarrer Home Assistant
3. Paramètres, Appareils et services, Ajouter une intégration, "Heishamon by Lutarym"

### HACS

Ajouter le projet comme dépôt personnalisé (Custom Repository) avec la catégorie **Integration**, puis l'installer et redémarrer Home Assistant.

## Configuration

| Champ | Signification |
|---|---|
| Adresse IP | adresse de la carte HeishaMon |
| Nom d'utilisateur, mot de passe | seulement si définis sur le HeishaMon |
| Intervalle | intervalle en secondes, défaut 5, plage 1 à 300 |
| Lecture seule | activé : capteurs uniquement. Désactivé : commandes en plus |
| Lissage des valeurs | atténue les sauts des températures en nombres entiers |
| Répétitions requises | combien de fois une nouvelle valeur doit être confirmée, 2 à 20 |
| Compteur électrique externe | facultatif, capteur de puissance pour la pompe à chaleur seule, par exemple un Shelly |
| Durée maximale de charge | pour la charge d'eau chaude forcée, minutes, par défaut 120, plage 15 à 240 |
| Début au plus tôt et au plus tard | plage horaire pour le début de la charge d'eau chaude, heures pleines, par défaut 11 h à 17 h, la dernière heure est incluse. Si elle ne convient pas à la période de besoin, la période de besoin est prioritaire |
| Contact SG Ready 1 et 2 | facultatif, deux entités (interrupteur, capteur binaire ou entrée) qui reflètent les contacts SG Ready de l'onduleur ou du gestionnaire d'énergie, activé = fermé. Choisir les deux ou laisser les deux vides, voir la section SG Ready |

L'intervalle, le mode de commande, le lissage et le compteur électrique peuvent être modifiés ensuite via "Configurer". L'adresse, le nom d'utilisateur et le mot de passe via "Reconfigurer". Si l'adresse change, l'appareil, les entités et l'historique sont conservés.

## Entités

Un appareil, contenant :

| Type | Nombre | Quand |
|---|---|---|
| Capteurs TOP0 à TOP143 | 144 | toujours |
| Capteurs XTOP0 à XTOP5 (puissances précises) | 6 | si la pompe à chaleur les envoie (série K/L et plus récentes) |
| Capteurs OPT0 à OPT6 | 7 | si l'émulation de la carte optionnelle est activée dans HeishaMon |
| Sondes de température 1-Wire | une par sonde | si 1-Wire est activé dans HeishaMon |
| Compteurs S0, puissance et index | deux par port | si S0 est activé dans HeishaMon |
| COP chauffage, COP eau chaude | 2 | toujours |
| Sélection Source du COP | 1 | avec un compteur électrique externe, aussi en lecture seule |
| Valeurs réglables (Number) | 36 | seulement avec commande |
| Interrupteurs | 17 | seulement avec commande |
| Listes de sélection | 11 | seulement avec commande |
| Bouton "Réinitialiser le défaut" | 1 | seulement avec commande |
| Carte optionnelle : 8 valeurs, 2 interrupteurs, 3 sélections | 13 | seulement avec commande et émulation active |

XTOP, OPT, 1-Wire et S0 sont détectés au chargement de l'intégration. S'ils sont ajoutés plus tard, recharger l'intégration.

Les noms affichés suivent la langue de Home Assistant. Sont disponibles l'allemand, l'anglais, le français et le japonais. Si la langue n'en fait pas partie, l'anglais est utilisé. L'ID d'entité contient l'adresse de la carte et le numéro TOP et reste indépendant de la langue, les automatisations ne cassent donc pas lors d'un changement de langue.

Exemple pour le topic TOP5 à l'adresse 192.168.1.50 (`sensor.heishamon_192_168_1_50_top5`) :

| Langue | Nom affiché |
|---|---|
| Allemand | TOP5 Rücklauftemperatur |
| Anglais | TOP5 Return water temperature |
| Français | TOP5 Température retour d'eau |
| Japonais | TOP5 戻り水温度 |

Les noms sont volontairement formulés pour être compréhensibles plutôt que traduits mot à mot. `Ipm_Temp` devient par exemple "Température électronique de puissance", `Sterilization_State` devient "Stérilisation en cours".

La description en clair fournie par HeishaMon est disponible dans l'attribut `beschreibung` de chaque entité.

### COP

Le chauffage et l'eau chaude sont calculés séparément. Le COP est l'énergie thermique divisée par l'énergie électrique du cycle en cours, quelle que soit sa durée. Un cycle commence au démarrage du compresseur et se termine lorsque le compresseur s'arrête ou que la vanne trois voies (TOP20) change de mode. L'état est ensuite "inconnu". Le dégivrage fait partie du cycle, car il consomme de l'électricité et retire de la chaleur à l'eau. Le refroidissement n'est pas pris en compte.

L'énergie est additionnée à chaque interrogation, comme puissance multipliée par le temps écoulé depuis l'interrogation précédente.

La sélection Source du COP détermine l'origine de la valeur affichée. Le changement est immédiat, les deux calculs tournent toujours en arrière-plan. Le choix est conservé après un redémarrage.

| Source du COP | Énergie thermique | Énergie électrique |
|---|---|---|
| Pompe à chaleur | selon la pompe à chaleur | selon la pompe à chaleur |
| Mesuré (compteur électrique) | débit volumique × masse volumique × capacité thermique × (départ − retour) | compteur électrique externe |

La masse volumique et la capacité thermique de l'eau sont tirées de tables à la température moyenne de l'eau. Avec du glycol dans le circuit, le COP mesuré n'est donc pas correct.

Les appareils de la série K/L et plus récents transmettent des valeurs de puissance précises (XTOP0 à XTOP5), qui sont alors utilisées. Les appareils plus anciens ne transmettent la puissance que par paliers de 200 W, le COP selon la pompe à chaleur y est donc approximatif. L'attribut `werte` indique les valeurs utilisées (XTOP ou TOP).

Le compteur électrique doit mesurer uniquement la pompe à chaleur et indiquer la puissance en W, kW, mW ou MW.

Si le COP dépasse la limite de Carnot (maximum théorique issu des températures de départ et extérieure), il est physiquement impossible et s'affiche comme "inconnu".

Attributs du capteur : `quelle`, `waermemenge_kwh`, `strommenge_kwh`, `laufzeit_min`.

## Commande

Important : la carte HeishaMon répond "OK" à chaque commande, même si elle rejette une valeur. L'intégration vérifie donc chaque valeur avant l'envoi et affiche une erreur dans l'interface si elle est hors de la plage valide. Si la carte n'est pas joignable, une erreur s'affiche également.

### Valeurs réglables

| Topic | Commande | Plage |
|---|---|---|
| TOP9 | SetDHWTemp | 40 à 75 °C |
| TOP27, TOP34 | SetZ1/Z2HeatRequestTemperature | voir zones |
| TOP28, TOP35 | SetZ1/Z2CoolRequestTemperature | voir zones |
| TOP77 | SetHeatingOffOutdoorTemp | 5 à 35 °C |
| TOP78 | SetHeaterOnOutdoorTemp | -15 à 20 °C |
| TOP95 | SetMaxPumpDuty | 64 à 254 |
| TOP23 | SetFloorHeatDelta | 1 à 15 K |
| TOP24 | SetFloorCoolDelta | 1 à 15 K |
| TOP22 | SetDHWHeatDelta | -12 à -2 K |
| TOP113 | SetBufferDelta | 0 à 10 K |
| TOP131 | SetBivalentStartTemp | -15 à 35 °C |
| TOP134 | SetBivalentAPStartTemp | -15 à 35 °C |
| TOP135 | SetBivalentAPStopTemp | -15 à 35 °C |
| TOP70 | SetSterilizationTemp | 55 à 75 °C |
| TOP71 | SetSterilizationMaxTime | 5 à 60 min par pas de 5 |
| TOP96 | SetHeaterDelayTime (série J seulement) | 0 à 254 min * |
| TOP97 | SetHeaterStartDelta (série J seulement) | -127 à 127 K * |
| TOP98 | SetHeaterStopDelta (série J seulement) | -127 à 127 K * |
| TOP29 à TOP32, TOP72 à TOP75, TOP82 à TOP89 | SetCurves (courbes de chauffage et de refroidissement, zones 1 et 2) | -127 à 127 °C * |

\* La documentation HeishaMon n'indique aucune plage. Les limites sont celles du codage dans le micrologiciel. Les valeurs acceptées par la pompe à chaleur ne sont pas connues.

Chaque point de courbe est envoyé séparément. La petite carte HeishaMon (ESP8266) ne traite que 128 octets par requête, la courbe entière n'y tient pas.

### Zones

Selon la documentation HeishaMon, la plage valide dépend du fonctionnement de la zone, sur courbe de chauffe ou en température directe. La pompe à chaleur l'indique dans TOP76 (chauffage) et TOP81 (refroidissement). Le réglage adapte sa plage en conséquence.

| | Courbe (décalage) | Température directe |
|---|---|---|
| Chauffage | -5 à 5 | 20 à 75 °C |
| Refroidissement | -5 à 5 | 5 à 20 °C |

Pour le chauffage direct, la documentation indique "20 au maximum". 75 °C est la consigne d'eau la plus haute documentée par HeishaMon. Le maximum réel dépend du modèle.

Selon la documentation HeishaMon, en mode thermostat ou sonde, la température directe ne se règle pas avec ces valeurs, mais avec le point haut de la courbe de chauffe.

### Listes de sélection

| Commande | Options |
|---|---|
| SetOperationMode | Chauffage, refroidissement, auto, eau chaude, chauffage + eau chaude, refroidissement + eau chaude, auto + eau chaude |
| SetQuietMode | Arrêt, niveau 1 à 3 |
| SetPowerfulMode | Arrêt, 30, 60, 90 minutes |
| SetZones | Zone 1, zone 2, les deux |
| SetExternalPadHeater | Désactivé, type A, type B |
| SetBivalentMode | Alternatif, parallèle, parallèle avancé |
| SetHeatingControl | Confort, efficacité |
| SetSmartDHW | Variable, standard |
| SetQuietModePriority | Bruit, capacité |
| SetPumpFlowrateMode | Delta T, débit maximal |
| SetDHWSensorSelection | Haut, milieu (série K/L All-in-One seulement) |

La pompe à chaleur indique aussi les modes "Auto (froid)" et "Auto (froid) + eau chaude". Ils sont affichés comme auto et auto + eau chaude.

### Interrupteurs et bouton

17 interrupteurs, dont marche/arrêt de la pompe à chaleur, eau chaude forcée, dégivrage forcé, lancement de la stérilisation, chauffage de secours, mode vacances, programmation, ballon tampon, commandes externes, régulation bivalente et les résistances d'appoint pour le chauffage et l'eau chaude.

Le bouton "Réinitialiser le défaut" acquitte une erreur en cours de la pompe à chaleur (par exemple H72), comme la touche de réinitialisation de la télécommande.

### Carte optionnelle

Seulement si l'émulation de la carte optionnelle est activée dans HeishaMon. Selon la documentation HeishaMon, elle est expérimentale, et la pompe à chaleur passe en veille avec l'erreur H74 si la carte cesse d'émettre pendant environ 40 secondes. Lire d'abord [OptionalPCB.md](https://github.com/heishamon/HeishaMon/blob/master/OptionalPCB.md).

| Commande | Type |
|---|---|
| SetSmartGridMode | Sélection : normal, capacité 1, pompe à chaleur et eau chaude arrêtées, capacité 2 |
| SetExternalThermostat1State, SetExternalThermostat2State | Sélection : aucune demande, refroidissement, chauffage, les deux |
| SetHeatCoolMode, SetCompressorState | Interrupteur |
| SetDemandControl | Valeur 43 à 234 (selon la documentation 5 % à 100 %) |
| SetPoolTemp, SetBufferTemp, SetZ1RoomTemp, SetZ1WaterTemp, SetZ2RoomTemp, SetZ2WaterTemp, SetSolarTemp | Température -78 à 120 °C |

La carte ne renvoie pas ces valeurs. La dernière valeur réglée est affichée et conservée après un redémarrage. `SetOptPCBByte9` n'est pas intégré, la documentation ne décrit pas sa signification.

## Valeurs à partir du micrologiciel 4.3.0

HeishaMon 4.3.0 a ajouté 55 valeurs du menu installateur et des états réels (TOP144 à TOP198) ainsi que cinq commandes. L'intégration ne crée les nouveaux capteurs que si la carte les fournit. Les nouvelles commandes n'apparaissent qu'avec le micrologiciel 4.3.0 ou plus récent, car un micrologiciel plus ancien répond à toute commande par HTTP 200 mais ignore celles qu'il ne connaît pas.

| Commande | Entité | Plage (selon HeishaMon commands.h) |
|---|---|---|
| SetRoomOperationMaxTime | TOP158 Durée max. chauffage | 30 à 7620 minutes, par pas de 30 |
| SetDHWHeatupMaxTime | TOP159 Durée max. chauffe eau chaude | 1 à 254 minutes |
| SetHeatToCoolTemp | TOP79 | -127 à 127 °C |
| SetCoolToHeatTemp | TOP80 | -127 à 127 °C |
| SetQuietModeSchedule | interrupteur « Mode silencieux programmé », état TOP3 | marche, arrêt |

Nouvelles valeurs importantes : TOP158 et TOP159 (alternance chauffage et eau chaude), réglages SG Ready (TOP149, TOP154 à TOP157, TOP184 à TOP192), corrections de sondes (TOP177, TOP178, TOP193, TOP195, TOP196), puissance nominale et T-CAP (TOP197, TOP198). Si des groupes de topics sont désactivés dans HeishaMon, les entités correspondantes manquent.

## Analyse de fonctionnement

Toujours active, aussi en lecture seule. L'électricité vient du compteur externe s'il est défini, sinon des valeurs de la pompe à chaleur. Conservation 8 semaines. Pour chaque valeur, il est expliqué ce qu'elle signifie et ce qu'on peut en faire.

| Entité | Ce qu'elle montre | Ce qu'on en fait |
|---|---|---|
| Démarrages du compresseur 24 h | nombre de démarrages du compresseur sur les dernières 24 heures. Attributs : démarrages par jour sur 7 jours, cycle le plus long, démarrages pour l'eau chaude, compteur de la pompe à chaleur (TOP12) | Chaque démarrage coûte du rendement et de l'usure. Beaucoup de démarrages par jour indiquent que la pompe à chaleur produit plus de chaleur que la maison n'en prend, par exemple courbe de chauffe trop haute ou débit trop faible. |
| Durée moyenne par démarrage | durée moyenne d'un cycle du compresseur | Des cycles longs valent mieux que beaucoup de cycles courts. |
| Cycles courts du compresseur 24 h | cycles de moins de 10 minutes | Si ce nombre est élevé, vérifier courbe de chauffe, hystérésis et ballon tampon. |
| COP dernière charge d'eau chaude | chaleur divisée par électricité de la dernière charge. Attributs : début, durée, température extérieure, kWh, part PV | Plus il est élevé, moins l'eau chaude coûte. |
| Heure de départ eau chaude la plus efficace | heure de départ avec le meilleur COP moyen (au moins 2 charges). Attributs : COP par heure de départ et par température extérieure | Montre avec vos propres données si la charge à l'heure la plus chaude est rentable. |
| Coût dernière charge d'eau chaude, coût de l'eau chaude par jour | électricité fois prix (option « Prix de l'électricité »). Avec un capteur de soutirage, seule l'électricité du réseau compte | Base pour des décisions comme une température de ballon plus basse. |
| Dégivrages 24 h | nombre, durée et électricité des dégivrages. Attribut : nombre sur 7 jours par température extérieure | Le dégivrage est normal par froid humide. Si les dégivrages se multiplient à une température où ce n'était pas le cas avant, vérifier l'unité extérieure (circulation d'air libre, glace). |
| Départ au dessus de la consigne | de combien de degrés la température de départ dépasse sa consigne en chauffage (7 jours). Attribut : départ réel et consigne par température extérieure | Montre le comportement de la courbe de chauffe. Chaque degré de départ en moins améliore le rendement. Si les pièces restent assez chaudes, la courbe peut être abaissée progressivement. |
| Écart de température chauffage, écart de température eau chaude | différence entre départ et retour, compresseur en marche (7 jours), avec débit | Un écart nettement trop petit ou trop grand indique un réglage de pompe inadapté. Discuter des changements avec l'installateur. |
| Part PV de la pompe à chaleur aujourd'hui | part de l'électricité de la pompe à chaleur qui ne vient pas du réseau (PV ou batterie). Nécessite l'option « Capteur de soutirage réseau ». Attribut : 7 jours | Base pour placer les charges sur le surplus PV. |
| Durée résistance d'appoint aujourd'hui | minutes avec résistance active (TOP60 ou TOP61). Attributs : dernière activité, 7 jours, heures de fonctionnement de la résistance eau chaude (TOP91) | À chaque mise en marche de la résistance, Home Assistant affiche une notification. |

Nouvelles options dans « Configurer » :

| Option | Signification |
|---|---|
| Capteur de soutirage réseau | puissance du réseau, positif = soutirage, négatif = injection. Nécessaire pour la part PV |
| Prix de l'électricité | centimes par kWh, 0 = pas de calcul des coûts |

## Analyse de l'eau chaude

Toujours active, aussi en lecture seule. Basée sur TOP10 (température du ballon), TOP20 (vanne trois voies, 1 = eau chaude), TOP2 (charge forcée) et TOP9 (consigne). Au démarrage, l'intégration reprend les données plus anciennes de l'historique de Home Assistant (souvent 10 jours), ensuite elle collecte elle même. Conservation 8 semaines.

| Entité | Signification |
|---|---|
| Charges d'eau chaude 24 h | nombre de charges des dernières 24 heures. Attributs : dont forcées, total, durée de charge typique, données depuis |
| Durée de tenue dernière charge complète | heures entre la fin de la dernière charge complète et le début de la charge régulière suivante. Attributs : température de charge, température de recharge, heures |
| Durée de tenue moyenne | moyenne sur toutes les périodes évaluées. Attributs : médiane, nombre, durée moyenne par température de charge, température de recharge moyenne |
| Température de recharge eau chaude | température du ballon au début de la dernière charge régulière |
| Heure de charge optimale lundi à dimanche | 7 entités, début de charge recommandé par jour de la semaine |

Termes :
- Charge : la vanne trois voies est sur eau chaude. Les interruptions de moins de 10 minutes (par exemple dégivrage) comptent comme une seule charge.
- Charge complète : la température du ballon atteint la consigne.
- Durée de tenue : de la fin d'une charge complète jusqu'à la charge régulière suivante (pas une charge forcée). Si la charge suivante est forcée, la période n'est pas comptée, car la pompe à chaleur n'aurait pas encore rechargé d'elle même.
- Consommation : baisse de la température du ballon en dehors des charges. La première heure après une charge ne compte pas, le ballon se mélange encore. Seule une baisse sous la valeur la plus basse depuis la dernière charge est comptée. Si la sonde oscille simplement entre deux valeurs (par exemple 55 et 56 °C), cela ne compte pas comme consommation.

Heure de charge optimale : la charge doit être terminée peu avant la consommation principale du jour de la semaine, indépendamment de la température extérieure. La consommation principale correspond aux deux heures consécutives avec la consommation moyenne la plus élevée ce jour là. Début de charge = début de la consommation principale moins la durée de charge typique (médiane des charges complètes), arrondi vers le bas à 15 minutes. Il faut au moins 3 jours évalués de ce jour de la semaine et 1 K de consommation, sinon la valeur est inconnue. L'attribut `verbrauch_k_je_stunde` indique la consommation moyenne par heure en kelvin. La charge quotidienne n'est pas modifiée, la valeur sert uniquement à l'affichage.

## Vérification des mises à jour du micrologiciel

L'entité « Micrologiciel » (`update.heishamon_<IP>_firmware`) affiche le micrologiciel HeishaMon installé et la dernière version de production. Vérification toutes les 6 heures.

- Installé : lu sur la page d'accueil du HeishaMon.
- Dernière : les développeurs de HeishaMon marquent toutes les versions GitHub comme préversion. La version de production valide est donc lue dans la phrase « The latest production release is ... » de [binaries/README.md](https://github.com/heishamon/HeishaMon/tree/main/binaries), que le projet met à jour à chaque publication.
- Un micrologiciel nightly, alpha ou compilé soi même n'a pas de numéro de version comparable et ne déclenche pas de message de mise à jour.
- L'intégration n'installe rien. Le micrologiciel diffère pour la petite carte (ESP8266) et la grande carte (ESP32-S3), un mauvais fichier rend la carte inutilisable. Mettre à jour via l'interface web de HeishaMon (menu Firmware) avec le fichier de votre carte.

## Eau chaude à l'heure la plus chaude

Facultatif. Souvent l'eau chaude dure 24 heures ou plus, et la pompe à chaleur recharge à un moment froid, par exemple la nuit. Cette fonction force la charge une fois par jour à l'heure où la température extérieure est la plus élevée. La pompe à chaleur fonctionne alors avec un meilleur rendement.

Configuration : sur l'appareil, régler la sélection « Source météo » et les heures « Eau chaude nécessaire à partir de » et « Eau chaude nécessaire jusqu'à », puis activer l'interrupteur « Eau chaude à l'heure la plus chaude ». La sélection affiche toutes les entités météo avec prévision horaire, par exemple l'entité Met.no créée par Home Assistant lors de la première configuration ou une entité externe comme Open-Meteo. « Automatique » prend la première trouvée, Met.no en priorité, et passe à la suivante si une source ne fournit pas de prévision. Si aucune n'est trouvée, ajouter d'abord une intégration météo, par exemple « Meteorologisk institutt (Met.no) », qui utilise la position de Home Assistant. Une entité météo choisie dans « Configurer » jusqu'à la version 1.7 est reprise. Fonctionne uniquement avec commande (lecture seule désactivée).

Période de besoin : l'eau chaude est nécessaire de « à partir de » à « jusqu'à », par défaut 18 h à 22 h. La charge est terminée à « à partir de » et ne tourne jamais pendant la période de besoin. La recherche porte donc uniquement sur la période entre « jusqu'à » (fin de la période de besoin précédente) et « à partir de » moins la durée de charge attendue. La durée de charge attendue est la durée maximale de chauffe de l'eau chaude de la pompe à chaleur (TOP159, à partir de HeishaMon 4.3.0), au plus la durée maximale réglée. Sans TOP159, la durée maximale s'applique. Exemple : à partir de 18 h, TOP159 60 minutes, début au plus tard 17 h. Si « à partir de » est le matin, par exemple 6 h à 22 h, la charge a lieu la nuit, à l'heure la plus chaude entre 22 h et 5 h.

Fonctionnement :

1. Toutes les 30 minutes, la prévision horaire est lue. L'heure prévue est celle de la température la plus élevée, à partir de maintenant, qui se trouve dans la plage horaire de début (par défaut 11 h à 17 h) et se termine à temps avant « à partir de ». Si aucune heure de la plage horaire ne se trouve dans cette période, la période de besoin est prioritaire et la plage horaire est ignorée. Si deux heures ont la même température, la plus tôt est retenue. Si la prochaine période de besoin est déjà couverte ou s'il ne reste plus assez de temps, la suivante est planifiée, si la prévision va jusque là. Le plan ne passe à une autre heure que si celle ci est prévue au moins 0,5 °C plus chaude. À partir de 60 minutes avant le début prévu, le plan est fixé.
2. À l'heure prévue, « Forcer l'eau chaude » (`SetForceDHW`) est activé, une fois par période de besoin. Avant cela, on vérifie :
   - Le mode de fonctionnement comprend il l'eau chaude ? Selon la documentation HeishaMon, le forçage n'agit qu'alors. Sinon, la journée est sautée.
   - Le ballon est il sous sa consigne ? Sinon, la journée est sautée.
3. La pompe à chaleur arrête elle même le forçage dès que le ballon atteint sa température d'arrêt. Selon le manuel de service Panasonic, c'est, sans résistance d'appoint, la consigne + 1 °C pendant 20 secondes. L'intégration n'interrompt pas la charge. Elle ne désactive le forçage que lorsque la durée maximale est écoulée ou que l'interrupteur est désactivé. La charge n'est considérée comme terminée que lorsque la pompe à chaleur signale le forçage comme désactivé. D'ici là, la commande d'arrêt est répétée toutes les 3 minutes.
4. Si la pompe à chaleur ne confirme pas le forçage dans les 3 minutes, la tentative est considérée comme non acceptée.

Entités :

| Entité | Signification |
|---|---|
| Interrupteur « Eau chaude à l'heure la plus chaude » | active ou désactive la fonction. Désactiver arrête une charge en cours. Conservé après un redémarrage |
| Capteur « Charge d'eau chaude prévue » | date et heure prévues, après la charge déjà celles de la prochaine période de besoin. Attributs : statut, température maximale, jour traité, début, durée maximale, entité météo utilisée, nécessaire à partir de (date et heure), durée de charge attendue |
| Heure « Eau chaude nécessaire à partir de » | à partir de ce moment le ballon doit être chargé. Par défaut 18:00. Conservé après un redémarrage |
| Heure « Eau chaude nécessaire jusqu'à » | jusqu'à ce moment l'eau chaude est nécessaire, pas de charge entre les deux. Par défaut 22:00. Conservé après un redémarrage |
| Sélection « Source météo » | « Automatique » ou une entité météo avec prévision horaire. Attribut : genutzt (utilisée). Conservé après un redémarrage |
| Capteur « Dernière charge d'eau chaude » | date et heure du début de la dernière charge forcée. Conservé après un redémarrage |

L'interrupteur, les heures et la source météo apparaissent sur la page de l'appareil dans la section « Configuration », de même que la sélection « Source du COP ». Le nom de cette section est défini par Home Assistant, l'intégration ne peut pas le modifier.

Valeurs de l'attribut `status` : `geplant` (prévu), `laeuft` (en cours), `erledigt` (terminé), `uebersprungen_speicher_voll` (ballon plein), `uebersprungen_modus_ohne_warmwasser` (mode sans eau chaude), `nicht_angenommen` (non accepté), `beendet_hoechstdauer` (durée maximale atteinte), `keine_vorhersage` (pas de prévision), `aus` (désactivé), `fehler_befehl` (commande échouée, répétée chaque minute), `beenden_nicht_bestaetigt` (la pompe à chaleur signale encore le forçage après la commande d'arrêt, répétée toutes les 3 minutes). Depuis 1.9.0 en plus : `uebersprungen_sg_ready_geladen` (le ballon était déjà plein pendant le surplus SG Ready), `wartet_sg_ready_sperre` (SG Ready signale un blocage, démarrage dès sa fin), `wartet_sterilisation` (la protection anti-légionelles est en cours).

Remarque : la documentation HeishaMon ne précise pas si la pompe à chaleur utilise la résistance d'appoint lors du forçage de l'eau chaude. À vérifier sur votre installation. C'est pourquoi la fin de la charge est surveillée et limitée par la durée maximale.

## SG Ready

Facultatif. De nombreux onduleurs et gestionnaires d'énergie pilotent la pompe à chaleur via les deux contacts SG Ready. Avec une vraie carte optionnelle, HeishaMon ne transmet pas cet état. L'intégration le lit donc à partir de deux entités choisies sous « Configurer » (« Contact SG Ready 1 » et « Contact SG Ready 2 »). Conviennent les interrupteurs, capteurs binaires et entrées, activé = contact fermé. Si les deux champs sont vides, la fonction est désactivée.

| Contact 1 | Contact 2 | État |
|---|---|---|
| activé | désactivé | 1 Blocage |
| désactivé | désactivé | 2 Fonctionnement normal |
| désactivé | activé | 3 Recommandation de mise en marche (surplus PV) |
| activé | activé | 4 Ordre de démarrage |

Correspondance selon SMA (configuration de l'interface SG Ready) et E3/DC (documentation SG Ready). Si un appareil nomme les contacts dans l'autre sens, inverser les deux champs.

Effet sur « Eau chaude à l'heure la plus chaude » :

- Si SG Ready signale l'état 1 (blocage) à l'heure prévue, la charge attend et démarre dès la fin du blocage. Si la période de besoin a déjà commencé, elle est annulée.
- Si le ballon a atteint la consigne pendant l'état 3 ou 4 depuis la fin de la période de besoin précédente, la charge prévue est annulée (statut `uebersprungen_sg_ready_geladen`).

L'intégration ne commute pas les contacts SG Ready, elle les lit seulement.

| Entité | Signification |
|---|---|
| Capteur « État SG Ready » | blocage, fonctionnement normal, recommandation de marche (surplus) ou ordre de démarrage. Présent uniquement si les deux contacts sont choisis. Attributs : état en nombre de 1 à 4, les deux entités de contact |

## Protection anti-légionelles automatique

Facultative et désactivée par défaut. La plupart des pompes à chaleur ont leur propre programme anti-légionelles avec un planning hebdomadaire. Cette fonction lance à la place le programme de la pompe à chaleur au moment le plus chaud. En Allemagne, il n'existe pas de règles fixes pour les maisons individuelles et bifamiliales ; l'Office fédéral de l'environnement (UBA) recommande de maintenir le ballon en permanence à au moins 55 à 60 °C. Fonctionne uniquement avec le pilotage (lecture seule désactivée) et utilise la source météo de « Eau chaude à l'heure la plus chaude ».

Déroulement :

1. La stérilisation est due « Intervalle de la protection anti-légionelles » jours après la dernière, la première fois après l'activation. Par défaut 7 jours, plage 1 à 30.
2. La planification a lieu toutes les 30 minutes : d'abord le jour le plus chaud entre aujourd'hui (au plus tôt le lendemain de la dernière stérilisation) et le jour d'échéance, puis l'heure la plus chaude de ce jour. Pour les jours couverts par la prévision horaire, la température horaire la plus élevée compte ; pour les jours suivants, la température maximale de la prévision journalière. Tant que les heures du jour choisi ne sont pas encore prévues, 14 h s'applique provisoirement. Une replanification n'a lieu qu'à partir de 0,5 °C d'écart ; à partir de 60 minutes avant le début, le plan est fixé.
3. Sans prévision météo, la stérilisation a lieu le jour d'échéance à 14 h.
4. À l'heure prévue, « Forcer la stérilisation » (`SetForceSterilization`) est activé. La température et la durée de maintien viennent des réglages de la pompe à chaleur (TOP70, TOP71) ; l'intégration ne règle aucune température. Avant, elle vérifie si le mode de fonctionnement inclut l'eau chaude. Sinon, la prochaine tentative a lieu au plus tôt le lendemain.
5. Elle attend tant qu'une charge d'eau chaude forcée est en cours ou que SG Ready signale l'état 1 (blocage). Inversement, la charge d'eau chaude attend pendant la stérilisation.
6. La stérilisation est terminée quand la pompe à chaleur signale à nouveau TOP69 à 0. Si elle dure plus longtemps que la durée maximale de la charge d'eau chaude plus la durée de maintien, elle est arrêtée. Si la pompe à chaleur ne confirme pas le démarrage dans les 3 minutes, la prochaine tentative a lieu au plus tôt le lendemain.

Selon une notice d'installation Panasonic (séries H et J), la stérilisation utilise la résistance d'appoint si nécessaire. Ce qui se passe lorsque la résistance est désactivée n'est pas documenté. La température atteinte est donc affichée dans le capteur.

| Entité | Signification |
|---|---|
| Interrupteur « Protection anti-légionelles automatique » | active ou désactive la fonction, désactivée par défaut. Désactiver arrête une stérilisation en cours |
| Nombre « Intervalle de la protection anti-légionelles » | jours entre deux stérilisations, 7 par défaut |
| Capteur « Protection anti-légionelles planifiée » | date et heure prévues. Attributs : statut, provisoire, température prévue, échéance, intervalle, dernière stérilisation, température atteinte, dernier résultat, début, température de stérilisation et durée de maintien de la pompe à chaleur, entité météo utilisée |

Valeurs de l'attribut `status` : `aus` (désactivé), `geplant` (prévu), `geplant_ohne_vorhersage` (prévu sans prévision), `laeuft` (en cours), `erledigt` (terminé), `beendet_hoechstdauer` (durée maximale atteinte), `nicht_angenommen` (non accepté), `uebersprungen_modus_ohne_warmwasser` (mode sans eau chaude), `wartet_warmwasserladung` (attend la charge d'eau chaude), `wartet_sg_ready_sperre` (attend la fin du blocage SG Ready), `fehler_befehl` (commande échouée), `beenden_nicht_bestaetigt` (arrêt non confirmé).

## Limitations connues

- Les zones sont représentées par Number et Select, il n'y a pas d'entité Climate.
- La section OpenTherm de la carte n'est pas exploitée.
- Les plages de valeurs proviennent de la documentation HeishaMon et peuvent varier selon le modèle de pompe à chaleur.
- Les commandes de la carte optionnelle et la correspondance SmartGrid suivent la documentation HeishaMon mais n'ont pas été testées sur une pompe à chaleur.
- Les traductions française et japonaise n'ont pas été vérifiées par des locuteurs natifs.
- « Eau chaude à l'heure la plus chaude » a été testée avec des données simulées, pas encore sur une pompe à chaleur.
- SG Ready et « Protection anti-légionelles automatique » ont été testés avec des données simulées, pas encore sur une pompe à chaleur.

## Licence

GNU General Public License v3.0 (GPL-3.0), voir LICENSE. Copyright 2026 Lutarym
