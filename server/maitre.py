"""Orchestration des articles DZ-STAR-IA, de leurs voix et de leur animation."""
from __future__ import annotations

import asyncio
import json
import math
import re
import time
from datetime import datetime, timezone
from pathlib import Path

from . import agents, fleet, knowledge, leecher, medias, memoire as memoire_store, scenes

ARCHIVE_DIR = Path.home() / "STARTRECK"
ARCHIVE = ARCHIVE_DIR / "missions.json"
MOTS_PAR_SCENE = 35
MAX_SCENES = 48

MOTIFS = [
    ("oeuvre", "roman", ["roman", "polar", "thriller", "nouvelle", "conte", "fiction", "récit", "scénario"]),
    ("oeuvre", "poème", ["poème", "poésie", "poesie", "haïku"]),
    ("oeuvre", "chanson", ["chanson", "paroles de", "texte de chanson"]),
    ("code", "code source", ["code source", "code ", "programme", "script", "application", "app ", "site web", "site vitrine", "landing page", "jeu ", "api "]),
    ("document", "manuel stratégique", ["manuel stratégique", "playbook", "texte stratégique", "document stratégique", "stratégie complète", "stratégie d"]),
    ("document", "agenda opérationnel", ["agenda", "planning", "rétroplanning", "calendrier de campagne"]),
    ("document", "étude", ["étude de marché", "etude de marche", "business plan", "étude "]),
    ("document", "article de presse", ["article de presse", "article de journal"]),
    ("document", "manuel", ["manuel", "guide ", "mode d'emploi", "protocole"]),
    ("document", "article de fond", ["article", "essai", "analyse", "enquête", "enquete"]),
]

STYLES = [
    "Algerian editorial illustration, white and green geometry, red accents, warm Mediterranean light",
    "Algerian contemporary artistic documentary style, kasbah textures, atlas landscapes, elegant composition",
    "Algerian graphic art inspired by geometric motifs, green white and red palette, no text",
    "Contemporary Algerian portrait and landscape illustration, respectful clothing, natural light",
    "Algerian cultural magazine illustration, intricate geometric patterns, hopeful humanist tone",
]


def contrat_de(question: str) -> dict:
    q = " " + (question or "").lower() + " "
    for kind, type_, mots in MOTIFS:
        for mot in mots:
            if mot in q:
                return {"kind": kind, "type": type_, "formulation": mot.strip()}
    return {"kind": "document", "type": "article de fond", "formulation": ""}


def contrat_texte(contrat: dict) -> dict | str:
    if contrat.get("formulation"):
        return f"un {contrat['type']} ({contrat['kind']}) — exigé par la formulation « {contrat['formulation']} »"
    return f"un {contrat['type']} ({contrat['kind']})"


def voix_de(nom: str) -> str:
    if (nom or "").upper() in {"IA FEMME", "FEMME"}:
        return "F"
    if (nom or "").upper() in {"IA HOMME", "HOMME", "MAÎTRE"}:
        return "H"
    return "H" if (nom or "MAÎTRE") == "MAÎTRE" else ("F" if sum(map(ord, nom)) % 2 == 0 else "H")


def _scinder(texte: str, mots_par_scene: int = MOTS_PAR_SCENE) -> list[str]:
    phrases = re.findall(r"[^.!?…]+[.!?…]?", texte or "")
    résultat, courant = [], ""
    for phrase in phrases:
        phrase = phrase.strip()
        if not phrase:
            continue
        if len((courant + " " + phrase).split()) > mots_par_scene and courant:
            résultat.append(courant.strip())
            courant = phrase
        else:
            courant = (courant + " " + phrase).strip()
    if courant.strip():
        résultat.append(courant.strip())
    return résultat or [texte.strip()]


def _image(mission: "Mission", nom: str) -> str | None:
    return next((img for img in mission.images if Path(img).stem == nom), None)


def _decor(mission: "Mission", texte: str, sel: int = 0) -> dict:
    type_, palette = scenes.motif_de(texte, mission.id + sel)
    if any(mot in (texte or "").lower() for mot in ("algér", "alger", "kasbah", "atlas", "sahara", "résistance", "resistance")):
        type_ = "montagne" if "atlas" in (texte or "").lower() or "sahara" in (texte or "").lower() else "ville"
        palette = "algerie"
    return {"type": type_, "palette": palette, "graine": mission.id + sel}


def _emission_secours(mission: "Mission") -> list[dict]:
    prenom = mission.prenom or "ami"
    references = "; ".join(d.get("titre", "") for d in mission.docs[:3] if d.get("titre"))
    references = references or "les sources réunies pour cette mission"
    titres = [
        ("F", f"Ta question, {prenom}, est : « {mission.question} ». Je la reformule pour en saisir l’essentiel."),
        ("H", "Quelles questions plus profondes cela ouvre-t-il, et d’où vient ce sujet dans la tradition algérienne ?"),
        ("F", "Voici une première solution, à construire avec des faits et des écoute mutuelle."),
        ("H", "Pour la mettre en place, commençons par des actions concrètes, mesurables et partagées."),
        ("F", "L’Algérie peut influencer le débat international par sa mémoire, sa culture et sa exigence de paix."),
        ("H", "En Algérie, optimisons cela par la transmission, la coopération et l’évaluation des résultats."),
        ("F", f"Une chanson algérienne peut éclairer ce sujet ; je m’appuie sur les références réunies : {references}."),
        ("H", "Je ne reproduis pas de paroles non vérifiées ; je privilégie le sens et la source de la chanson."),
        ("F", "Un penseur algérien nous aide à regarder cette question avec hauteur et responsabilité."),
        ("H", "Les femmes de la résistance algérienne nous rappellent que la dignité se défend aussi par la parole."),
        ("F", f"{prenom}, aide l’Algérie, le monde et l’humanité avec cette exigence de liberté et de dignité."),
        ("H", "Je te bénis, {prenom}, et t’invite à poser une nouvelle question pour approfondir.".format(prenom=prenom)),
        ("F", "Quelle question importante vas-tu poser à l’IA pour aller plus loin ?"),
    ]
    return [{"voix": voix, "texte": texte} for voix, texte in titres]


def manifest_de(mission: "Mission") -> list[dict]:
    repliques = mission.emission or _emission_secours(mission)
    couverture = _image(mission, "image_01")
    film = []
    for index, réplique in enumerate(repliques[:MAX_SCENES]):
        voix = réplique.get("voix", "F" if index % 2 == 0 else "H")
        film.append({
            "speaker": "IA FEMME" if voix == "F" else "IA HOMME",
            "voix": voix,
            "role": "émission",
            "texte": réplique.get("texte", ""),
            "image": couverture if index == 0 else (_image(mission, f"image_{(index % 10) + 1:02d}")),
            "decor": _decor(mission, f"{mission.question} {réplique.get('texte', '')}", index),
        })
    return film


def filtrer_sources(docs: list[dict], question: str) -> list[dict]:
    uniques: dict[str, dict] = {}
    for doc in docs:
        url = doc.get("url") or doc.get("titre", "")
        if not url or url in uniques:
            continue
        doc = dict(doc)
        doc["url"] = url
        doc["pertinence"] = float(doc.get("pertinence") or medias.pertinence(question, doc))
        doc["score_source"] = float(doc.get("score_source") or 50)
        uniques[url] = doc
    resultat = list(uniques.values())
    pertinentes = [doc for doc in resultat if doc["pertinence"] > 0]
    if pertinentes:
        resultat = pertinentes
    resultat.sort(key=lambda doc: (doc["pertinence"], doc["score_source"]), reverse=True)
    return resultat[:40]


async def classer_avec_ia(entries: list[dict]) -> list[dict]:
    if not entries:
        return []
    payload = [{"url": entry.get("url", ""), "titre": entry.get("titre", ""),
                "extrait": entry.get("texte", "")[:700]} for entry in entries[:30]]
    prompt = agents.CLASSEMENT_CONNAISSANCES.format(
        entries=json.dumps(payload, ensure_ascii=False))
    try:
        brut = await fleet.FLOTTE.call([{"role": "user", "content": prompt}], 900, 0.1)
    except Exception:
        return []
    data = fleet.extraire_json(brut)
    classes = data.get("classes", []) if isinstance(data, dict) else []
    if not isinstance(classes, list):
        return []
    urls = {entry.get("url") for entry in entries}
    return [item for item in classes if isinstance(item, dict) and item.get("url") in urls]


class Mission:
    def __init__(self, mid: int, question: str, consignes: str = "", ancien_article: str = "", prenom: str = ""):
        self.id = mid
        self.question = question
        self.prenom = memoire_store.nettoyer_prenom(prenom)
        self.contrat = {"kind": "document", "type": "article algérien", "formulation": ""}
        self.memoire = self._texte_memoire(consignes, ancien_article)
        self.memoire_algerienne = memoire_store.contexte(self.prenom)
        self.plan: dict = {}
        self.docs: list[dict] = []
        self.sections: list[dict] = []
        self.article: str = ""
        self.charts: list[dict] = []
        self.donnees: list[dict] = []
        self.data_note = ""
        self.images: list[str] = []
        self.emission: list[dict] = []
        self.manifest: list[dict] = []
        self.statut = "en attente"
        self.phase = ""
        self.t0 = time.monotonic()

    @staticmethod
    def _texte_memoire(consignes: str, ancien_article: str) -> str:
        if not (consignes or "").strip():
            return ""
        return agents.MEMOIRE.format(consignes=consignes.strip()[:600], ancien=(ancien_article or "")[:3500])


def charger_archive() -> list[dict]:
    try:
        data = json.loads(ARCHIVE.read_text(encoding="utf-8"))
        return data.get("missions", []) if isinstance(data, dict) else []
    except Exception:
        return []


def sauver_archive(missions: list[dict]) -> None:
    try:
        ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
        ARCHIVE.write_text(json.dumps({"missions": missions[-100:]}, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception:
        pass


def archiver(mission: Mission) -> None:
    entrees = [m for m in charger_archive() if m.get("id") != mission.id]
    entrees.append({
        "id": mission.id,
        "question": mission.question,
        "prenom": mission.prenom,
        "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "statut": mission.statut,
        "titre": (mission.article.split("\n")[0].lstrip("# ").strip()[:120] if mission.article else ""),
        "article": mission.article,
        "images": mission.images,
        "charts": mission.charts,
        "donnees": mission.donnees,
        "data_note": mission.data_note,
        "manifest": mission.manifest,
    })
    sauver_archive(entrees)


class Maitre:
    def __init__(self, bus):
        self.bus = bus

    async def _publier(self, mission: Mission, ev: dict) -> None:
        ev.setdefault("mission", mission.id)
        ev.setdefault("t", round(time.monotonic() - mission.t0, 1))
        await self.bus.publier(ev)

    async def _dire(self, mission: Mission, phrase: str, agent: str, type_: str = "info") -> None:
        await self._publier(mission, {"type": type_, "agent": agent, "texte": phrase})
        await self._publier(mission, {"type": "tts", "texte": phrase, "voix": voix_de(agent)})

    async def _dialogue(self, mission: Mission, phrase: str, voix: str) -> None:
        await self._publier(mission, {"type": "dialogue", "agent": "IA FEMME" if voix == "F" else "IA HOMME", "voix": voix, "texte": phrase})
        await self._publier(mission, {"type": "tts", "texte": phrase, "voix": voix})

    async def _llm(self, mission: Mission, prompt: str, max_tokens: int = 2400, temperature: float = 0.7, role: str = "reasoning"):
        reponse = await fleet.FLOTTE.call([{"role": "user", "content": prompt}], max_tokens, temperature, role=role)
        await self._publier(mission, {"type": "flotte", "cles": fleet.FLOTTE.stats()})
        return fleet.extraire_json(reponse), reponse

    async def planifier(self, mission: Mission) -> None:
        mission.phase = mission.statut = "plan"
        await self._dialogue(mission, f"{mission.prenom or 'ami'}, je prépare un article algérien pour ta question.", "H")
        prompt = agents.MAITRE.format(
            question=mission.question,
            contrat=contrat_texte(mission.contrat),
            prenom=mission.prenom or "ami",
            charte=agents.CHARTE_ALGERIENNE,
            memoire_algerienne=mission.memoire_algerienne,
        )
        if mission.memoire:
            prompt += "\n\n" + mission.memoire
        data, _ = await self._llm(mission, prompt)
        if not isinstance(data, dict) or not isinstance(data.get("plan"), list) or not data["plan"]:
            data, _ = await self._llm(mission, prompt + "\nRAPPEL ABSOLU : JSON brut uniquement.", 2400, 0.3)
        if not isinstance(data, dict) or not isinstance(data.get("plan"), list) or not data["plan"]:
            data = self._plan_secours(mission)
        mission.plan = data
        await self._publier(mission, {"type": "plan", "plan": mission.plan, "contrat": mission.contrat})
        await self._dialogue(mission, f"Le plan est prêt : {len(mission.plan['plan'])} sections. Je lance la recherche des sources.", "H")

    def _plan_secours(self, mission: Mission) -> dict:
        titres = agents.PLAN_SECOURS
        return {
            "maitre": "MAÎTRE DE FLOTTE DZ-STAR-IA",
            "type_contenu": "article algérien",
            "public": "lecteur francophone",
            "strategie": "plan produit de secours, sources à vérifier",
            "agents": [{"nom": n, "domaine": mission.question[:60], "angle": t} for t, n in titres[:3]],
            "plan": [{"n": i + 1, "titre": t, "agent": n, "angle": t} for i, (t, n) in enumerate(titres[:5])],
        }

    async def rechercher(self, mission: Mission) -> None:
        mission.phase = mission.statut = "recherche"
        await self._dialogue(mission, "Je rassemble des documents algériens et internationaux pour vérifier les références.", "F")

        async def publier(ev: dict) -> None:
            await self._publier(mission, ev)

        if fleet.PROVIDER == "ollama" and not fleet.WEB_RESEARCH:
            mission.docs = await knowledge.search(mission.question)
            await self._publier(mission, {"type": "recherche_finie", "total": len(mission.docs), "medias": 0, "classes": 0})
            return
        resultats = await asyncio.gather(
            leecher.moissonner(mission.question, [], publier),
            medias.rechercher(mission.question, publier),
            return_exceptions=True,
        )
        docs_libres = resultats[0] if isinstance(resultats[0], list) else []
        docs_medias = resultats[1] if isinstance(resultats[1], list) else []
        if isinstance(resultats[1], Exception):
            await publier({"type": "media_erreur", "media": "Base RSS",
                           "texte": str(resultats[1])[:180]})
        mission.docs = filtrer_sources([*docs_libres, *docs_medias], mission.question)
        classes = await classer_avec_ia([
            doc for doc in mission.docs if str(doc.get("moteur", "")).startswith("rss_")
        ])
        if classes:
            medias.mettre_a_jour_classes(classes)
        await self._publier(mission, {
            "type": "recherche_finie", "total": len(mission.docs),
            "medias": len(docs_medias), "classes": len(classes),
        })
        await self._dialogue(mission, f"{len(mission.docs)} documents sont réunis et les sources sont priorisées. Je vérifie ce qui peut être sourcé avant d’écrire.", "H")

    async def produire(self, mission: Mission) -> None:
        mission.phase = mission.statut = "production"
        plan = mission.plan
        agent_par_nom = {a.get("nom", ""): a for a in plan.get("agents", [])}
        contrat = contrat_texte(mission.contrat)
        resumes: list[str] = []
        sem = asyncio.Semaphore(1 if fleet.PROVIDER == "ollama" else max(2, min(24, len(fleet.FLOTTE.cles) * fleet.PARALLEL_PAR_CLE)))

        def expert_de(part: dict) -> dict:
            expert = dict(agent_par_nom.get(part.get("agent", "")) or {})
            return {
                "nom": expert.get("nom") or part.get("agent") or "Contributeur algérien",
                "domaine": expert.get("domaine") or mission.question[:60],
                "angle": expert.get("angle") or part.get("titre", ""),
            }

        async def produire_un(part: dict) -> None:
            expert = expert_de(part)
            async with sem:
                await self._publier(mission, {"type": "agent_debut", "agent": expert["nom"], "section": part["n"], "titre": part["titre"]})
                docs = "\n".join(
                    f"- [{d.get('media') or d.get('moteur', '')}] {d.get('titre', '')} ({d.get('url', '')}) "
                    f"fiabilité={d.get('fiabilite', 'n/a')} score={d.get('score_source', 'n/a')} {d.get('texte', '')[:280]}"
                    for d in mission.docs[:20]
                ) or "(aucune)"
                brut = await fleet.FLOTTE.call([{
                    "role": "user",
                    "content": agents.EXPERT.format(
                        nom=expert["nom"], domaine=expert["domaine"], angle=expert["angle"],
                        question=mission.question, prenom=mission.prenom or "ami", contrat=contrat,
                        charte=agents.CHARTE_ALGERIENNE, docs=docs,
                        resume="\n".join(resumes)[-1200:] or "(première section)",
                        memoire_algerienne=mission.memoire_algerienne,
                        memoire=mission.memoire or "(aucune réécriture)",
                        n=part["n"], titre=part["titre"], angle_section=part.get("angle") or part["titre"], min_mots=350,
                    ),
                }], 3000, 0.8, role="writing")
                texte = brut.strip()
                resumes.append(f"§{part['n']} {part['titre']} : {texte[:300]}")
                mission.sections.append({"n": part["n"], "titre": part["titre"], "agent": expert["nom"], "texte": texte, "mots": len(texte.split())})
                await self._publier(mission, {"type": "agent_fin", "agent": expert["nom"], "section": part["n"], "titre": part["titre"], "mots": len(texte.split())})

        await asyncio.gather(*(produire_un(part) for part in plan["plan"]))
        mission.sections.sort(key=lambda section: section["n"])
        await self._dialogue(mission, f"L’écriture est terminée : {len(mission.sections)} sections. Je fais maintenant relire le tout.", "F")

    async def valider(self, mission: Mission) -> None:
        mission.phase = mission.statut = "comité"
        contrat = contrat_texte(mission.contrat)
        for section in mission.sections:
            data, _ = await self._llm(mission, agents.CRITIQUE.format(contrat=contrat, titre=section["titre"], texte=section["texte"][:6000]), 500, 0.2, role="review")
            section["score"] = float(data.get("score", 7)) if isinstance(data, dict) else 7.0
            section["note"] = str(data.get("note", ""))[:300] if isinstance(data, dict) else ""
            await self._publier(mission, {"type": "note", "section": section["n"], "score": section["score"], "note": section["note"]})
        faibles = [section for section in mission.sections if section["score"] < 6.5]
        for section in faibles:
            brut = await fleet.FLOTTE.call([{
                "role": "user",
                "content": agents.REECRITURE.format(
                    domaine=section["agent"], titre=section["titre"], contrat=contrat,
                    charte=agents.CHARTE_ALGERIENNE, note=section["note"], texte=section["texte"][:6000], min_mots=350,
                ),
            }], 3000, 0.8, role="writing")
            section["texte"] = brut.strip()
            section["mots"] = len(section["texte"].split())
            section["score"] = None
            await self._publier(mission, {"type": "agent_fin", "agent": "Comité", "section": section["n"], "titre": section["titre"] + " (réécrite)", "mots": section["mots"]})
        await self._dialogue(mission, f"La relecture est faite. {len(faibles)} section(s) ont été retravaillées pour la clarté et les sources.", "H")

    async def illustrer(self, mission: Mission) -> None:
        mission.phase = mission.statut = "images"
        if not fleet.FLOTTE.cles:
            return
        dossier = fleet.MEDIA / f"mission_{mission.id}"
        sections = mission.sections or [{"titre": mission.question}]
        taches = []
        for index in range(10):
            nom = f"image_{index + 1:02d}"
            sujet = mission.question if index == 0 else sections[(index - 1) % len(sections)]["titre"]
            prompt = (
                f"Algerian editorial illustration for the article about: {mission.question[:180]}. "
                f"Visual theme: {sujet[:100]}. Algerian geometry, Mediterranean light, green white and red accents, "
                "respectful contemporary people, fully clothed, no text, no watermark."
            )
            taches.append((nom, fleet.FLOTTE.image(f"{prompt}. {STYLES[index % len(STYLES)]}.", dossier / f"{nom}.png")))
        resultats = await asyncio.gather(*(tache[1] for tache in taches), return_exceptions=True)
        for (nom, _), resultat in zip(taches, resultats):
            if resultat and not isinstance(resultat, Exception):
                relatif = f"mission_{mission.id}/{nom}.png"
                mission.images.append(relatif)
                await self._publier(mission, {"type": "image", "nom": nom, "url": f"/media/{relatif}"})
        await self._dialogue(mission, f"Dix illustrations algériennes ont été demandées, sans nudité. {len(mission.images)} image(s) sont disponibles.", "F")

    @staticmethod
    def _nombre_dans_texte(valeur: float, texte: str) -> bool:
        if not texte:
            return False
        nombres = {str(int(valeur))} if float(valeur).is_integer() else {str(valeur)}
        return any(re.search(rf"(?<![\d]){re.escape(n)}(?![\d])", texte) for n in nombres)

    async def analyser_donnees(self, mission: Mission) -> None:
        documents = "\n".join(
            f"URL: {d.get('url', '')}\nTITRE: {d.get('titre', '')}\nTEXTE: {d.get('texte', '')}"
            for d in mission.docs[:20]
        )[:16000] or "(aucun document)"
        try:
            data, _ = await self._llm(
                mission,
                agents.DONNEES.format(question=mission.question, documents=documents),
                900, 0.1)
        except Exception:
            data = None
        sources = {d.get("url"): d for d in mission.docs if d.get("url")}
        valides = []
        if isinstance(data, dict):
            items = data.get("donnees") or []
            if not isinstance(items, list):
                items = []
            for item in items[:8]:
                if not isinstance(item, dict) or item.get("source_url") not in sources:
                    continue
                try:
                    valeur = float(item.get("valeur"))
                except (TypeError, ValueError):
                    continue
                if not math.isfinite(valeur):
                    continue
                source = sources[item["source_url"]]
                if not self._nombre_dans_texte(valeur, source.get("texte", "")):
                    continue
                valides.append({
                    "indicateur": str(item.get("indicateur", "Indicateur"))[:100],
                    "valeur": int(valeur) if valeur.is_integer() else valeur,
                    "unite": str(item.get("unite", ""))[:40],
                    "annee": item.get("annee"),
                    "source_url": item["source_url"],
                    "contexte": str(item.get("contexte", ""))[:300],
                })
        mission.donnees = valides
        groupes: dict[str, list[dict]] = {}
        for item in valides:
            groupes.setdefault(item["indicateur"], []).append(item)
        mission.charts = []
        for indicator, items in list(groupes.items())[:4]:
            mission.charts.append({
                "titre": indicator,
                "labels": [str(item.get("annee") or sources[item["source_url"]].get("titre", "source"))[:28] for item in items],
                "data": [item["valeur"] for item in items],
                "type": "bar",
                "note": "Données chiffrées extraites de sources réunies ; chaque valeur est rattachée à son URL.",
                "sources": [item["source_url"] for item in items],
            })
        mission.data_note = (
            f"{len(valides)} donnée(s) chiffrée(s) vérifiable(s) dans les documents."
            if valides else "Aucune donnée chiffrée suffisamment traçable : aucun graphique inventé."
        )

    async def construire_emission(self, mission: Mission) -> None:
        documents = "\n".join(f"{d.get('titre', '')} — {d.get('url', '')}" for d in mission.docs[:20]) or "(aucune source)"
        try:
            data, _ = await self._llm(mission, agents.EMISSION.format(
                question=mission.question, prenom=mission.prenom or "ami", article=mission.article[:9000],
                documents=documents, memoire_algerienne=mission.memoire_algerienne, charte=agents.CHARTE_ALGERIENNE,
            ), 2200, 0.4)
            repliques = data.get("repliques", []) if isinstance(data, dict) else []
            if len(repliques) == 13 and all(isinstance(r, dict) and r.get("texte") for r in repliques):
                mission.emission = [{"voix": "F" if index % 2 == 0 else "H", "texte": str(r["texte"])[:700]} for index, r in enumerate(repliques)]
        except Exception:
            mission.emission = []
        if not mission.emission:
            mission.emission = _emission_secours(mission)

    async def assembler(self, mission: Mission) -> None:
        mission.phase = mission.statut = "assemblage"
        await self._dialogue(mission, "J’assemble l’article avec sa mise en page, ses images et ses sources.", "H")
        images = {Path(img).stem: img for img in mission.images}
        ordonnees = [images[f"image_{index:02d}"] for index in range(1, 11) if f"image_{index:02d}" in images]
        couverture = ordonnees[0] if ordonnees else None
        images_sections = ordonnees[1:]
        sections_txt = []
        utilisees = {couverture} if couverture else set()
        for index, section in enumerate(mission.sections):
            image = images_sections[index] if index < len(images_sections) else None
            if image:
                utilisees.add(image)
                sections_txt.append(f"![Illustration algérienne §{section['n']}](/media/{image})")
            sections_txt.append(f"## §{section['n']} — {section['titre']}\n\n{section['texte']}")
        restantes = [image for image in images_sections if image not in utilisees]
        if restantes:
            galerie = "\n\n".join(f"![Illustration algérienne](/media/{image})" for image in restantes)
            sections_txt.append(f"## Galerie algérienne\n\n{galerie}")
        data, _ = await self._llm(mission, agents.EDITEUR.format(
            question=mission.question, contrat=contrat_texte(mission.contrat), charte=agents.CHARTE_ALGERIENNE,
            sections="\n\n".join(sections_txt)[:9000],
        ), 1400, 0.5)
        titre = mission.question[:80]
        chapo = conclusion = ""
        if isinstance(data, dict):
            titre = str(data.get("titre") or titre)
            chapo = str(data.get("chapo") or "")
            conclusion = str(data.get("conclusion") or "")
        chapo_md = f"![Couverture algérienne](/media/{couverture})\n\n" if couverture else ""
        mission.article = f"# {titre}\n\n{chapo_md}{chapo}\n\n" + "\n\n".join(sections_txt) + (f"\n\n## Conclusion\n\n{conclusion}" if conclusion else "")
        await self.construire_emission(mission)
        mission.manifest = manifest_de(mission)
        mission.statut = "livrée"
        archiver(mission)
        await self._publier(mission, {
            "type": "livre", "titre": titre, "article": mission.article, "charts": mission.charts,
            "donnees": mission.donnees, "data_note": mission.data_note, "images": mission.images,
            "manifest": mission.manifest, "duree": round(time.monotonic() - mission.t0, 1),
        })
        await self._dialogue(mission, f"L’article « {titre[:70]} » est livré. Il est archivé et son animation est prête.", "F")

    async def lancer(self, mission: Mission) -> None:
        try:
            await self.planifier(mission)
            await self.rechercher(mission)
            await self.produire(mission)
            await self.valider(mission)
            await self.illustrer(mission)
            await self.analyser_donnees(mission)
            await self.assembler(mission)
        except Exception as exc:
            mission.statut = "échec"
            archiver(mission)
            await self._publier(mission, {"type": "erreur", "texte": str(exc)[:300]})
            await self._dire(mission, f"Une erreur a interrompu la mission : {str(exc)[:120]}", "MAÎTRE", "erreur")
