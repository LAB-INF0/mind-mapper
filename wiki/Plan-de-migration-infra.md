<img src="https://raw.githubusercontent.com/LAB-INF0/mind-mapper/main/docs/captures/clair/modele-infra.png" alt="Onglet Modèles : le plan de migration, déménagement ou intégration avec ses blocs à cocher">

**Un plan complet, prêt à partir.** L'onglet **Modèles** propose, au-dessus de votre bibliothèque, un modèle fourni avec l'application : « Plan de migration, déménagement ou intégration d'infrastructure ». Il reprend ce qu'on fait sur un vrai chantier système et réseau, du cadrage jusqu'au passage en MCO, avec pour chaque tâche qui la fait, quand et comment.

## Le socle et les blocs

Le socle est toujours là :

1. **Cadrage et gouvernance** : périmètre et critères de réussite, matrice RACI, fenêtre et gel des changements, demande au CAB, communication aux utilisateurs, annuaire des contacts et circuit d'escalade.
2. **Audit et découverte des cibles**, avant toute action : accès en lecture seule et accord écrit pour les scans, inventaire par catégorie d'équipement, découverte réseau (scans, tables ARP et MAC, voisins LLDP / CDP, baux DHCP, écarts entre l'IPAM et le réel), configurations, versions et fin de support, **inventaire de toutes les liaisons**, matrice des flux, recensement des adresses IP écrites en dur, entretiens avec les métiers, puis un rapport d'audit validé. La conception attend ce rapport.
3. **État initial juste avant** : sauvegardes avec restauration testée, relevé « avant » des pings, routes, services et de l'état des tunnels.
4. **Conception** : plan d'adressage ancien → nouveau, VLAN et routage, liaisons cibles et changements à demander aux partenaires et à l'opérateur, DHCP, DNS et services à redéclarer (NTP, syslog, SNMP, clients RADIUS), règles firewall, DAT, plan de retour arrière.
5. **Préparation** : partenaires et opérateurs prêts (configuration IPsec reçue, ticket MPLS planifié, contact joignable le jour J), matériel préconfiguré, répétition sur maquette, comptes temporaires, TTL DNS abaissés, accès hors bande vérifié, matériel de secours.
6. **Jour J** : go / no-go avec ses critères, annonce, sauvegarde finale, puis la bascule des blocs choisis.
7. **Contrôles après bascule** : accessibilité (ping, TCP, web, DNS), routes (tables, traceroute, routage asymétrique, MTU), liaisons (tunnels IPsec en phase 1 et 2 avec trafic dans les deux sens, sessions BGP du MPLS, VPN SSL testé de l'extérieur avec la MFA, SD-WAN, bascule sur le lien de secours, télémaintenance des prestataires), supervision.
8. **Plan de tests** : scénarios écrits à l'avance, tests techniques, tests par métier, non-régression.
9. **Décision** : le point de non-retour, puis l'annonce de fin.
10. **Recette** : procès-verbal et levée des réserves.
11. **Support après intervention** : présence sur site à la reprise, hypercare de 5 jours ouvrés, 3 semaines de suivi, transmission au N1 et au N2, nettoyage de ce qui était provisoire, passage en MCO, rapport et retour d'expérience.

Les blocs se cochent avant de créer l'intervention, selon le chantier :

| Bloc | Ce qu'il ajoute |
|---|---|
| Déménagement | Visite du site cible, liens opérateurs, énergie et climatisation, implantation des baies, transport, démontage, remontage, remise en service dans l'ordre |
| Câblage | Plan de brassage, pose et étiquetage, certification des liens, brassage du jour J, photos et plan livré |
| Migration domaine A vers B | Approbation et DNS entre domaines, comptes et groupes avec l'historique des SID, GPO, PKI, postes, serveurs, applications, retrait de l'ancien domaine |
| DMZ | Flux exposés, NAT et filtrage, reverse proxy ou WAF, certificats, durcissement, scan avant ouverture, journaux vers le SIEM |
| Re-IP réseau | Tiers prévenus, firewall, cœur de réseau, wifi, imprimantes, IoT, machines industrielles, alarmes, ToIP, GTB / BMS |
| Re-IP système | Serveurs, PC, visio, GPS et horloges, TV connectées |

Un bloc décoché ne laisse aucune trace : pas de tâche orpheline, pas de dépendance cassée. Le nombre de tâches s'affiche au fur et à mesure qu'on coche.

## Les liaisons

L'inventaire des liaisons est un tableau dans la tâche du même nom : une ligne par type, avec ce qu'il faut relever et qui contacter. Tunnels IPsec (pairs, IP publiques, paramètres des phases 1 et 2, réseaux chiffrés, PSK ou certificats), MPLS (circuit, CE / PE, BGP ou statique, préfixes, QoS), VPN SSL (portail, pool, authentification, routes poussées), SD-WAN, accès internet, liens de secours, liaisons louées et fibre noire, accès de télémaintenance. Complétez-le avec vos propres liaisons, une ligne chacune.

Une liaison se casse rarement de notre côté : elle se casse parce que le partenaire n'a pas changé son pair ou que l'opérateur n'a pas modifié ses annonces. D'où les deux tâches qui suivent l'inventaire : la conception liste ce que chaque tiers doit changer, et la préparation vérifie à J-10 qu'il l'a reçu et qu'il sera joignable pendant la fenêtre.

## Ce qui est déjà rempli

- **Qui, quand, comment** dans la description de chaque tâche. Le « qui » est un rôle (chef de projet, ingénieur réseau, utilisateurs clés…) : remplacez-le par une personne en affectant la tâche.
- **La matrice RACI** est une check-list en tableau dans la tâche « Matrice RACI : qui fait quoi », une ligne par activité.
- **Les durées et les dépendances** donnent le déroulé du jour J dans l'onglet Chronologie : réseau d'abord, systèmes ensuite, contrôles après la bascule, décision après les tests. Le chemin critique sort tout seul.
- **Le retour arrière** est écrit sur chaque étape de la bascule, avec sa durée. Les contrôles et les tests portent la mention « rien à défaire », pour que le plan soit complet.
- **La fenêtre et l'heure limite de décision** sont calculées d'après les blocs cochés : assez longues pour tout dérouler et, si on renonce au dernier moment, pour tout défaire. Une re-IP seule tient dans une nuit, un déménagement complet prend le week-end.
- **Les dates**, si vous donnez un début : la préparation se place dans les semaines d'avant (J-45 pour le cadrage, J-2 pour l'accès hors bande), le suivi après la fin de la fenêtre.
- **Les risques** les plus courants (surprise découverte pendant la bascule, liaison oubliée chez un partenaire, perte de la main à distance, IP en dur oubliées, dépassement de la fenêtre, lien opérateur en retard…) et **les parties prenantes** dans les registres, avec leur parade.
- **Les livrables** attendus : plan d'adressage, matrice des flux, DAT, sauvegardes des configurations, DEX et fiches réflexes, PV de recette, plus ceux des blocs.

Les vérifications automatiques des contrôles ne sont pas réglées d'avance, puisqu'elles dépendent de vos adresses : ajoutez-les ligne par ligne, elles se relancent ensuite d'un clic (voir [Check-lists](Check-lists)).

## L'adapter à votre équipe

« Copier dans la bibliothèque » enregistre le plan, avec les blocs cochés, comme un modèle ordinaire. Créez une intervention depuis cette copie, ajustez-la, puis enregistrez-la à son tour comme modèle : c'est la version de l'équipe qui servira la prochaine fois. Un modèle enregistré garde maintenant les durées, les retours arrière, le point de non-retour, le début prévu des tâches et les registres de risques et de parties prenantes.

Le modèle existe en français et en anglais : il est créé dans la langue de la personne qui clique.
