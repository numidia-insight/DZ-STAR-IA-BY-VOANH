"""Base locale des médias RSS/Atom et de la connaissance extraite."""
from __future__ import annotations

import asyncio
import ipaddress
import socket
from urllib.parse import urlsplit
import json
import re
import sqlite3
from contextlib import closing
import unicodedata
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from html import unescape
from html.parser import HTMLParser
from pathlib import Path

import httpx
from . import fleet

async def _public_get(client, url, **kwargs):
    if not fleet.WEB_RESEARCH:
        raise ValueError("Recherche réseau désactivée")
    parsed = urlsplit(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("URL interdite")
    if parsed.port not in {None, 80, 443}:
        raise ValueError("Port interdit")
    addresses = await asyncio.get_running_loop().getaddrinfo(
        parsed.hostname, parsed.port or (443 if parsed.scheme == "https" else 80),
        type=socket.SOCK_STREAM)
    if not addresses or any(not ipaddress.ip_address(a[4][0]).is_global for a in addresses):
        raise ValueError("Adresse non publique interdite")
    kwargs["follow_redirects"] = False
    # Connect to the validated IP, preserving HTTP Host and TLS SNI.
    # This avoids a second DNS lookup of the untrusted hostname.
    target = httpx.URL(url)
    ip = addresses[0][4][0]
    headers = httpx.Headers(kwargs.pop("headers", {}))
    headers["Host"] = target.netloc.decode("ascii")
    headers["Accept-Encoding"] = "identity"
    headers["Connection"] = "close"
    extensions = dict(kwargs.pop("extensions", {}))
    extensions["sni_hostname"] = parsed.hostname
    pinned = target.copy_with(host=ip)
    async with client.stream("GET", pinned, headers=headers,
                             extensions=extensions, **kwargs) as response:
        if response.headers.get("content-encoding", "identity").lower() != "identity":
            raise ValueError("Compression distante interdite")
        chunks = bytearray()
        async for chunk in response.aiter_bytes(chunk_size=65536):
            if len(chunks) + len(chunk) > 5 * 1024 * 1024:
                raise ValueError("Document trop volumineux")
            chunks.extend(chunk)
        clean_headers = httpx.Headers(response.headers)
        for key in ("content-encoding", "content-length", "transfer-encoding"):
            clean_headers.pop(key, None)
        return httpx.Response(response.status_code, headers=clean_headers,
                              content=bytes(chunks), request=response.request)


DOSSIER = Path.home() / "STARTRECK"
DB_PATH = DOSSIER / "medias.db"
SEED = Path(__file__).with_name("medias_seed.json")
USER_AGENT = "DZ-STAR-IA/1.0 - lecture publique des flux RSS"
STOP = {
    "le", "la", "les", "de", "des", "du", "un", "une", "et", "ou", "en", "dans", "pour", "qui", "que", "quoi", "comment", "pourquoi", "sur", "au", "aux", "à", "a", "est", "sont", "avec", "par", "plus", "tout", "tous", "cette", "ce", "cet", "son", "sa", "ses", "leur", "leurs", "nous", "vous", "il", "elle", "ils", "elles", "je", "veux", "fais", "fait", "algerie", "algérien", "algerien",
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS medias (
  id TEXT PRIMARY KEY,
  nom TEXT NOT NULL,
  pays TEXT NOT NULL,
  langue TEXT NOT NULL,
  site TEXT NOT NULL,
  flux TEXT NOT NULL,
  fiabilite INTEGER NOT NULL,
  priorite INTEGER NOT NULL,
  description TEXT NOT NULL,
  disponible INTEGER,
  dernier_test TEXT,
  delai_ms INTEGER,
  erreur TEXT
);
CREATE TABLE IF NOT EXISTS connaissances (
  url TEXT PRIMARY KEY,
  titre TEXT NOT NULL,
  media_id TEXT NOT NULL,
  media TEXT NOT NULL,
  pays TEXT NOT NULL,
  sujet TEXT NOT NULL,
  texte TEXT NOT NULL,
  categorie TEXT NOT NULL DEFAULT '',
  tags TEXT NOT NULL DEFAULT '[]',
  date_publication TEXT,
  date_extraction TEXT NOT NULL,
  fiabilite INTEGER NOT NULL,
  score_source REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_connaissances_sujet ON connaissances(sujet);
CREATE INDEX IF NOT EXISTS idx_connaissances_categorie ON connaissances(categorie);
"""


def _maintenant() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _connexion() -> sqlite3.Connection:
    connexion = sqlite3.connect(DB_PATH)
    connexion.row_factory = sqlite3.Row
    return connexion


def initialiser() -> None:
    DOSSIER.mkdir(parents=True, exist_ok=True)
    seeds = json.loads(SEED.read_text(encoding="utf-8"))
    with closing(_connexion()) as connexion, connexion:
        connexion.executescript(SCHEMA)
        for media in seeds:
            connexion.execute(
                """INSERT OR IGNORE INTO medias
                (id, nom, pays, langue, site, flux, fiabilite, priorite, description)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (media["id"], media["nom"], media["pays"], media["langue"],
                 media["site"], media["flux"], media["fiabilite"], media["priorite"],
                 media["description"]),
            )


def _score(media: sqlite3.Row | dict) -> int:
    disponibilite = media["disponible"]
    stabilite = 30 if disponibilite == 1 else (0 if disponibilite == 0 else 12)
    return round(media["fiabilite"] * 9 + media["priorite"] * .25 + stabilite)


def _media_dict(row: sqlite3.Row) -> dict:
    data = dict(row)
    data["score"] = _score(row)
    data["disponible_label"] = {1: "disponible", 0: "indisponible"}.get(data["disponible"], "à tester")
    return data


def liste_medias() -> list[dict]:
    initialiser()
    with closing(_connexion()) as connexion, connexion:
        rows = connexion.execute("SELECT * FROM medias").fetchall()
    return sorted((_media_dict(row) for row in rows), key=lambda media: media["score"], reverse=True)


def _medias_pour_test(limite: int | None = None, tous: bool = False) -> list[sqlite3.Row]:
    with closing(_connexion()) as connexion, connexion:
        if tous:
            rows = connexion.execute("SELECT * FROM medias ORDER BY priorite DESC, fiabilite DESC").fetchall()
        else:
            limite = limite or 8
            cutoff = (datetime.now(timezone.utc) - timedelta(hours=6)).isoformat(timespec="seconds")
            rows = connexion.execute(
                """SELECT * FROM medias
                WHERE dernier_test IS NULL OR dernier_test < ?
                ORDER BY priorite DESC, fiabilite DESC LIMIT ?""",
                (cutoff, limite),
            ).fetchall()
    return rows


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def _texte_enfants(element: ET.Element, noms: set[str]) -> str:
    for enfant in list(element):
        if _local(enfant.tag) in noms and enfant.text:
            return enfant.text.strip()
    return ""


def _lien_atom(element: ET.Element) -> str:
    liens = [enfant for enfant in list(element) if _local(enfant.tag) == "link"]
    for lien in liens:
        if lien.attrib.get("rel", "alternate") == "alternate" and lien.attrib.get("href"):
            return lien.attrib["href"]
    return liens[0].attrib.get("href", "") if liens else ""


def _items_root(root: ET.Element) -> list[dict]:
    elements = [enfant for enfant in list(root) if _local(enfant.tag) in {"item", "entry"}]
    if _local(root.tag) != "feed":
        elements += root.findall(".//item") + root.findall(".//entry")
    items = []
    vus = set()
    for element in elements:
        titre = _texte_enfants(element, {"title"})
        lien = _texte_enfants(element, {"link", "guid", "id"}) or _lien_atom(element)
        if not lien and _local(root.tag) == "feed":
            lien = _lien_atom(element)
        if not titre or not lien or lien in vus:
            continue
        vus.add(lien)
        description = _texte_enfants(element, {"description", "summary", "encoded", "content"})
        items.append({
            "titre": unescape(re.sub(r"<[^>]+>", "", titre)).strip(),
            "url": unescape(lien).strip(),
            "texte": nettoyer_texte(description),
            "date": _texte_enfants(element, {"pubdate", "published", "updated", "date"}),
        })
    return items


def parser_flux(contenu: bytes) -> list[dict]:
    root = ET.fromstring(contenu)
    if _local(root.tag) not in {"rss", "feed", "rdf"}:
        raise ValueError("Le flux ne contient pas de document RSS ou Atom")
    return _items_root(root)


class _ExtracteurHTML(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parties: list[str] = []
        self.ignore = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in {"script", "style", "noscript", "svg"}:
            self.ignore += 1
        if tag in {"p", "div", "br", "li", "article", "section", "h1", "h2", "h3"}:
            self.parties.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "noscript", "svg"} and self.ignore:
            self.ignore -= 1
        if tag in {"p", "div", "li", "article", "section", "h1", "h2", "h3"}:
            self.parties.append(" ")

    def handle_data(self, data: str) -> None:
        if not self.ignore:
            self.parties.append(data)


def nettoyer_texte(texte: str) -> str:
    if not texte:
        return ""
    extracteur = _ExtracteurHTML()
    try:
        extracteur.feed(texte)
        extracteur.close()
        texte = " ".join(extracteur.parties)
    except Exception:
        texte = re.sub(r"<[^>]+>", " ", texte)
    return re.sub(r"\s+", " ", unescape(texte)).strip()


def extraire_texte_html(texte: str, limite: int = 6000) -> str:
    return nettoyer_texte(texte)[:limite]


def _termes(texte: str) -> set[str]:
    normalise = unicodedata.normalize("NFKD", (texte or "").lower()).encode("ascii", "ignore").decode()
    return {mot for mot in re.findall(r"[a-z0-9]{2,}", normalise) if mot not in STOP and len(mot) > 2}


def pertinence(requete: str, item: dict) -> float:
    termes = _termes(requete)
    if not termes:
        return .5
    contenu = _termes(f"{item.get('titre', '')} {item.get('texte', '')}")
    return len(termes & contenu) / len(termes)


async def _tester_un(client: httpx.AsyncClient, media: sqlite3.Row) -> None:
    debut = datetime.now(timezone.utc)
    disponible = 0
    erreur = ""
    try:
        response = await _public_get(client, media["flux"], timeout=10, follow_redirects=True,
                                    headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        parser_flux(response.content)
        disponible = 1
    except Exception as exc:
        erreur = str(exc)[:240]
    delai = round((datetime.now(timezone.utc) - debut).total_seconds() * 1000)
    with closing(_connexion()) as connexion, connexion:
        connexion.execute(
            """UPDATE medias SET disponible=?, dernier_test=?, delai_ms=?, erreur=?
            WHERE id=?""",
            (disponible, _maintenant(), delai, erreur, media["id"]),
        )


async def tester_disponibilite(ids: list[str] | None = None, tous: bool = False) -> list[dict]:
    initialiser()
    rows = _medias_pour_test(tous=tous)
    if ids is not None:
        rows = [row for row in rows if row["id"] in ids]
    sem = asyncio.Semaphore(3)
    async with httpx.AsyncClient(trust_env=False) as client:
        async def tester(row: sqlite3.Row) -> None:
            async with sem:
                await _tester_un(client, row)
        await asyncio.gather(*(tester(row) for row in rows))
    return liste_medias()


async def _items_flux(client: httpx.AsyncClient, media: dict) -> list[dict]:
    response = await _public_get(client, media["flux"], timeout=12, follow_redirects=True,
                                headers={"User-Agent": USER_AGENT})
    response.raise_for_status()
    return parser_flux(response.content)


async def _lire_article(client: httpx.AsyncClient, item: dict) -> str:
    texte_flux = item.get("texte", "")
    url = item.get("url", "")
    if not url.startswith(("http://", "https://")):
        return texte_flux[:6000]
    try:
        response = await _public_get(client, url, timeout=12, follow_redirects=True,
                                    headers={"User-Agent": USER_AGENT})
        if response.status_code == 200:
            texte = extraire_texte_html(response.text)
            if len(texte) > 180:
                return texte
    except Exception:
        pass
    return texte_flux[:6000]


def _enregistrer_connaissance(doc: dict, requete: str) -> None:
    with closing(_connexion()) as connexion, connexion:
        connexion.execute(
            """INSERT INTO connaissances
            (url, titre, media_id, media, pays, sujet, texte, date_publication,
             date_extraction, fiabilite, score_source)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(url) DO UPDATE SET
              titre=excluded.titre, texte=excluded.texte, sujet=excluded.sujet,
              date_publication=excluded.date_publication, date_extraction=excluded.date_extraction,
              fiabilite=excluded.fiabilite, score_source=excluded.score_source""",
            (doc["url"], doc["titre"][:500], doc["media_id"], doc["media"], doc["pays"],
             requete[:500], doc["texte"][:6000], doc.get("date", "")[:80], _maintenant(),
             doc["fiabilite"], doc["score_source"]),
        )


async def rechercher(requete: str, publier=None, max_articles: int = 12) -> list[dict]:
    initialiser()
    await tester_disponibilite()
    disponibles = [media for media in liste_medias() if media["disponible"] == 1]
    if not disponibles:
        return []
    sem = asyncio.Semaphore(3)
    async with httpx.AsyncClient(trust_env=False) as client:
        async def traitier(media: dict) -> list[dict]:
            async with sem:
                try:
                    items = await _items_flux(client, media)
                except Exception as exc:
                    if publier:
                        await publier({"type": "media_erreur", "media": media["nom"], "texte": str(exc)[:180]})
                    return []
                for item in items:
                    item["pertinence"] = pertinence(requete, item)
                items = [item for item in items if item["pertinence"] >= .25]
                items.sort(key=lambda item: item["pertinence"], reverse=True)
                selection = items[:2]
                for item in selection:
                    item["texte"] = await _lire_article(client, item)
                docs = []
                for item in selection:
                    docs.append({
                        "moteur": f"rss_{media['id']}", "media_id": media["id"],
                        "media": media["nom"], "pays": media["pays"], "titre": item["titre"],
                        "url": item["url"], "texte": item["texte"], "date": item.get("date", ""),
                        "fiabilite": media["fiabilite"], "priorite": media["priorite"],
                        "score_source": _score(media), "pertinence": round(item["pertinence"], 3),
                    })
                if publier:
                    await publier({"type": "media_flux", "media": media["nom"],
                                   "trouves": len(items), "selection": len(docs)})
                return docs
        resultats = await asyncio.gather(*(traitier(media) for media in disponibles[:8]))
    docs = [doc for groupe in resultats for doc in groupe]
    docs.sort(key=lambda doc: (doc["pertinence"], doc["score_source"]), reverse=True)
    docs = docs[:max_articles]
    for doc in docs:
        _enregistrer_connaissance(doc, requete)
    return docs


def connaissances(recherche: str = "", categorie: str = "", limite: int = 150) -> list[dict]:
    initialiser()
    clauses = []
    params: list = []
    if recherche.strip():
        clauses.append("(titre LIKE ? OR texte LIKE ? OR sujet LIKE ?)")
        terme = f"%{recherche.strip()}%"
        params.extend([terme, terme, terme])
    if categorie and categorie != "Toutes":
        clauses.append("categorie=?")
        params.append(categorie)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    with closing(_connexion()) as connexion, connexion:
        rows = connexion.execute(
            f"SELECT * FROM connaissances{where} ORDER BY date_extraction DESC LIMIT ?",
            (*params, max(1, min(limite, 500))),
        ).fetchall()
    return [dict(row) for row in rows]


def categories() -> list[str]:
    initialiser()
    with closing(_connexion()) as connexion, connexion:
        rows = connexion.execute(
            "SELECT DISTINCT categorie FROM connaissances WHERE categorie != '' ORDER BY categorie"
        ).fetchall()
    return [row[0] for row in rows]


def mettre_a_jour_classes(classes: list[dict]) -> int:
    initialiser()
    total = 0
    with closing(_connexion()) as connexion, connexion:
        for item in classes:
            if not isinstance(item, dict) or not item.get("url"):
                continue
            tags = item.get("tags") or []
            if not isinstance(tags, list):
                tags = [str(tags)]
            cursor = connexion.execute(
                """UPDATE connaissances SET categorie=?, tags=? WHERE url=?""",
                (str(item.get("categorie", ""))[:100], json.dumps(tags[:8], ensure_ascii=False),
                 str(item["url"])),
            )
            total += cursor.rowcount
    return total


def stats() -> dict:
    initialiser()
    with closing(_connexion()) as connexion, connexion:
        total = connexion.execute("SELECT COUNT(*) FROM connaissances").fetchone()[0]
        disponibles = connexion.execute("SELECT COUNT(*) FROM medias WHERE disponible=1").fetchone()[0]
        medias_total = connexion.execute("SELECT COUNT(*) FROM medias").fetchone()[0]
    return {"articles": total, "medias_disponibles": disponibles, "medias_total": medias_total,
            "categories": categories()}
