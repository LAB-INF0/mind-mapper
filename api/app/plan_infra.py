"""Modèle fourni : plan de migration, de déménagement ou d'intégration d'infrastructure.

C'est un plan complet, écrit à partir de ce qu'on fait vraiment sur ce genre de chantier. Le
socle (cadrage, état initial, conception, préparation, jour J, contrôles, tests, recette et
support après intervention) est toujours là. Les blocs propres au chantier (déménagement,
câblage, domaine, DMZ, re-IP réseau, re-IP système) se cochent à la création, pour ne pas avoir
à nettoyer une carte de cent cinquante tâches quand on ne fait qu'une partie du travail.

Chaque tâche dit qui la fait, quand et comment (dans sa description), avec une check-list, une
durée, et pour le jour J un plan de retour arrière. Les dépendances posent le déroulé : bascule
après la sauvegarde finale, contrôles après la bascule, point de non-retour après les tests.

Le contenu produit suit le format des modèles de la bibliothèque (app/library.py) : il passe par
library.instantiate puis transfer.parse comme n'importe quel modèle enregistré.
"""

from dataclasses import dataclass, field
from typing import Any

from . import library, transfer

KEY = "infra"
START_KEY = library.START
H = 60
D = 24 * H

# Marge ajoutée au déroulé pour fixer l'heure limite de décision et la fin de la fenêtre.
MARGIN_MIN = 30

Txt = tuple[str, str]  # (français, anglais)


@dataclass
class Task:
    ref: str
    title: Txt
    who: Txt
    how: Txt
    minutes: int = 60
    # Début en minutes par rapport au début de la fenêtre (négatif : préparation des jours d'avant).
    # None : tâche du jour J, placée par ses dépendances.
    start: int | None = None
    checklist: list[tuple[str, str, bool]] = field(default_factory=list)
    key: bool = False
    milestone: bool = False
    no_return: bool = False
    rollback: Txt | None = None
    rollback_min: int | None = None
    after: list[str] = field(default_factory=list)
    # Suivi après le jour J : start compte alors à partir de la fin de la fenêtre.
    post: bool = False
    # Tableau (colonnes + lignes) à la place d'une check-list simple
    columns: list[Txt] | None = None
    rows: list[list[Txt]] | None = None


@dataclass
class Phase:
    ref: str
    title: Txt
    tasks: list[Task]


@dataclass
class Block:
    key: str
    label: Txt
    description: Txt
    phases: list[Phase]
    default: bool = True
    deliverables: list[tuple[str, Txt]] = field(default_factory=list)
    # (titre, notes, probabilité 1-5, impact 1-5)
    risks: list[tuple[Txt, Txt, int, int]] = field(default_factory=list)
    # (nom, rôle, catégorie, influence 1-5, intérêt 1-5)
    stakeholders: list[tuple[Txt, Txt, str, int, int]] = field(default_factory=list)


def c(fr: str, en: str, blocking: bool = False) -> tuple[str, str, bool]:
    return (fr, en, blocking)


# Rôles, repris dans le « Qui » des tâches et dans la matrice RACI.
CP = ("Chef de projet", "Project manager")
ARCHI = ("Architecte réseau", "Network architect")
NET = ("Ingénieur réseau", "Network engineer")
SYS = ("Ingénieur système", "Systems engineer")
SEC = ("Ingénieur sécurité / RSSI", "Security engineer / CISO")
CAB = ("Câbleur", "Cabling technician")
TECH = ("Technicien de proximité", "Field technician")
METIER = ("Utilisateurs clés des métiers", "Key business users")
N1 = ("Support N1", "Level 1 support")
N2 = ("Support N2", "Level 2 support")
DIR = ("Direction", "Management")


def _and(*roles: Txt) -> Txt:
    return (", ".join(r[0] for r in roles), ", ".join(r[1] for r in roles))


# --- Socle : avant le jour J ----------------------------------------------------------------

CADRAGE = Phase(
    "cadrage",
    ("Cadrage et gouvernance", "Scoping and governance"),
    [
        Task(
            "c1",
            ("Périmètre, objectifs et critères de réussite validés", "Scope, goals and success criteria approved"),
            _and(CP, DIR),
            (
                "Réunion de lancement, puis note de cadrage relue et validée par écrit.",
                "Kick-off meeting, then a scoping note reviewed and approved in writing.",
            ),
            minutes=4 * H,
            start=-45 * D,
            key=True,
            checklist=[
                c("Périmètre écrit : sites, équipements, services", "Scope written down: sites, devices, services"),
                c("Hors périmètre écrit", "Out of scope written down"),
                c("Critères de réussite mesurables", "Measurable success criteria"),
                c(
                    "Contraintes métiers : horaires, périodes interdites, production",
                    "Business constraints: hours, blackout periods, production",
                ),
                c("Budget et ressources confirmés", "Budget and resources confirmed"),
            ],
        ),
        Task(
            "c2",
            ("Matrice RACI : qui fait quoi", "RACI matrix: who does what"),
            CP,
            (
                "Une ligne par activité, une seule personne responsable (R) et un seul approbateur (A). "
                "Remplacez les rôles par les noms une fois l'équipe connue.",
                "One row per activity, a single responsible (R) and a single approver (A). "
                "Replace the roles with names once the team is known.",
            ),
            minutes=2 * H,
            start=-40 * D,
            key=True,
            columns=[
                ("Activité", "Activity"),
                ("Réalise (R)", "Responsible (R)"),
                ("Approuve (A)", "Accountable (A)"),
                ("Consulté (C)", "Consulted (C)"),
                ("Informé (I)", "Informed (I)"),
            ],
            rows=[
                [("Cadrage et planning", "Scoping and schedule"), CP, DIR, ARCHI, METIER],
                [("Conception réseau et adressage", "Network design and addressing"), ARCHI, CP, SEC, N2],
                [("Câblage", "Cabling"), CAB, CP, ARCHI, TECH],
                [("Re-IP réseau", "Network re-IP"), NET, ARCHI, ("Prestataires", "Contractors"), N1],
                [("Re-IP système", "Systems re-IP"), SYS, CP, ("Éditeurs", "Software vendors"), N1],
                [("Migration de domaine", "Domain migration"), SYS, CP, SEC, METIER],
                [("Exposition en DMZ", "DMZ exposure"), SEC, DIR, ARCHI, CP],
                [("Déménagement", "Site move"), CP, DIR, ("Services généraux", "Facilities"), METIER],
                [("Tests et recette", "Tests and acceptance"), METIER, DIR, CP, N1],
                [("Go / no-go et retour arrière", "Go / no-go and rollback"), CP, DIR, ARCHI, METIER],
                [("Support après intervention", "Post-intervention support"), N2, CP, _and(NET, SYS), N1],
            ],
        ),
        Task(
            "c3",
            (
                "Planning, fenêtre d'intervention et gel des changements",
                "Schedule, maintenance window and change freeze",
            ),
            CP,
            (
                "Fenêtre choisie avec les métiers, hors période sensible, avec une date de repli.",
                "Window chosen with the business, outside sensitive periods, with a fallback date.",
            ),
            minutes=2 * H,
            start=-35 * D,
            checklist=[
                c("Fenêtre validée par les métiers", "Window approved by the business"),
                c("Gel des changements annoncé", "Change freeze announced"),
                c("Présences et astreintes planifiées", "Staffing and on-call planned"),
                c("Date de repli si report", "Fallback date if postponed"),
            ],
        ),
        Task(
            "c4",
            ("Demande de changement soumise au CAB", "Change request submitted to the CAB"),
            CP,
            (
                "RFC depuis l'onglet Changements : risque, impact, retour arrière, fenêtre.",
                "RFC from the Changes tab: risk, impact, rollback, window.",
            ),
            minutes=H,
            start=-21 * D,
            key=True,
            checklist=[
                c("RFC rédigée", "RFC written"),
                c("Avis favorable du CAB", "CAB approval received", True),
            ],
        ),
        Task(
            "c5",
            ("Communication aux utilisateurs et aux métiers", "Communication to users and business teams"),
            CP,
            (
                "Messages courts, avec la date, la coupure attendue et qui appeler.",
                "Short messages with the date, the expected outage and who to call.",
            ),
            minutes=H,
            start=-10 * D,
            checklist=[
                c("Annonce à J-10", "Announcement at D-10"),
                c("Rappel à J-1", "Reminder at D-1"),
                c("Consignes : redémarrer le poste, qui appeler", "Instructions: restart the computer, who to call"),
                c("Message de fin d'intervention prêt", "End-of-intervention message ready"),
            ],
        ),
        Task(
            "c6",
            ("Annuaire des contacts et circuit d'escalade", "Contact list and escalation path"),
            CP,
            (
                "Un seul document, imprimé et partagé, avec les numéros joignables la nuit.",
                "One document, printed and shared, with numbers reachable at night.",
            ),
            minutes=H,
            start=-15 * D,
            checklist=[
                c("Opérateurs : support 24/7 et références des liens", "Carriers: 24/7 support and circuit IDs"),
                c("Éditeurs et mainteneurs", "Software vendors and maintainers"),
                c("Télésurveilleur de l'alarme", "Alarm monitoring company"),
                c("Prestataire GTB / BMS", "BMS contractor"),
                c("Décideur joignable pour le go / no-go", "Decision maker reachable for the go / no-go"),
            ],
        ),
    ],
)

AUDIT = Phase(
    "audit",
    ("Audit et découverte des cibles", "Target audit and discovery"),
    [
        Task(
            "u0",
            ("Accès et autorisations pour l'audit", "Access and permissions for the audit"),
            CP,
            (
                "Rien n'est modifié pendant l'audit : comptes en lecture seule, accord écrit pour les scans.",
                "Nothing is changed during the audit: read-only accounts, written approval for scans.",
            ),
            minutes=2 * H,
            start=-42 * D,
            key=True,
            checklist=[
                c("Comptes en lecture seule sur les équipements", "Read-only accounts on devices"),
                c("Accord écrit pour les scans réseau", "Written approval for network scans", True),
                c("Accès aux locaux techniques planifié", "Server room access scheduled"),
                c("Documentation existante récupérée", "Existing documentation collected"),
            ],
        ),
        Task(
            "e1",
            ("Inventaire par catégorie d'équipement", "Inventory by device category"),
            _and(NET, SYS),
            (
                "Partir de la supervision, de l'IPAM et des baux DHCP, puis compléter sur site.",
                "Start from monitoring, IPAM and DHCP leases, then complete on site.",
            ),
            minutes=8 * H,
            start=-38 * D,
            checklist=[
                c("Réseau : firewalls, switchs, routeurs, wifi", "Network: firewalls, switches, routers, Wi-Fi"),
                c("Serveurs et stockage", "Servers and storage"),
                c("Postes, imprimantes, visio", "Workstations, printers, video conferencing"),
                c("IoT, caméras, badges", "IoT, cameras, badge readers"),
                c("Machines industrielles et automates", "Industrial machines and PLCs"),
                c("Alarmes, ToIP, GTB / BMS", "Alarms, VoIP, BMS"),
                c("GPS, horloges, TV connectées", "GPS, clocks, smart TVs"),
            ],
        ),
        Task(
            "e2",
            ("Matrice des flux et dépendances applicatives", "Flow and application dependency matrix"),
            _and(ARCHI, SYS),
            (
                "Qui parle à qui, sur quel port, et ce qui casse si ça coupe.",
                "Who talks to whom, on which port, and what breaks if it stops.",
            ),
            minutes=8 * H,
            start=-33 * D,
            key=True,
        ),
        Task(
            "e3",
            ("Recensement des adresses IP écrites en dur", "List of hard-coded IP addresses"),
            _and(NET, SYS),
            (
                "C'est ce qu'on oublie le plus souvent : chercher dans les configurations, scripts et contrats.",
                "This is what gets forgotten most often: search configurations, scripts and contracts.",
            ),
            minutes=6 * H,
            start=-31 * D,
            key=True,
            checklist=[
                c("Scripts et tâches planifiées", "Scripts and scheduled tasks"),
                c("Fichiers hosts", "Hosts files"),
                c("ACL et listes blanches chez les partenaires", "ACLs and allow lists at partners"),
                c("VPN site à site", "Site-to-site VPNs"),
                c(
                    "Licences liées à une IP, une adresse MAC ou un nom",
                    "Licences tied to an IP, a MAC address or a name",
                ),
                c("Configurations des applications métier", "Business application settings"),
                c("Imprimantes déclarées dans les GPO", "Printers set in group policies"),
            ],
        ),
        Task(
            "u1",
            ("Découverte réseau : ce qui est vraiment branché", "Network discovery: what is really connected"),
            NET,
            (
                "Comparer la documentation au réel : scans, tables des équipements, voisins.",
                "Compare documentation with reality: scans, device tables, neighbours.",
            ),
            minutes=8 * H,
            start=-38 * D,
            key=True,
            after=["u0"],
            checklist=[
                c("Scan de chaque sous-réseau (hôtes et ports ouverts)", "Scan of each subnet (hosts and open ports)"),
                c("Tables ARP et MAC des switchs exportées", "Switch ARP and MAC tables exported"),
                c("Voisins LLDP / CDP relevés", "LLDP / CDP neighbours recorded"),
                c("Baux et réservations DHCP exportés", "DHCP leases and reservations exported"),
                c("Écarts entre IPAM et réel listés", "Gaps between IPAM and reality listed"),
                c("Équipements inconnus identifiés", "Unknown devices identified"),
            ],
        ),
        Task(
            "u2",
            ("Configurations, versions et fin de support", "Configurations, versions and end of support"),
            _and(NET, SYS),
            (
                "Une copie de chaque configuration avant de penser à la cible.",
                "A copy of every configuration before thinking about the target.",
            ),
            minutes=6 * H,
            start=-36 * D,
            after=["u0"],
            checklist=[
                c("Configurations des équipements réseau collectées", "Network device configurations collected"),
                c("Versions logicielles et firmwares relevés", "Software and firmware versions recorded"),
                c("Matériel en fin de support repéré", "End-of-support hardware flagged"),
                c("Contrats de maintenance et licences vérifiés", "Maintenance contracts and licences checked"),
                c("Comptes d'administration et accès distants recensés", "Admin accounts and remote access listed"),
            ],
        ),
        Task(
            "u3",
            ("Inventaire de toutes les liaisons", "Inventory of all links"),
            NET,
            (
                "Chaque liaison avec son type, ses extrémités, son opérateur, son routage, son contact et son état. "
                "Une liaison oubliée, c'est un site ou un partenaire coupé le jour J.",
                "Every link with its type, endpoints, carrier, routing, contact and state. "
                "A forgotten link means a site or partner cut off on D-day.",
            ),
            minutes=8 * H,
            start=-35 * D,
            key=True,
            after=["u0"],
            columns=[
                ("Liaison", "Link"),
                ("À relever", "To record"),
                ("Contact", "Contact"),
            ],
            rows=[
                [
                    ("Tunnels IPsec site à site", "Site-to-site IPsec tunnels"),
                    (
                        "Pairs, IP publiques, phases 1 et 2 (chiffrement, DH, durées), réseaux chiffrés, "
                        "PSK ou certificats",
                        "Peers, public IPs, phases 1 and 2 (cipher, DH, lifetimes), protected networks, "
                        "PSK or certificates",
                    ),
                    ("Partenaire ou site distant", "Partner or remote site"),
                ],
                [
                    ("MPLS", "MPLS"),
                    (
                        "Référence du circuit, CE / PE, BGP ou statique, préfixes annoncés, QoS",
                        "Circuit ID, CE / PE, BGP or static, announced prefixes, QoS",
                    ),
                    ("Opérateur", "Carrier"),
                ],
                [
                    ("VPN SSL et accès nomades", "SSL VPN and remote users"),
                    (
                        "Portail, pool d'adresses, authentification (RADIUS, LDAP, MFA), certificat, routes poussées",
                        "Portal, address pool, authentication (RADIUS, LDAP, MFA), certificate, pushed routes",
                    ),
                    ("Équipe sécurité", "Security team"),
                ],
                [
                    ("SD-WAN", "SD-WAN"),
                    ("Sites, politiques de trafic, liens sous-jacents", "Sites, traffic policies, underlay links"),
                    ("Opérateur ou intégrateur", "Carrier or integrator"),
                ],
                [
                    ("Accès internet", "Internet access"),
                    (
                        "IP publiques, NAT, DNS publics qui pointent dessus, débit",
                        "Public IPs, NAT, public DNS pointing at them, bandwidth",
                    ),
                    ("Opérateur", "Carrier"),
                ],
                [
                    ("Liens de secours (4G, ADSL, second opérateur)", "Backup links (4G, DSL, second carrier)"),
                    ("Bascule automatique ou manuelle, dernier test", "Automatic or manual failover, last test"),
                    ("Opérateur", "Carrier"),
                ],
                [
                    ("Liaisons louées, fibre noire, GRE, L2 étendu", "Leased lines, dark fibre, GRE, extended L2"),
                    ("Extrémités, VLAN transportés, MTU", "Endpoints, carried VLANs, MTU"),
                    ("Opérateur", "Carrier"),
                ],
                [
                    ("Accès de télémaintenance des prestataires", "Contractor remote maintenance access"),
                    (
                        "Outil, adresses sources autorisées, machines joignables",
                        "Tool, allowed source addresses, reachable machines",
                    ),
                    ("Prestataires", "Contractors"),
                ],
            ],
        ),
        Task(
            "u4",
            (
                "Entretiens avec les métiers et les propriétaires d'applications",
                "Interviews with business and application owners",
            ),
            CP,
            (
                "Ce que la documentation ne dit pas : horaires, usages cachés, dépendances, "
                "ce qui ne doit jamais s'arrêter.",
                "What documentation doesn't say: hours, hidden uses, dependencies, what must never stop.",
            ),
            minutes=6 * H,
            start=-34 * D,
        ),
        Task(
            "u5",
            ("Rapport d'audit et écarts à traiter", "Audit report and gaps to address"),
            _and(CP, ARCHI),
            (
                "Synthèse de la découverte, risques nouveaux ajoutés au registre, décision de passer à la conception.",
                "Discovery summary, new risks added to the register, decision to move on to design.",
            ),
            minutes=4 * H,
            start=-28 * D,
            key=True,
            after=["e1", "u1", "u2", "u3", "e2", "e3", "u4"],
            checklist=[
                c("Écarts entre documentation et réel listés", "Gaps between documentation and reality listed"),
                c("Risques nouveaux ajoutés au registre", "New risks added to the register"),
                c("Surprises remontées au chef de projet", "Surprises reported to the project manager"),
                c("Rapport validé avant la conception", "Report approved before design", True),
            ],
        ),
    ],
)

INITIAL = Phase(
    "initial",
    ("État initial juste avant", "Current state right before"),
    [
        Task(
            "e4",
            ("Sauvegardes vérifiées avec test de restauration", "Backups checked with a restore test"),
            SYS,
            (
                "Restaurer pour de vrai un serveur et quelques fichiers, pas seulement lire le rapport.",
                "Actually restore a server and a few files, don't just read the report.",
            ),
            minutes=4 * H,
            start=-5 * D,
            key=True,
            checklist=[
                c("Sauvegarde complète réussie", "Full backup succeeded", True),
                c("Restauration testée", "Restore tested", True),
            ],
        ),
        Task(
            "e5",
            ("Relevé « avant » : pings, routes, services", "Baseline: pings, routes, services"),
            NET,
            (
                "Exporter ce qui marche aujourd'hui pour pouvoir comparer après la bascule.",
                "Export what works today so it can be compared after the cutover.",
            ),
            minutes=2 * H,
            start=-1 * D,
            checklist=[
                c("Tables de routage exportées", "Routing tables exported"),
                c("Traceroute vers les sites et services clés", "Traceroute to key sites and services"),
                c("Capture de l'état de la supervision", "Snapshot of the monitoring state"),
                c(
                    "État des tunnels IPsec, sessions BGP / MPLS et VPN SSL",
                    "State of IPsec tunnels, BGP / MPLS sessions and SSL VPN",
                ),
                c("Liste des services qui répondent", "List of services that answer"),
            ],
        ),
    ],
)

CONCEPTION = Phase(
    "conception",
    ("Conception", "Design"),
    [
        Task(
            "d1",
            ("Plan d'adressage cible (ancien → nouveau)", "Target addressing plan (old → new)"),
            ARCHI,
            (
                "Une ligne par équipement dans l'onglet Adressage, ancienne et nouvelle adresse.",
                "One row per device in the Addressing tab, old and new address.",
            ),
            minutes=8 * H,
            start=-21 * D,
            key=True,
            after=["u5"],
        ),
        Task(
            "d2",
            ("VLAN, routage et passerelles", "VLANs, routing and gateways"),
            ARCHI,
            ("Schéma cible et tableau des VLAN.", "Target diagram and VLAN table."),
            minutes=4 * H,
            start=-20 * D,
        ),
        Task(
            "d3",
            ("DHCP, DNS et services à redéclarer", "DHCP, DNS and services to re-register"),
            _and(NET, SYS),
            (
                "Tout ce qui connaît une adresse par son numéro doit être mis à jour.",
                "Anything that knows an address by number must be updated.",
            ),
            minutes=4 * H,
            start=-18 * D,
            checklist=[
                c("Étendues et réservations DHCP", "DHCP scopes and reservations"),
                c("Relais DHCP", "DHCP relays"),
                c("Zones DNS directes et inverses", "Forward and reverse DNS zones"),
                c("NTP", "NTP"),
                c("Syslog et SNMP", "Syslog and SNMP"),
                c("Clients RADIUS", "RADIUS clients"),
            ],
        ),
        Task(
            "d4",
            ("Règles firewall cibles", "Target firewall rules"),
            SEC,
            (
                "Écrites à partir de la matrice des flux, au plus juste.",
                "Written from the flow matrix, least privilege.",
            ),
            minutes=6 * H,
            start=-16 * D,
            after=["e2", "u5"],
        ),
        Task(
            "d7",
            ("Liaisons cibles et changements chez les tiers", "Target links and changes at third parties"),
            _and(ARCHI, SEC),
            (
                "Pour chaque liaison de l'inventaire : ce qui change de notre côté et ce que le partenaire ou "
                "l'opérateur doit changer du sien, avec son délai.",
                "For each link in the inventory: what changes on our side and what the partner or carrier "
                "must change on theirs, with their lead time.",
            ),
            minutes=4 * H,
            start=-18 * D,
            key=True,
            after=["u3"],
            checklist=[
                c(
                    "IPsec : nouveaux pairs, réseaux chiffrés et paramètres envoyés aux partenaires",
                    "IPsec: new peers, protected networks and settings sent to partners",
                ),
                c(
                    "MPLS : préfixes annoncés et routage à modifier chez l'opérateur",
                    "MPLS: announced prefixes and routing to change at the carrier",
                ),
                c(
                    "VPN SSL : pool d'adresses, routes poussées, certificat",
                    "SSL VPN: address pool, pushed routes, certificate",
                ),
                c("SD-WAN : politiques et sites à mettre à jour", "SD-WAN: policies and sites to update"),
                c(
                    "Listes blanches chez les partenaires si l'IP publique change",
                    "Partner allow lists if the public IP changes",
                ),
            ],
        ),
        Task(
            "d5",
            ("Dossier d'architecture (DAT) validé", "Architecture document approved"),
            ARCHI,
            ("Depuis l'onglet Livrables, relu par la sécurité.", "From the Deliverables tab, reviewed by security."),
            minutes=6 * H,
            start=-14 * D,
            key=True,
            after=["d1", "d2", "d3", "d4", "d7"],
        ),
        Task(
            "d6",
            ("Plan de retour arrière écrit", "Rollback plan written"),
            CP,
            (
                "Chaque tâche du jour J a son retour arrière ; l'heure limite de décision est fixée.",
                "Each cutover task has its rollback; the decision deadline is set.",
            ),
            minutes=3 * H,
            start=-12 * D,
            key=True,
        ),
    ],
)

PREPARATION = Phase(
    "preparation",
    ("Préparation (J-x)", "Preparation (D-x)"),
    [
        Task(
            "p1",
            ("Matériel préconfiguré et testé en atelier", "Hardware pre-configured and bench tested"),
            NET,
            (
                "Configurations chargées, firmware à jour, étiquetage.",
                "Configurations loaded, firmware updated, labels.",
            ),
            minutes=8 * H,
            start=-7 * D,
        ),
        Task(
            "p2",
            ("Répétition sur maquette", "Dry run on a test bench"),
            _and(NET, SYS),
            (
                "Dérouler la bascule et le retour arrière sur une maquette ou un petit périmètre.",
                "Run the cutover and the rollback on a test bench or a small scope.",
            ),
            minutes=4 * H,
            start=-5 * D,
        ),
        Task(
            "p3",
            ("Comptes et accès temporaires créés", "Temporary accounts and access created"),
            SEC,
            ("Listés pour être supprimés à la clôture.", "Listed so they can be removed at closure."),
            minutes=H,
            start=-5 * D,
        ),
        Task(
            "p4",
            ("TTL DNS abaissés", "DNS TTLs lowered"),
            SYS,
            (
                "Au moins 48 h avant, pour que les changements se propagent vite.",
                "At least 48 h before, for fast propagation.",
            ),
            minutes=30,
            start=-3 * D,
        ),
        Task(
            "p5",
            ("Réservations DHCP et enregistrements DNS préparés", "DHCP reservations and DNS records prepared"),
            SYS,
            ("Prêts mais pas encore actifs.", "Ready but not yet active."),
            minutes=2 * H,
            start=-3 * D,
            after=["d3"],
        ),
        Task(
            "p8",
            ("Partenaires et opérateurs prêts pour le jour J", "Partners and carriers ready for D-day"),
            CP,
            (
                "Chaque tiers concerné par une liaison a reçu sa configuration et sera joignable pendant la fenêtre.",
                "Every third party involved in a link has its configuration and will be reachable during the window.",
            ),
            minutes=2 * H,
            start=-10 * D,
            key=True,
            after=["d7"],
            checklist=[
                c(
                    "Configuration IPsec reçue et préparée par chaque partenaire",
                    "IPsec configuration received and prepared by each partner",
                ),
                c(
                    "Ticket de modification MPLS planifié chez l'opérateur",
                    "MPLS change ticket scheduled with the carrier",
                    True,
                ),
                c("Fenêtre commune confirmée par écrit", "Shared window confirmed in writing"),
                c("Contact technique joignable le jour J", "Technical contact reachable on D-day"),
            ],
        ),
        Task(
            "p6",
            ("Accès hors bande vérifié", "Out-of-band access checked"),
            NET,
            (
                "Console, accès 4G ou accès distant de secours : de quoi reprendre la main si la bascule coupe tout.",
                "Console, 4G or backup remote access: a way back in if the cutover cuts everything.",
            ),
            minutes=H,
            start=-2 * D,
            key=True,
            checklist=[c("Accès de secours testé depuis l'extérieur", "Backup access tested from outside", True)],
        ),
        Task(
            "p7",
            ("Matériel de secours et outillage", "Spare hardware and tools"),
            TECH,
            (
                "Switch de spare, SFP, jarretières, PC avec port série et adaptateurs.",
                "Spare switch, SFPs, patch cords, laptop with serial port and adapters.",
            ),
            minutes=H,
            start=-2 * D,
        ),
    ],
)

# --- Socle : jour J ------------------------------------------------------------------------

JOUR_J = Phase(
    "jourj",
    ("Jour J : déroulé", "D-day: run sheet"),
    [
        Task(
            "j1",
            ("Go / no-go", "Go / no-go"),
            _and(CP, DIR),
            (
                "Tour de table sur les critères ci-dessous, décision notée.",
                "Round table on the criteria below, decision logged.",
            ),
            minutes=0,
            milestone=True,
            key=True,
            checklist=[
                c("Changement approuvé", "Change approved", True),
                c("Sauvegardes vérifiées", "Backups checked", True),
                c("Accès hors bande disponible", "Out-of-band access available", True),
                c("Toute l'équipe est là", "The whole team is present"),
                c("Pas d'incident en cours chez les métiers", "No ongoing business incident"),
            ],
        ),
        Task(
            "j2",
            ("Début d'intervention annoncé", "Start of intervention announced"),
            CP,
            ("Message aux utilisateurs et au support.", "Message to users and support."),
            minutes=15,
            after=["j1"],
            rollback=("Annoncer le retour à la situation d'avant.", "Announce the return to the previous state."),
            rollback_min=5,
        ),
        Task(
            "j3",
            ("Sauvegarde finale des configurations", "Final configuration backup"),
            _and(NET, SYS),
            ("Juste avant de toucher quoi que ce soit.", "Right before touching anything."),
            minutes=30,
            after=["j2"],
            checklist=[
                c("Firewalls, switchs, routeurs", "Firewalls, switches, routers"),
                c("Contrôleur wifi", "Wi-Fi controller"),
                c("IPBX", "IP PBX"),
                c("Export DHCP et DNS", "DHCP and DNS export"),
            ],
        ),
    ],
)

FIN_J = Phase(
    "decision",
    ("Jour J : décision et fin", "D-day: decision and wrap-up"),
    [
        Task(
            "j8",
            ("Décision : on garde la nouvelle configuration", "Decision: keep the new configuration"),
            _and(CP, DIR),
            (
                "Après les contrôles et les tests, avant l'heure limite de retour arrière. Après, plus de retour.",
                "After checks and tests, before the rollback deadline. Past this point there's no going back.",
            ),
            minutes=0,
            milestone=True,
            key=True,
            no_return=True,
        ),
        Task(
            "j9",
            ("Fin d'intervention annoncée", "End of intervention announced"),
            CP,
            (
                "Message prêt la veille, envoyé aux utilisateurs et au support.",
                "Message prepared the day before, sent to users and support.",
            ),
            minutes=15,
            after=["j8"],
        ),
    ],
)

CONTROLES = Phase(
    "controles",
    ("Contrôles après bascule", "Post-cutover checks"),
    [
        Task(
            "v1",
            ("Accessibilité : ping, TCP, web, DNS", "Reachability: ping, TCP, web, DNS"),
            NET,
            (
                "Ajoutez une vérification automatique sur chaque ligne avec vos adresses, relancée d'un clic.",
                "Add an automatic check on each line with your addresses: they rerun in one click.",
            ),
            minutes=30,
            key=True,
            checklist=[
                c("Passerelles de chaque VLAN", "Gateway of each VLAN"),
                c("DNS internes et externes", "Internal and external DNS"),
                c("Serveurs critiques (ports TCP)", "Critical servers (TCP ports)"),
                c("Applications web (code HTTP)", "Web applications (HTTP status)"),
                c("Accès internet sortant", "Outbound internet access"),
                c("Sites distants et VPN", "Remote sites and VPNs"),
            ],
        ),
        Task(
            "v2",
            ("Routes : tables, traceroute, asymétrie", "Routes: tables, traceroute, asymmetry"),
            NET,
            ("Comparer avec le relevé « avant ».", "Compare with the baseline."),
            minutes=30,
            checklist=[
                c("Route par défaut", "Default route"),
                c("Routes statiques vers les partenaires", "Static routes to partners"),
                c("Tunnels VPN montés", "VPN tunnels up"),
                c("Pas de routage asymétrique à travers le firewall", "No asymmetric routing through the firewall"),
                c("MTU vérifiée sur les liens et tunnels", "MTU checked on links and tunnels"),
            ],
        ),
        Task(
            "v4",
            ("Liaisons : IPsec, MPLS, VPN SSL, SD-WAN, secours", "Links: IPsec, MPLS, SSL VPN, SD-WAN, backup"),
            _and(NET, SEC),
            (
                "Chaque liaison de l'inventaire est testée, avec le partenaire ou l'opérateur en ligne "
                "quand il le faut.",
                "Every link in the inventory is tested, with the partner or carrier on the line when needed.",
            ),
            minutes=45,
            key=True,
            checklist=[
                c(
                    "Tunnels IPsec montés (phase 1 et 2), trafic dans les deux sens",
                    "IPsec tunnels up (phase 1 and 2), traffic both ways",
                    True,
                ),
                c("Chaque partenaire confirme de son côté", "Each partner confirms on their side"),
                c(
                    "Sessions BGP MPLS établies, préfixes reçus et annoncés",
                    "MPLS BGP sessions up, prefixes received and announced",
                    True,
                ),
                c(
                    "VPN SSL testé depuis l'extérieur avec un compte de test et la MFA",
                    "SSL VPN tested from outside with a test account and MFA",
                ),
                c("SD-WAN : sites joignables, politiques appliquées", "SD-WAN: sites reachable, policies applied"),
                c(
                    "Bascule sur le lien de secours testée, puis retour",
                    "Failover to the backup link tested, then back",
                ),
                c("Accès de télémaintenance des prestataires vérifiés", "Contractor remote maintenance access checked"),
            ],
        ),
        Task(
            "v3",
            ("Supervision mise à jour", "Monitoring updated"),
            NET,
            (
                "La supervision doit voir la nouvelle infrastructure, pas l'ancienne.",
                "Monitoring must see the new setup, not the old one.",
            ),
            minutes=30,
            checklist=[
                c("Sondes avec les nouvelles adresses", "Probes using the new addresses"),
                c("Anciennes sondes retirées", "Old probes removed"),
                c("SNMP et syslog reçus", "SNMP and syslog received"),
                c("Alerte testée par une coupure volontaire", "Alert tested with a deliberate outage"),
                c("Tableau de bord au vert", "Dashboard all green"),
            ],
        ),
    ],
)

TESTS = Phase(
    "tests",
    ("Plan de tests", "Test plan"),
    [
        Task(
            "t0",
            ("Scénarios de test écrits", "Test scenarios written"),
            _and(CP, METIER),
            (
                "Un scénario par usage critique, avec le résultat attendu et qui le teste.",
                "One scenario per critical use, with the expected result and who runs it.",
            ),
            minutes=4 * H,
            start=-7 * D,
        ),
        Task(
            "t1",
            ("Tests techniques", "Technical tests"),
            _and(NET, SYS),
            ("Dans la fenêtre, avant l'arrivée des utilisateurs.", "Within the window, before users arrive."),
            minutes=45,
            after=["v1", "v2"],
            checklist=[
                c("Bail DHCP obtenu sur chaque VLAN", "DHCP lease obtained on each VLAN"),
                c("Ouverture de session", "User sign-in"),
                c("Impression", "Printing"),
                c("Wifi et itinérance", "Wi-Fi and roaming"),
                c("Redondance : coupure d'un lien ou d'un équipement", "Redundancy: cut one link or device"),
            ],
        ),
        Task(
            "t2",
            ("Tests fonctionnels par métier", "Business tests"),
            METIER,
            (
                "Une personne par métier déroule ses scénarios et note le résultat.",
                "One person per team runs their scenarios and records the result.",
            ),
            minutes=60,
            key=True,
            after=["t1"],
        ),
        Task(
            "t3",
            ("Tests de non-régression", "Regression tests"),
            _and(SYS, METIER),
            (
                "Applications critiques, flux partenaires, sauvegarde de la nuit suivante.",
                "Critical applications, partner flows, the following night's backup.",
            ),
            minutes=45,
            after=["t1"],
        ),
    ],
)

RECETTE = Phase(
    "recette",
    ("Recette", "Acceptance"),
    [
        Task(
            "q1",
            ("Procès-verbal de recette", "Acceptance report"),
            _and(CP, METIER),
            (
                "Depuis l'onglet Recette : validation, réserves mineures ou majeures avec date limite.",
                "From the Acceptance tab: sign-off, minor or major reservations with a due date.",
            ),
            minutes=H,
            start=1 * D,
            post=True,
            key=True,
        ),
        Task(
            "q2",
            ("Levée des réserves", "Reservations cleared"),
            CP,
            ("Chaque réserve a un responsable et une date.", "Each reservation has an owner and a date."),
            minutes=4 * H,
            start=14 * D,
            post=True,
        ),
    ],
)

SUPPORT = Phase(
    "support",
    ("Support après intervention", "Post-intervention support"),
    [
        Task(
            "h1",
            ("Présence sur site au premier matin", "On-site presence on the first morning"),
            _and(TECH, NET),
            (
                "Dès la reprise d'activité, à l'arrivée des premiers utilisateurs.",
                "As work resumes, when the first users arrive.",
            ),
            minutes=4 * H,
            start=0,
            post=True,
            key=True,
        ),
        Task(
            "h2",
            ("Hypercare renforcé : 5 jours ouvrés", "Hypercare: 5 working days"),
            _and(N2, NET, SYS),
            (
                "Les tickets liés à l'intervention passent en priorité, avec un point quotidien de 15 minutes.",
                "Tickets related to the intervention get priority, with a 15-minute daily check-in.",
            ),
            minutes=7 * D,
            start=1 * D,
            post=True,
            checklist=[
                c("Point quotidien planifié", "Daily check-in scheduled"),
                c("Tickets étiquetés avec le code de l'intervention", "Tickets tagged with the intervention code"),
                c("Retours arrière partiels possibles identifiés", "Possible partial rollbacks identified"),
            ],
        ),
        Task(
            "h3",
            ("Suivi : 3 semaines", "Follow-up: 3 weeks"),
            N2,
            (
                "Point hebdomadaire, puis bascule au fonctionnement normal.",
                "Weekly check-in, then back to business as usual.",
            ),
            minutes=21 * D,
            start=8 * D,
            post=True,
        ),
        Task(
            "h4",
            ("Transmission au support N1", "Handover to level 1 support"),
            CP,
            (
                "Avant J+1 : le N1 doit savoir répondre au premier appel.",
                "Before D+1: level 1 must be able to answer the first call.",
            ),
            minutes=2 * H,
            start=-2 * D,
            key=True,
            checklist=[
                c("Fiches réflexes", "Quick reference sheets"),
                c("FAQ utilisateurs", "User FAQ"),
                c("Qui appeler et quand escalader", "Who to call and when to escalate"),
                c("Base de connaissance à jour", "Knowledge base updated"),
            ],
        ),
        Task(
            "h5",
            ("Transmission au support N2", "Handover to level 2 support"),
            _and(NET, SYS),
            ("Séance de passation avec démonstration.", "Handover session with a walkthrough."),
            minutes=3 * H,
            start=3 * D,
            post=True,
            checklist=[
                c("Dossier d'exploitation (DEX)", "Operations guide"),
                c("Plans réseau et plan d'adressage", "Network diagrams and addressing plan"),
                c("Mots de passe rangés dans le coffre", "Passwords stored in the vault"),
                c("Contacts des prestataires", "Contractor contacts"),
            ],
        ),
        Task(
            "h6",
            ("Nettoyage après bascule", "Post-cutover clean-up"),
            _and(SEC, NET),
            ("Ce qui était provisoire ne doit pas le rester.", "What was temporary must not stay."),
            minutes=3 * H,
            start=14 * D,
            post=True,
            checklist=[
                c("Comptes temporaires supprimés", "Temporary accounts removed"),
                c("Accès des prestataires fermés", "Contractor access closed"),
                c("Règles firewall provisoires retirées", "Temporary firewall rules removed"),
                c("Anciennes adresses libérées dans l'IPAM", "Old addresses released in IPAM"),
                c("Anciens enregistrements DNS supprimés", "Old DNS records deleted"),
                c("TTL DNS remis à leur valeur", "DNS TTLs restored"),
            ],
        ),
        Task(
            "h7",
            ("Passage en MCO", "Handover to run operations"),
            CP,
            (
                "L'infrastructure rejoint le maintien en conditions opérationnelles habituel.",
                "The infrastructure joins the usual run and maintenance process.",
            ),
            minutes=2 * H,
            start=29 * D,
            post=True,
            key=True,
            checklist=[
                c("Contrats de maintenance à jour", "Maintenance contracts up to date"),
                c("Sauvegardes intégrées au plan habituel", "Backups part of the usual schedule"),
                c("CMDB mise à jour", "CMDB updated"),
                c("Supervision en production", "Monitoring in production"),
            ],
        ),
        Task(
            "h8",
            ("Rapport d'intervention et retour d'expérience", "Intervention report and lessons learned"),
            CP,
            (
                "Rapport PDF depuis l'onglet Rapport, puis réunion de retour d'expérience.",
                "PDF report from the Report tab, then a lessons-learned meeting.",
            ),
            minutes=3 * H,
            start=30 * D,
            post=True,
            key=True,
        ),
    ],
)

# --- Blocs au choix --------------------------------------------------------------------------

DEMENAGEMENT = Block(
    "demenagement",
    ("Déménagement", "Site move"),
    (
        "Site cible, liens opérateur, énergie, transport, démontage et remise en service dans l'ordre.",
        "Target site, carrier links, power, transport, dismantling and ordered restart.",
    ),
    [
        Phase(
            "demenagement",
            ("Déménagement", "Site move"),
            [
                Task(
                    "m1",
                    ("Visite technique du site cible", "Site survey of the new location"),
                    _and(CP, ARCHI),
                    (
                        "Avec les services généraux, plan du bâtiment en main.",
                        "With facilities, building plan in hand.",
                    ),
                    minutes=4 * H,
                    start=-60 * D,
                    key=True,
                    checklist=[
                        c("Local technique : surface, accès, sécurité", "Server room: space, access, security"),
                        c("Alimentation électrique et onduleurs", "Power and UPS"),
                        c("Climatisation dimensionnée", "Cooling sized"),
                        c("Chemins de câbles et baies", "Cable trays and racks"),
                        c("Accès pour la livraison : quai, ascenseur", "Delivery access: dock, lift"),
                    ],
                ),
                Task(
                    "m2",
                    ("Liens opérateurs commandés et livrés", "Carrier links ordered and delivered"),
                    CP,
                    (
                        "Les délais opérateurs dépassent souvent six semaines : commander dès le cadrage.",
                        "Carrier lead times often exceed six weeks: order at scoping time.",
                    ),
                    minutes=2 * H,
                    start=-60 * D,
                    key=True,
                    checklist=[
                        c("Commande passée", "Order placed"),
                        c("Date de livraison confirmée", "Delivery date confirmed"),
                        c("Lien testé avant le jour J", "Link tested before D-day", True),
                    ],
                ),
                Task(
                    "m3",
                    ("Énergie, onduleurs et climatisation prêts", "Power, UPS and cooling ready"),
                    ("Services généraux", "Facilities"),
                    (
                        "Mise en service vérifiée avant l'arrivée du matériel.",
                        "Commissioning checked before the hardware arrives.",
                    ),
                    minutes=4 * H,
                    start=-20 * D,
                ),
                Task(
                    "m4",
                    ("Plan d'implantation des baies", "Rack layout plan"),
                    ARCHI,
                    (
                        "Position de chaque équipement dans les baies cibles.",
                        "Position of each device in the target racks.",
                    ),
                    minutes=3 * H,
                    start=-15 * D,
                ),
                Task(
                    "m5",
                    ("Transport : emballage, assurance, transporteur", "Transport: packing, insurance, mover"),
                    CP,
                    (
                        "Transporteur spécialisé informatique, assurance ad valorem.",
                        "IT-specialised mover, full-value insurance.",
                    ),
                    minutes=2 * H,
                    start=-10 * D,
                ),
                Task(
                    "m6",
                    ("Étiquetage et photos du câblage existant", "Labels and photos of the current cabling"),
                    TECH,
                    (
                        "Chaque équipement porte son étiquette d'origine et de destination (baie, U).",
                        "Each device carries its source and destination label (rack, U).",
                    ),
                    minutes=4 * H,
                    start=-2 * D,
                ),
                Task(
                    "m7",
                    ("Arrêt propre et démontage", "Clean shutdown and dismantling"),
                    _and(SYS, TECH),
                    ("Arrêt dans l'ordre inverse de la remise en service.", "Shut down in reverse restart order."),
                    minutes=2 * H,
                    after=["j3"],
                    rollback=(
                        "Rallumer sur place dans l'ordre habituel.",
                        "Power back on in place in the usual order.",
                    ),
                    rollback_min=60,
                ),
                Task(
                    "m8",
                    ("Transport et remontage", "Transport and reassembly"),
                    TECH,
                    ("Suivre le plan d'implantation et les étiquettes.", "Follow the rack layout and the labels."),
                    minutes=3 * H,
                    after=["m7"],
                    rollback=(
                        "Ramener le matériel et le remonter sur l'ancien site.",
                        "Bring the hardware back and reinstall it on the old site.",
                    ),
                    rollback_min=3 * H,
                ),
                Task(
                    "m9",
                    ("Remise en service dans l'ordre", "Ordered restart"),
                    _and(NET, SYS),
                    ("Chaque étape vérifiée avant la suivante.", "Each step checked before the next."),
                    minutes=90,
                    key=True,
                    after=["m8", "k4"],
                    rollback=(
                        "Arrêter dans l'ordre inverse avant de ramener le matériel.",
                        "Shut down in reverse order before moving the hardware back.",
                    ),
                    rollback_min=45,
                    checklist=[
                        c("Firewall et réseau", "Firewall and network"),
                        c("Stockage", "Storage"),
                        c("Annuaire, DNS, DHCP", "Directory, DNS, DHCP"),
                        c("Serveurs applicatifs", "Application servers"),
                        c("Postes et périphériques", "Workstations and peripherals"),
                    ],
                ),
            ],
        )
    ],
    deliverables=[("plan_reseau", ("Plan d'implantation des baies", "Rack layout plan"))],
    risks=[
        (
            ("Lien opérateur pas livré à temps", "Carrier link not delivered in time"),
            (
                "Commander au cadrage, relancer chaque semaine, prévoir un lien 4G de secours.",
                "Order at scoping, chase weekly, plan a 4G backup link.",
            ),
            3,
            5,
        ),
        (
            ("Matériel abîmé pendant le transport", "Hardware damaged in transit"),
            (
                "Transporteur spécialisé, assurance, sauvegardes à jour, spare disponible.",
                "Specialised mover, insurance, current backups, spare on hand.",
            ),
            2,
            4,
        ),
    ],
    stakeholders=[
        (("Services généraux", "Facilities"), ("Local technique et accès", "Server room and access"), "favorable", 3, 4)
    ],
)

CABLAGE = Block(
    "cablage",
    ("Câblage", "Cabling"),
    (
        "Brassage, étiquetage, certification des liens, photos avant et après.",
        "Patching, labelling, link certification, before and after photos.",
    ),
    [
        Phase(
            "cablage",
            ("Câblage", "Cabling"),
            [
                Task(
                    "k1",
                    ("Plan de brassage et repérage des ports", "Patching plan and port mapping"),
                    ARCHI,
                    (
                        "Tableau port par port : prise, panneau, switch, VLAN.",
                        "Port-by-port table: outlet, panel, switch, VLAN.",
                    ),
                    minutes=4 * H,
                    start=-15 * D,
                ),
                Task(
                    "k2",
                    ("Pose et étiquetage", "Installation and labelling"),
                    CAB,
                    (
                        "Étiquettes aux deux bouts, même nomenclature que le plan.",
                        "Labels at both ends, same naming as the plan.",
                    ),
                    minutes=2 * D,
                    start=-10 * D,
                ),
                Task(
                    "k3",
                    ("Certification des liens cuivre et fibre", "Copper and fibre link certification"),
                    CAB,
                    (
                        "Rapport de certification remis au chef de projet.",
                        "Certification report handed to the project manager.",
                    ),
                    minutes=4 * H,
                    start=-5 * D,
                    key=True,
                    checklist=[c("Rapport de certification reçu", "Certification report received", True)],
                ),
                Task(
                    "k4",
                    ("Brassage le jour J", "D-day patching"),
                    _and(CAB, TECH),
                    (
                        "Suivre le plan, port par port, en cochant au fur et à mesure.",
                        "Follow the plan port by port, ticking as you go.",
                    ),
                    minutes=90,
                    after=["j3", "m8"],
                    rollback=("Rebrancher d'après les photos « avant ».", "Re-patch from the before photos."),
                    rollback_min=60,
                ),
                Task(
                    "k5",
                    ("Photos après et plan de câblage livré", "After photos and cabling plan delivered"),
                    CAB,
                    ("Plan mis à jour avec ce qui a vraiment été fait.", "Plan updated with what was actually done."),
                    minutes=2 * H,
                    start=2 * D,
                    post=True,
                ),
            ],
        )
    ],
    deliverables=[("autre", ("Rapport de certification du câblage", "Cabling certification report"))],
)

DOMAINE = Block(
    "domaine",
    ("Migration domaine A vers domaine B", "Domain A to domain B migration"),
    (
        "Approbations, comptes et groupes, GPO, PKI, postes, serveurs, applications, retrait de l'ancien domaine.",
        "Trusts, accounts and groups, GPOs, PKI, workstations, servers, applications, old domain removal.",
    ),
    [
        Phase(
            "domaine",
            ("Migration de domaine", "Domain migration"),
            [
                Task(
                    "a1",
                    ("Inventaire de l'annuaire source", "Source directory inventory"),
                    SYS,
                    (
                        "Comptes, groupes, GPO, comptes de service, délégations.",
                        "Accounts, groups, GPOs, service accounts, delegations.",
                    ),
                    minutes=6 * H,
                    start=-30 * D,
                ),
                Task(
                    "a2",
                    ("Approbation et résolution DNS entre domaines", "Trust and DNS resolution between domains"),
                    SYS,
                    ("Redirecteurs conditionnels dans les deux sens.", "Conditional forwarders both ways."),
                    minutes=4 * H,
                    start=-21 * D,
                    key=True,
                    checklist=[
                        c("Redirecteurs conditionnels", "Conditional forwarders"),
                        c("Ports ouverts entre contrôleurs de domaine", "Ports open between domain controllers"),
                        c("Approbation créée et validée", "Trust created and validated"),
                    ],
                ),
                Task(
                    "a3",
                    ("Migration des comptes et groupes", "Account and group migration"),
                    SYS,
                    (
                        "Avec l'historique des SID pour garder les accès, en commençant par un groupe pilote.",
                        "With SID history to keep access, starting with a pilot group.",
                    ),
                    minutes=8 * H,
                    start=-14 * D,
                    after=["a2"],
                    checklist=[
                        c("Groupe pilote migré et testé", "Pilot group migrated and tested", True),
                        c("Historique des SID repris", "SID history migrated"),
                        c("Mots de passe : stratégie décidée", "Passwords: approach decided"),
                    ],
                ),
                Task(
                    "a4",
                    ("GPO, scripts de connexion et lecteurs réseau", "GPOs, logon scripts and mapped drives"),
                    SYS,
                    ("Recréées ou importées dans le domaine cible.", "Recreated or imported in the target domain."),
                    minutes=6 * H,
                    start=-7 * D,
                ),
                Task(
                    "a5",
                    ("Certificats et PKI", "Certificates and PKI"),
                    SEC,
                    (
                        "Nouveaux noms dans les certificats, autorité approuvée par les postes.",
                        "New names in certificates, authority trusted by clients.",
                    ),
                    minutes=4 * H,
                    start=-7 * D,
                ),
                Task(
                    "a6",
                    ("Bascule des postes et des profils", "Workstation and profile cutover"),
                    _and(SYS, TECH),
                    (
                        "Par vagues, profils repris, contrôle sur un poste par service.",
                        "In waves, profiles kept, check one computer per team.",
                    ),
                    minutes=3 * H,
                    after=["j3"],
                    key=True,
                    rollback=(
                        "Rejoindre l'ancien domaine : les comptes source restent actifs jusqu'à la clôture.",
                        "Rejoin the old domain: source accounts stay active until closure.",
                    ),
                    rollback_min=90,
                ),
                Task(
                    "a7",
                    ("Serveurs membres et comptes de service", "Member servers and service accounts"),
                    SYS,
                    (
                        "Un serveur à la fois, service testé après chaque changement.",
                        "One server at a time, service tested after each change.",
                    ),
                    minutes=2 * H,
                    after=["j3"],
                    rollback=("Remettre le serveur dans l'ancien domaine.", "Put the server back in the old domain."),
                    rollback_min=60,
                ),
                Task(
                    "a8",
                    ("Messagerie et applications liées à l'annuaire", "Email and directory-bound applications"),
                    SYS,
                    (
                        "LDAP des applications, SSO, scan vers mail des copieurs.",
                        "Application LDAP, SSO, copier scan-to-email.",
                    ),
                    minutes=90,
                    after=["a7"],
                    rollback=(
                        "Repointer les applications vers l'ancien annuaire.",
                        "Point applications back to the old directory.",
                    ),
                    rollback_min=30,
                ),
                Task(
                    "a9",
                    ("Retrait de l'ancien domaine", "Old domain removal"),
                    SYS,
                    (
                        "Approbation supprimée, comptes source désactivés puis supprimés, contrôleurs retirés.",
                        "Trust removed, source accounts disabled then deleted, controllers decommissioned.",
                    ),
                    minutes=4 * H,
                    start=30 * D,
                    post=True,
                ),
            ],
        )
    ],
    risks=[
        (
            ("Accès refusés après migration (droits, SID)", "Access denied after migration (rights, SIDs)"),
            (
                "Groupe pilote, historique des SID, comptes source gardés actifs.",
                "Pilot group, SID history, source accounts kept active.",
            ),
            3,
            4,
        )
    ],
)

DMZ = Block(
    "dmz",
    ("Exposition de serveurs ou services en DMZ", "Exposing servers or services in a DMZ"),
    (
        "Flux exposés, NAT et filtrage, reverse proxy ou WAF, certificats, durcissement, scan avant ouverture.",
        "Exposed flows, NAT and filtering, reverse proxy or WAF, certificates, hardening, scan before opening.",
    ),
    [
        Phase(
            "dmz",
            ("Exposition en DMZ", "DMZ exposure"),
            [
                Task(
                    "z1",
                    ("Besoin d'exposition et flux autorisés", "Exposure need and allowed flows"),
                    SEC,
                    (
                        "Qui accède, depuis où, sur quels ports, pour combien de temps.",
                        "Who connects, from where, on which ports, for how long.",
                    ),
                    minutes=3 * H,
                    start=-21 * D,
                    key=True,
                ),
                Task(
                    "z2",
                    ("Zone DMZ, NAT et filtrage au plus juste", "DMZ zone, NAT and least-privilege filtering"),
                    _and(SEC, NET),
                    (
                        "Rien d'autre que les flux validés, dans les deux sens.",
                        "Nothing but the approved flows, both ways.",
                    ),
                    minutes=4 * H,
                    start=-14 * D,
                    after=["z1"],
                ),
                Task(
                    "z3",
                    ("Reverse proxy ou WAF", "Reverse proxy or WAF"),
                    SEC,
                    ("Aucun serveur interne publié en direct.", "No internal server published directly."),
                    minutes=4 * H,
                    start=-10 * D,
                ),
                Task(
                    "z4",
                    ("Certificats et DNS publics", "Public certificates and DNS"),
                    SEC,
                    (
                        "Certificats valides et enregistrements publics prêts.",
                        "Valid certificates and public records ready.",
                    ),
                    minutes=2 * H,
                    start=-7 * D,
                ),
                Task(
                    "z5",
                    ("Durcissement des serveurs exposés", "Hardening of exposed servers"),
                    SYS,
                    ("Le strict nécessaire, à jour, journalisé.", "Bare minimum, patched, logged."),
                    minutes=4 * H,
                    start=-7 * D,
                    checklist=[
                        c("Services inutiles arrêtés", "Unused services stopped"),
                        c("Mises à jour appliquées", "Updates applied"),
                        c("Comptes par défaut supprimés", "Default accounts removed"),
                        c("Sauvegarde en place", "Backup in place"),
                    ],
                ),
                Task(
                    "z6",
                    ("Scan de vulnérabilités avant ouverture", "Vulnerability scan before opening"),
                    SEC,
                    (
                        "Aucune vulnérabilité critique ou haute non traitée.",
                        "No untreated critical or high vulnerability.",
                    ),
                    minutes=2 * H,
                    start=-2 * D,
                    key=True,
                    checklist=[c("Rapport de scan sans critique ouverte", "Scan report with no open critical", True)],
                ),
                Task(
                    "z7",
                    ("Ouverture des flux", "Opening the flows"),
                    SEC,
                    ("Règle par règle, testée depuis l'extérieur.", "Rule by rule, tested from outside."),
                    minutes=45,
                    after=["j3", "r1"],
                    rollback=(
                        "Désactiver les règles NAT et de filtrage publiées.",
                        "Disable the published NAT and filtering rules.",
                    ),
                    rollback_min=15,
                ),
                Task(
                    "z8",
                    ("Journaux vers le SIEM et alertes", "Logs to the SIEM and alerts"),
                    SEC,
                    ("Les accès à la DMZ sont visibles et alertent.", "DMZ access is visible and raises alerts."),
                    minutes=H,
                    start=1 * D,
                    post=True,
                ),
            ],
        )
    ],
    deliverables=[("matrice_flux", ("Matrice des flux exposés", "Exposed flow matrix"))],
    risks=[
        (
            ("Service exposé vulnérable", "Vulnerable exposed service"),
            (
                "Scan avant ouverture, WAF, durcissement, mises à jour suivies.",
                "Scan before opening, WAF, hardening, tracked updates.",
            ),
            3,
            5,
        )
    ],
)

REIP_RESEAU = Block(
    "reip_reseau",
    ("Re-IP de l'infrastructure réseau", "Network infrastructure re-IP"),
    (
        "Firewall, cœur de réseau, wifi, imprimantes, IoT, machines industrielles, alarmes, ToIP, GTB / BMS.",
        "Firewall, core network, Wi-Fi, printers, IoT, industrial machines, alarms, VoIP, BMS.",
    ),
    [
        Phase(
            "reip_reseau",
            ("Re-IP réseau", "Network re-IP"),
            [
                Task(
                    "r0",
                    ("Tiers prévenus et présents si besoin", "Third parties notified and on site if needed"),
                    CP,
                    (
                        "Ceux dont le matériel change d'adresse et qui doivent intervenir ou mettre en test.",
                        "Those whose equipment changes address and who must act or switch to test mode.",
                    ),
                    minutes=2 * H,
                    start=-10 * D,
                    checklist=[
                        c("Télésurveilleur (mise en test du transmetteur)", "Alarm monitoring (transmitter test mode)"),
                        c("Opérateur ToIP et trunk SIP", "VoIP carrier and SIP trunk"),
                        c("Mainteneur GTB / BMS", "BMS maintainer"),
                        c("Mainteneurs des machines industrielles", "Industrial machine maintainers"),
                        c("Partenaires avec VPN ou liste blanche", "Partners with VPN or allow list"),
                    ],
                ),
                Task(
                    "r1",
                    ("Firewall", "Firewall"),
                    NET,
                    (
                        "Interfaces, objets, règles, NAT et VPN, dans cet ordre.",
                        "Interfaces, objects, rules, NAT and VPN, in that order.",
                    ),
                    minutes=90,
                    key=True,
                    after=["j3", "m9", "k4"],
                    rollback=("Recharger la configuration sauvegardée.", "Reload the saved configuration."),
                    rollback_min=20,
                    checklist=[
                        c("Interfaces et passerelles", "Interfaces and gateways"),
                        c("Objets et règles", "Objects and rules"),
                        c("NAT", "NAT"),
                        c("VPN site à site (partenaire prévenu)", "Site-to-site VPN (partner notified)"),
                    ],
                ),
                Task(
                    "r2",
                    ("Cœur de réseau et switchs", "Core network and switches"),
                    NET,
                    (
                        "Interfaces VLAN, passerelles, relais DHCP, adresse d'administration.",
                        "VLAN interfaces, gateways, DHCP relays, management address.",
                    ),
                    minutes=60,
                    after=["r1"],
                    rollback=("Recharger la configuration sauvegardée.", "Reload the saved configuration."),
                    rollback_min=20,
                ),
                Task(
                    "r3",
                    ("Wifi", "Wi-Fi"),
                    NET,
                    (
                        "Contrôleur, bornes, client RADIUS, portail invité.",
                        "Controller, access points, RADIUS client, guest portal.",
                    ),
                    minutes=45,
                    after=["r2"],
                    rollback=("Configuration du contrôleur sauvegardée.", "Saved controller configuration."),
                    rollback_min=20,
                ),
                Task(
                    "r4",
                    ("Imprimantes", "Printers"),
                    TECH,
                    (
                        "Réservation DHCP ou adresse fixe, ports des serveurs d'impression, scan vers dossier.",
                        "DHCP reservation or static address, print server ports, scan to folder.",
                    ),
                    minutes=60,
                    after=["r2"],
                    rollback=("Remettre les anciens ports d'impression.", "Restore the old print ports."),
                    rollback_min=20,
                ),
                Task(
                    "r5",
                    ("IoT, caméras et badges", "IoT, cameras and badge readers"),
                    TECH,
                    (
                        "Souvent en adresse fixe : suivre l'inventaire ligne par ligne.",
                        "Often static: follow the inventory line by line.",
                    ),
                    minutes=60,
                    after=["r2"],
                    rollback=("Remettre les anciennes adresses fixes.", "Put the old static addresses back."),
                    rollback_min=30,
                ),
                Task(
                    "r6",
                    ("Machines industrielles", "Industrial machines"),
                    _and(TECH, ("Mainteneur", "Maintainer")),
                    (
                        "Pendant l'arrêt de production prévu, mainteneur présent : automates et superviseur.",
                        "During the planned production stop, maintainer present: PLCs and supervisor.",
                    ),
                    minutes=90,
                    key=True,
                    after=["r2"],
                    rollback=("Remettre l'ancienne adresse dans l'automate.", "Put the old address back in the PLC."),
                    rollback_min=30,
                ),
                Task(
                    "r7",
                    ("Alarmes et vidéosurveillance", "Alarms and video surveillance"),
                    TECH,
                    (
                        "Transmetteur en test chez le télésurveilleur, enregistreur vérifié.",
                        "Transmitter in test mode at the monitoring company, recorder checked.",
                    ),
                    minutes=45,
                    after=["r2"],
                    rollback=(
                        "Remettre l'ancienne adresse du transmetteur, télésurveilleur prévenu.",
                        "Put the transmitter's old address back, monitoring company notified.",
                    ),
                    rollback_min=20,
                    checklist=[
                        c("Mise en test chez le télésurveilleur", "Test mode at the monitoring company", True),
                        c("Transmission d'alarme testée", "Alarm transmission tested"),
                        c("Fin de mise en test", "Test mode ended"),
                    ],
                ),
                Task(
                    "r8",
                    ("ToIP", "VoIP"),
                    NET,
                    (
                        "IPBX, passerelle opérateur, postes, puis appel d'urgence testé.",
                        "IP PBX, carrier gateway, phones, then emergency call tested.",
                    ),
                    minutes=60,
                    key=True,
                    after=["r2"],
                    rollback=("Configuration IPBX sauvegardée.", "Saved IP PBX configuration."),
                    rollback_min=30,
                    checklist=[
                        c("IPBX et trunk opérateur", "IP PBX and carrier trunk"),
                        c("Postes enregistrés", "Phones registered"),
                        c("Appel entrant et sortant", "Inbound and outbound call"),
                        c("Numéro d'urgence testé avec l'opérateur", "Emergency number tested with the carrier", True),
                    ],
                ),
                Task(
                    "r9",
                    ("GTB / BMS", "BMS"),
                    _and(TECH, ("Prestataire GTB", "BMS contractor")),
                    (
                        "Automates, supervision du bâtiment, accès distant du prestataire.",
                        "Controllers, building supervision, contractor remote access.",
                    ),
                    minutes=60,
                    after=["r2"],
                    rollback=(
                        "Remettre les anciennes adresses des automates.",
                        "Put the controllers' old addresses back.",
                    ),
                    rollback_min=30,
                ),
            ],
        )
    ],
    deliverables=[("plan_reseau", ("Plans réseau mis à jour", "Updated network diagrams"))],
    risks=[
        (
            ("Alarme ou télésurveillance coupée sans prévenir", "Alarm monitoring cut without notice"),
            (
                "Mise en test chez le télésurveilleur avant de toucher au transmetteur.",
                "Test mode at the monitoring company before touching the transmitter.",
            ),
            2,
            5,
        ),
        (
            ("Arrêt de production prolongé", "Extended production stop"),
            (
                "Mainteneur présent, retour arrière par automate préparé.",
                "Maintainer present, per-PLC rollback prepared.",
            ),
            2,
            5,
        ),
    ],
    stakeholders=[
        (
            ("Télésurveilleur", "Alarm monitoring company"),
            ("Mise en test du transmetteur", "Transmitter test mode"),
            "neutre",
            2,
            3,
        ),
        (("Opérateur télécom", "Telecom carrier"), ("Liens et trunk ToIP", "Links and VoIP trunk"), "neutre", 3, 3),
    ],
)

REIP_SYSTEME = Block(
    "reip_systeme",
    ("Re-IP de l'infrastructure système", "Systems infrastructure re-IP"),
    (
        "Serveurs, PC, visio, GPS et horloges, TV connectées.",
        "Servers, PCs, video conferencing, GPS and clocks, smart TVs.",
    ),
    [
        Phase(
            "reip_systeme",
            ("Re-IP système", "Systems re-IP"),
            [
                Task(
                    "s1",
                    ("Serveurs", "Servers"),
                    SYS,
                    (
                        "Par ordre de dépendance : annuaire et DNS d'abord, applications ensuite.",
                        "In dependency order: directory and DNS first, applications next.",
                    ),
                    minutes=2 * H,
                    key=True,
                    after=["r2", "j3"],
                    rollback=(
                        "Remettre l'ancienne adresse et l'ancien enregistrement DNS.",
                        "Restore the old address and DNS record.",
                    ),
                    rollback_min=45,
                    checklist=[
                        c("Cartes réseau et passerelle", "Network adapters and gateway"),
                        c("Enregistrements DNS", "DNS records"),
                        c("Adresses virtuelles des clusters", "Cluster virtual addresses"),
                        c("Applications avec IP en dur", "Applications with hard-coded IPs"),
                        c("Licences liées à l'adresse", "Address-bound licences"),
                    ],
                ),
                Task(
                    "s2",
                    ("PC", "PCs"),
                    TECH,
                    (
                        "Renouvellement du bail DHCP, postes en adresse fixe repris un par un.",
                        "DHCP lease renewal, static computers done one by one.",
                    ),
                    minutes=90,
                    after=["s1"],
                    rollback=(
                        "Renouveler le bail après le retour du DHCP d'origine.",
                        "Renew the lease once the original DHCP is back.",
                    ),
                    rollback_min=20,
                    checklist=[
                        c("Bail renouvelé (redémarrage ou script)", "Lease renewed (restart or script)"),
                        c("Postes en adresse fixe traités", "Static-address computers done"),
                        c("Proxy et fichier PAC", "Proxy and PAC file"),
                    ],
                ),
                Task(
                    "s3",
                    ("Visio", "Video conferencing"),
                    TECH,
                    (
                        "Codecs, enregistrement au serveur d'appel, appel de test.",
                        "Codecs, call server registration, test call.",
                    ),
                    minutes=45,
                    after=["s1"],
                    rollback=("Remettre l'ancienne configuration des codecs.", "Restore the codecs' old settings."),
                    rollback_min=15,
                ),
                Task(
                    "s4",
                    ("GPS et horloges", "GPS and clocks"),
                    TECH,
                    ("Balises, horloges et serveurs NTP.", "Beacons, clocks and NTP servers."),
                    minutes=30,
                    after=["s1"],
                    rollback=("Remettre l'ancienne adresse.", "Put the old address back."),
                    rollback_min=10,
                ),
                Task(
                    "s5",
                    ("TV connectées et affichage dynamique", "Smart TVs and digital signage"),
                    TECH,
                    ("Adresse, serveur de contenu, programmation.", "Address, content server, schedule."),
                    minutes=30,
                    after=["s1"],
                    rollback=("Remettre l'ancienne adresse.", "Put the old address back."),
                    rollback_min=10,
                ),
            ],
        )
    ],
    risks=[
        (
            ("Licence liée à l'ancienne adresse", "Licence tied to the old address"),
            (
                "Recensée pendant l'état initial, éditeur prévenu.",
                "Listed during the current-state review, vendor notified.",
            ),
            3,
            3,
        )
    ],
)

BLOCKS = [DEMENAGEMENT, CABLAGE, DOMAINE, DMZ, REIP_RESEAU, REIP_SYSTEME]

SOCLE_DELIVERABLES = [
    ("plan_adressage", ("Plan d'adressage", "Addressing plan")),
    ("matrice_flux", ("Matrice des flux", "Flow matrix")),
    ("dat", ("Dossier d'architecture (DAT)", "Architecture document")),
    ("backup_config", ("Sauvegardes des configurations", "Configuration backups")),
    ("procedure", ("Dossier d'exploitation (DEX) et fiches réflexes", "Operations guide and quick reference sheets")),
    ("pv_recette", ("PV de recette", "Acceptance report")),
]

SOCLE_RISKS = [
    (
        ("Équipement ou usage découvert pendant la bascule", "Device or use discovered during the cutover"),
        (
            "Audit et découverte avant la conception, rapport validé.",
            "Audit and discovery before design, approved report.",
        ),
        3,
        4,
    ),
    (
        (
            "Liaison oubliée ou pas mise à jour chez un partenaire ou l'opérateur",
            "Link forgotten or not updated at a partner or carrier",
        ),
        (
            "Inventaire des liaisons, changements envoyés aux tiers à J-10, test de chaque liaison le jour J.",
            "Link inventory, changes sent to third parties at D-10, every link tested on D-day.",
        ),
        3,
        5,
    ),
    (
        ("Perte de la main à distance pendant la bascule", "Losing remote access during the cutover"),
        (
            "Accès hors bande testé la veille, présence sur site.",
            "Out-of-band access tested the day before, people on site.",
        ),
        3,
        5,
    ),
    (
        ("Adresses IP écrites en dur oubliées", "Forgotten hard-coded IP addresses"),
        ("Recensement dédié, tests par métier, hypercare.", "Dedicated review, business tests, hypercare."),
        4,
        3,
    ),
    (
        ("Dépassement de la fenêtre d'intervention", "Running past the maintenance window"),
        (
            "Heure limite de retour arrière, point de non-retour décidé.",
            "Rollback deadline, decided point of no return.",
        ),
        3,
        4,
    ),
    (
        ("Sauvegarde inutilisable", "Unusable backup"),
        ("Restauration testée avant le jour J.", "Restore tested before D-day."),
        2,
        5,
    ),
]

SOCLE_STAKEHOLDERS = [
    (
        ("Partenaires reliés par VPN", "Partners connected by VPN"),
        ("Mettent à jour leurs tunnels", "Update their tunnels"),
        "neutre",
        3,
        3,
    ),
    (DIR, ("Décide du go / no-go", "Decides go / no-go"), "favorable", 5, 4),
    (METIER, ("Tests et recette", "Tests and acceptance"), "neutre", 3, 5),
    (_and(N1, N2), ("Reprennent l'exploitation", "Take over operations"), "neutre", 2, 5),
]

NOTHING: Txt = ("Rien à défaire : contrôle sans changement.", "Nothing to undo: check only, no change.")

NAME: Txt = (
    "Plan de migration, déménagement ou intégration d'infrastructure",
    "Infrastructure migration, move or integration plan",
)
DESCRIPTION: Txt = (
    "Plan complet système et réseau : cadrage et RACI, audit et découverte des cibles, inventaire des liaisons, "
    "conception, préparation, déroulé du jour J "
    "avec point de non-retour et retour arrière, contrôles d'accessibilité et de routes, supervision, tests, "
    "recette, hypercare et passage en MCO. Cochez les blocs utiles à la création.",
    "Full systems and network plan: scoping and RACI, target audit and discovery, link inventory, design, "
    "preparation, D-day run sheet with "
    "point of no return and rollback, reachability and route checks, monitoring, tests, acceptance, hypercare and "
    "handover to operations. Tick the blocks you need when creating it.",
)


def _pick(text: Txt, lang: str) -> str:
    return text[1] if lang == "en" else text[0]


def _when(start: int | None, lang: str, post: bool = False) -> str:
    if post and start is not None:
        days = round(start / D)
        if lang == "en":
            return "right after the window" if days == 0 else f"{days} day(s) after the window"
        return "dès la fin de la fenêtre" if days == 0 else f"{days} jour(s) après la fin de la fenêtre"
    if start is None:
        return "D-day, run sheet" if lang == "en" else "Jour J, dans l'ordre du déroulé"
    days = round(start / D)
    if days == 0:
        return "D-day" if lang == "en" else "Jour J"
    sign = "+" if days > 0 else "-"
    return f"{'D' if lang == 'en' else 'J'}{sign}{abs(days)}"


def _phases(blocks: set[str]) -> list[Phase]:
    chosen = [b for b in BLOCKS if b.key in blocks]
    middle = [p for b in chosen for p in b.phases]
    return [
        CADRAGE,
        AUDIT,
        INITIAL,
        CONCEPTION,
        PREPARATION,
        JOUR_J,
        *middle,
        CONTROLES,
        TESTS,
        FIN_J,
        RECETTE,
        SUPPORT,
    ]


def _ceil(minutes: int, step: int) -> int:
    return -(-minutes // step) * step


def _window(nodes: list[dict[str, Any]], deps: list[dict[str, str]]) -> tuple[int, int]:
    """Fenêtre et heure limite de décision taillées sur le déroulé des blocs choisis.

    Le jour J s'enchaîne par les dépendances (les tâches datées sont de la préparation ou du suivi).
    L'heure limite tombe juste après la décision de non-retour, avec une marge ; la fenêtre laisse
    ensuite le temps de dérouler tout le retour arrière si on renonce au dernier moment.
    """
    day = {n["ref"]: n for n in nodes if n["kind"] != "phase" and START_KEY not in n}
    preds: dict[str, list[str]] = {r: [] for r in day}
    for d in deps:
        if d["node"] in day and d["depends_on"] in day:
            preds[d["node"]].append(d["depends_on"])
    finish: dict[str, int] = {}

    def end(ref: str) -> int:
        if ref not in finish:
            start = max((end(p) for p in preds[ref]), default=0)
            finish[ref] = start + (day[ref].get("duration_min") or 0)
        return finish[ref]

    total = max((end(r) for r in day), default=0)
    decision = next((end(r) for r, n in day.items() if n.get("is_no_return")), total)
    rollback = sum(n.get("rollback_min") or 0 for n in day.values())
    deadline = _ceil(decision + MARGIN_MIN, 30)
    window = _ceil(max(total + MARGIN_MIN, deadline + rollback), 60)
    return window, deadline


def catalog(lang: str = "fr") -> dict[str, Any]:
    """Ce que l'interface montre avant la création : le modèle et ses blocs."""
    socle = sum(len(p.tasks) for p in _phases(set()))
    return {
        "key": KEY,
        "name": _pick(NAME, lang),
        "description": _pick(DESCRIPTION, lang),
        "base_tasks": socle,
        "blocks": [
            {
                "key": b.key,
                "label": _pick(b.label, lang),
                "description": _pick(b.description, lang),
                "tasks": sum(len(p.tasks) for p in b.phases),
                "default": b.default,
            }
            for b in BLOCKS
        ],
    }


def build(blocks: list[str] | set[str], lang: str = "fr") -> dict[str, Any]:
    """Contenu du modèle avec les blocs choisis, au format des modèles de la bibliothèque."""
    keys = {b.key for b in BLOCKS}
    unknown = set(blocks) - keys
    if unknown:
        raise transfer.ImportProblem([f"bloc inconnu : {', '.join(sorted(unknown))}"])
    chosen = set(blocks)
    phases = _phases(chosen)
    present = {t.ref for p in phases for t in p.tasks}
    day_tasks = {t.ref for b in BLOCKS if b.key in chosen for p in b.phases for t in p.tasks if t.start is None}
    who_label = "Who" if lang == "en" else "Qui"
    when_label = "When" if lang == "en" else "Quand"
    how_label = "How" if lang == "en" else "Comment"

    nodes: list[dict[str, Any]] = []
    deps: list[dict[str, str]] = []
    post: list[dict[str, Any]] = []
    for i, phase in enumerate(phases):
        nodes.append(
            {
                "ref": phase.ref,
                "parent": None,
                "position": i,
                "kind": "phase",
                "title": _pick(phase.title, lang),
                "status": "a_faire",
                "assignees": [],
                "checklist": [],
            }
        )
        for j, task in enumerate(phase.tasks):
            node: dict[str, Any] = {
                "ref": task.ref,
                "parent": phase.ref,
                "position": j,
                "kind": "jalon" if task.milestone else "tache",
                "title": _pick(task.title, lang),
                "description": (
                    f"{who_label} : {_pick(task.who, lang)}\n"
                    f"{when_label} : {_when(task.start, lang, task.post)}\n"
                    f"{how_label} : {_pick(task.how, lang)}"
                ),
                "status": "a_faire",
                "is_key_point": task.key,
                "duration_min": task.minutes,
                "is_no_return": task.no_return,
                "assignees": [],
                "checklist": [],
            }
            if task.rollback:
                node["rollback_plan"] = _pick(task.rollback, lang)
                node["rollback_min"] = task.rollback_min
            elif task.start is None and not task.milestone:
                # Contrôles et tests du jour J : rien à défaire, mais on le dit pour que le plan soit complet.
                node["rollback_plan"] = _pick(NOTHING, lang)
                node["rollback_min"] = 0
            if task.start is not None:
                node[library.START] = task.start
                node[library.OFFSET] = task.start + task.minutes
                if task.post:
                    post.append(node)
            if task.columns and task.rows:
                node["checklist_columns"] = [_pick(col, lang) for col in task.columns]
                node["checklist"] = [
                    {"label": _pick(row[0], lang), "is_blocking": False, "cells": [_pick(x, lang) for x in row]}
                    for row in task.rows
                ]
            else:
                node["checklist"] = [
                    {"label": en if lang == "en" else fr, "is_blocking": blocking}
                    for fr, en, blocking in task.checklist
                ]
            nodes.append(node)
            for ref in task.after:
                if ref in present:
                    deps.append({"node": task.ref, "depends_on": ref})

    # Le déroulé : les contrôles attendent toute la bascule, la décision attend contrôles et tests.
    for ref in ("v1", "v2", "v3", "v4"):
        for done in sorted(day_tasks):
            deps.append({"node": ref, "depends_on": done})
        if not day_tasks:
            deps.append({"node": ref, "depends_on": "j3"})
    for ref in ("v3", "v4", "t2", "t3"):
        deps.append({"node": "j8", "depends_on": ref})

    window, deadline = _window(nodes, deps)
    for node in post:
        node[library.START] += window
        node[library.OFFSET] += window

    deliverables = list(SOCLE_DELIVERABLES)
    risks = list(SOCLE_RISKS)
    people = list(SOCLE_STAKEHOLDERS)
    for b in BLOCKS:
        if b.key in chosen:
            deliverables += b.deliverables
            risks += b.risks
            people += b.stakeholders

    entries = [
        {
            "ref": f"r{i + 1}",
            "kind": "risque",
            "title": _pick(title, lang),
            "notes": _pick(notes, lang),
            "category": "menace",
            "state": "ouvert",
            "score_a": proba,
            "score_b": impact,
        }
        for i, (title, notes, proba, impact) in enumerate(risks)
    ] + [
        {
            "ref": f"s{i + 1}",
            "kind": "partie_prenante",
            "title": _pick(name, lang),
            "notes": _pick(role, lang),
            "category": category,
            "score_a": influence,
            "score_b": interest,
        }
        for i, (name, role, category, influence, interest) in enumerate(people)
    ]

    return {
        "format": transfer.FORMAT,
        "version": transfer.VERSION,
        "project": {
            "code": "MODELE",
            "title": _pick(NAME, lang),
            "kind": "mixte",
            "status": "a_faire",
            "window_start": None,
            "window_end": None,
            "rollback_deadline": None,
            "window_minutes": window,
            "rollback_minutes": deadline,
        },
        "people": [],
        "nodes": nodes,
        "dependencies": deps,
        "plans": [],
        "assets": [],
        "mappings": [],
        "deliverables": [
            {"kind": kind, "title": _pick(title, lang), "status": "brouillon", "owner": None}
            for kind, title in deliverables
        ],
        "incidents": [],
        "report": None,
        "entries": entries,
    }
