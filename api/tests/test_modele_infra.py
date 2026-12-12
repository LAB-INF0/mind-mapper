"""Modèle fourni « plan de migration, déménagement ou intégration d'infrastructure »."""

from datetime import UTC, datetime

import pytest

from app import library, plan_infra, transfer

from .conftest import login

TOUS = [b.key for b in plan_infra.BLOCKS]
T0 = "2027-03-06T20:00:00+00:00"


def _at(s: str) -> datetime:
    d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=UTC)


@pytest.mark.parametrize("lang", ["fr", "en"])
@pytest.mark.parametrize("blocks", [[], TOUS, ["dmz"], ["demenagement", "reip_systeme"]])
def test_contenu_valide(blocks, lang):
    content = plan_infra.build(blocks, lang)
    # Mêmes règles que n'importe quel modèle de la bibliothèque
    library.check(content)
    refs = [n["ref"] for n in content["nodes"]]
    assert len(refs) == len(set(refs))
    deps = {(d["node"], d["depends_on"]) for d in content["dependencies"]}
    assert len(deps) == len(content["dependencies"])
    assert all(a in refs and b in refs for a, b in deps)
    # Une seule décision de non-retour, et des tâches sans titre traduit à moitié
    assert sum(1 for n in content["nodes"] if n.get("is_no_return")) == 1
    if lang == "en":
        assert all("Qui :" not in (n.get("description") or "") for n in content["nodes"])


def test_blocs_retires_proprement():
    seul = plan_infra.build([], "fr")
    titres = {n["title"] for n in seul["nodes"]}
    assert "Firewall" not in titres and "Visite technique du site cible" not in titres
    # Sans bloc, les contrôles suivent la sauvegarde finale
    assert {"node": "v1", "depends_on": "j3"} in seul["dependencies"]
    tout = plan_infra.build(TOUS, "fr")
    assert {"node": "r1", "depends_on": "m9"} in tout["dependencies"]
    assert {"node": "v1", "depends_on": "s5"} in tout["dependencies"]
    # Audit avant toute action : la conception attend le rapport d'audit
    assert {"node": "d1", "depends_on": "u5"} in tout["dependencies"]
    liaisons = next(n for n in tout["nodes"] if n["ref"] == "u3")
    assert any("IPsec" in it["label"] for it in liaisons["checklist"])
    assert any("MPLS" in it["label"] for it in liaisons["checklist"])
    # Le jour J, la décision attend le contrôle des liaisons
    assert {"node": "j8", "depends_on": "v4"} in tout["dependencies"]
    raci = next(n for n in tout["nodes"] if n["ref"] == "c2")
    assert raci["checklist_columns"][0] == "Activité" and len(raci["checklist"][0]["cells"]) == 5


def test_bloc_inconnu():
    with pytest.raises(transfer.ImportProblem):
        plan_infra.build(["inconnu"])


async def test_creer_intervention_depuis_le_modele(ctx):
    tech, csrf = await login("tech")
    h = {"X-CSRF-Token": csrf}
    r = await tech.get("/api/templates/builtin")
    assert r.status_code == 200
    cat = r.json()[0]
    assert cat["key"] == "infra" and [b["key"] for b in cat["blocks"]] == TOUS

    r = await tech.post(
        "/api/templates/builtin/infra/use",
        json={"code": "NTE-DEM", "title": "Déménagement de Nantes", "window_start": T0, "blocks": TOUS},
        headers=h,
    )
    assert r.status_code == 201, r.text
    pid = r.json()["id"]
    nodes = (await tech.get(f"/api/projects/{pid}/nodes")).json()
    assert len(nodes) == len(plan_infra.build(TOUS)["nodes"])
    by = {n["title"]: n for n in nodes}
    # Préparation datée avant la fenêtre, hypercare après
    assert _at(by["Visite technique du site cible"]["start_at"]) < _at(T0)
    assert _at(by["Passage en MCO"]["start_at"]) > _at(T0)
    assert by["Firewall"]["rollback_plan"] and by["Firewall"]["duration_min"] == 90

    s = (await tech.get(f"/api/projects/{pid}/schedule")).json()
    assert s["no_return"] is not None and s["critical_path"]
    entries = (await tech.get(f"/api/projects/{pid}/entries")).json()
    assert any(e["kind"] == "risque" for e in entries) and any(e["kind"] == "partie_prenante" for e in entries)

    # Bloc inconnu refusé, code déjà pris refusé
    r = await tech.post(
        "/api/templates/builtin/infra/use", json={"code": "X-1", "title": "Essai", "blocks": ["zz"]}, headers=h
    )
    assert r.status_code == 422
    r = await tech.post(
        "/api/templates/builtin/infra/use", json={"code": "NTE-DEM", "title": "Essai", "blocks": []}, headers=h
    )
    assert r.status_code == 409
    assert (
        await tech.post("/api/templates/builtin/nope/use", json={"code": "X-2", "title": "Essai"}, headers=h)
    ).status_code == 404


async def test_copier_dans_la_bibliotheque_en_anglais(ctx):
    chef, csrf = await login("chef")
    h = {"X-CSRF-Token": csrf, "Accept-Language": "en"}
    r = await chef.post(
        "/api/templates/builtin/infra/save",
        json={"name": "Our DMZ plan", "blocks": ["dmz", "reip_reseau"]},
        headers=h,
    )
    assert r.status_code == 201, r.text
    t = r.json()
    assert t["has_schedule"] is True and t["can_manage"] is True
    r = await chef.post(
        f"/api/templates/{t['id']}/use", json={"code": "DMZ-1", "title": "DMZ", "window_start": T0}, headers=h
    )
    assert r.status_code == 201, r.text
    nodes = (await chef.get(f"/api/projects/{r.json()['id']}/nodes")).json()
    assert any(n["title"] == "Vulnerability scan before opening" for n in nodes)
    # Le début relatif des tâches de préparation survit au passage par la bibliothèque
    scan = next(n for n in nodes if n["title"] == "Vulnerability scan before opening")
    assert (_at(T0) - _at(scan["start_at"])).days == 2


async def test_modele_enregistre_garde_le_planning(ctx):
    """Une intervention enregistrée comme modèle garde durées, retour arrière, non-retour et risques."""
    chef, csrf = await login("chef")
    h = {"X-CSRF-Token": csrf}
    r = await chef.post(
        "/api/templates/builtin/infra/use",
        json={"code": "SRC-1", "title": "Source", "window_start": T0, "blocks": ["domaine"]},
        headers=h,
    )
    pid = r.json()["id"]
    r = await chef.post(f"/api/projects/{pid}/template", json={"name": "Copie"}, headers=h)
    assert r.status_code == 201, r.text
    r = await chef.post(f"/api/templates/{r.json()['id']}/use", json={"code": "CPY-1", "title": "Copie"}, headers=h)
    new = r.json()["id"]
    nodes = {n["title"]: n for n in (await chef.get(f"/api/projects/{new}/nodes")).json()}
    bascule = nodes["Bascule des postes et des profils"]
    assert bascule["duration_min"] == 180 and bascule["rollback_min"] == 90
    assert nodes["Décision : on garde la nouvelle configuration"]["is_no_return"] is True
    entries = (await chef.get(f"/api/projects/{new}/entries")).json()
    assert any(e["kind"] == "risque" and e["state"] == "ouvert" for e in entries)


@pytest.mark.parametrize("blocks", [[], TOUS, ["reip_reseau", "reip_systeme"], ["domaine"]])
async def test_deroule_sans_alerte(ctx, blocks):
    """La fenêtre et l'heure limite sont taillées sur les blocs : pas de dépassement ni d'étape oubliée."""
    tech, csrf = await login("tech")
    h = {"X-CSRF-Token": csrf}
    r = await tech.post(
        "/api/templates/builtin/infra/use",
        json={"code": "DRL-1", "title": "Déroulé", "window_start": T0, "blocks": blocks},
        headers=h,
    )
    assert r.status_code == 201, r.text
    s = (await tech.get(f"/api/projects/{r.json()['id']}/schedule")).json()
    assert s["warnings"] == [] and s["overrun_min"] == 0, s["late"]
    items = {i["id"]: i for i in s["items"]}
    chemin = [items[i]["title"] for i in s["critical_path"]]
    assert chemin[0] == "Go / no-go" and "Décision : on garde la nouvelle configuration" in chemin
    assert s["no_return"]["missing"] == 0
