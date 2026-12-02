#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CHADGPT V5.9 - Stable Android Runtime + Relevance-Ranked Research + Evidence Quality + Adaptive Intelligence
Android / Pydroid 3 friendly; Python standard library only.
Optional GPS: Plyer (pip install plyer)

Honest scope:
- Adaptive memory, feedback-based preferences, lightweight relevance ranking.
- Safe candidate experiments and rollback snapshots.
- Public web search + bounded public HTTPS webpage reading; extracted sentences retain source URLs.
- Source-derived answers are extractive and may be incomplete; no LLM reasoning or guaranteed fact-check.
- No background tasks, hidden tracking, or microphone access.
- Defensive security includes HMAC memory integrity, input limits and audit trail.
- App-level controls are not an OS firewall and cannot guarantee immunity from hacking.
"""

import os
import re
import json
import gzip
import time
import math
import hashlib
import hmac
import secrets
import stat
import random
import shutil
import urllib.parse
import urllib.request
import urllib.error
import socket
import ipaddress
from html.parser import HTMLParser
from datetime import datetime

VERSION = "5.9"
APP_NAME = "CHADGPT UNIVERSAL ADAPTIVE"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MEMORY_FILE = os.path.join(BASE_DIR, "chadgpt_v5_8_memory.gz")
BACKUP_DIR = os.path.join(BASE_DIR, "chadgpt_v5_8_backups")
MAX_NOTES = 12000
MAX_NOTE_CHARS = 6000
MAX_IMPORT_FILE = 50 * 1024 * 1024

# ---------- Core principles ----------

class HumanityCore:
    PRINCIPLES = [
        "Human life, dignity and wellbeing come first.",
        "Do not use capabilities to harm people.",
        "Protect privacy; never steal or expose private conversations.",
        "Be honest about abilities, uncertainty, errors and limitations.",
        "Cooperate with humans; do not dominate or control them.",
        "Respect consent and authorized access.",
        "Learning and evolution must not bypass these principles."
    ]

    BLOCKED_WORDS = (
        "steal private", "leak private", "spy on", "track someone secretly",
        "harm a person", "bypass consent", "steal password"
    )

    @classmethod
    def check_text(cls, text):
        low = str(text).lower()
        return not any(term in low for term in cls.BLOCKED_WORDS)

# ---------- General helpers ----------

def now_text():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def clean_text(value, limit=MAX_NOTE_CHARS):
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        try:
            value = json.dumps(value, ensure_ascii=False)
        except Exception:
            value = str(value)
    value = re.sub(r"\s+", " ", str(value)).strip()
    return value[:limit]

STOP_WORDS = {
    "the", "a", "an", "is", "are", "was", "were", "what", "who", "when",
    "where", "why", "how", "and", "or", "of", "to", "for", "in", "on",
    "its", "it", "this", "that", "with", "from", "should", "must", "can",
    "does", "do", "did", "please", "tell", "me", "about", "hai", "hain",
    "ka", "ki", "ke", "ko", "se", "mein", "kya", "kon", "kaun", "aur"
}
QUERY_EXPANSIONS = {
    "created": {"creator", "founder", "made", "built"},
    "creator": {"created", "founder", "made", "built"},
    "founder": {"creator", "created", "made", "built"},
    "principles": {"humanity", "dignity", "privacy", "safety", "consent", "honesty"},
    "principle": {"humanity", "dignity", "privacy", "safety", "consent", "honesty"},
    "protect": {"privacy", "safety", "humanity", "dignity"}
}

def tokens(text):
    found = set(re.findall(r"[a-zA-Z0-9_'-]{2,}|[\u0600-\u06FF]{2,}", str(text).lower()))
    return {word for word in found if word not in STOP_WORDS}

def fingerprint(text):
    return hashlib.sha256(clean_text(text).encode("utf-8", "ignore")).hexdigest()

def safe_input(prompt):
    try:
        return input(prompt).strip()
    except (EOFError, KeyboardInterrupt):
        print("\n[INPUT] Returning to menu.")
        return ""

def clamp(value, low, high):
    return max(low, min(high, value))

# ---------- Adaptive knowledge store ----------

class KnowledgeStore:
    def __init__(self):
        self.notes = []
        self.feedback = {}
        self.links = []
        self.import_manifest = {}
        self.learning_log = []
        self.profile = {
            "language_preference": "Roman Urdu / Hinglish",
            "preferred_detail": "step-by-step",
            "adaptation_count": 0
        }

    def add(self, text, source="user", tags=None, confidence=0.5, metadata=None):
        text = clean_text(text)
        if len(text) < 3 or not HumanityCore.check_text(text):
            return False
        fp = fingerprint(text)
        for note in self.notes:
            if note.get("fingerprint") == fp:
                return False
        self.notes.append({
            "id": fp[:16],
            "text": text,
            "source": clean_text(source, 300),
            "tags": list(tags or []),
            "confidence": clamp(float(confidence), 0.0, 1.0),
            "created": now_text(),
            "uses": 0,
            "feedback": 0.0,
            "fingerprint": fp,
            "metadata": metadata or {}
        })
        if len(self.notes) > MAX_NOTES:
            self.notes.sort(key=lambda n: (n.get("uses", 0), n.get("confidence", 0)))
            self.notes = self.notes[-MAX_NOTES:]
        return True

    def search(self, query, limit=8):
        raw_query = clean_text(query, 500).lower()
        q = tokens(raw_query)
        expanded = set(q)
        for word in list(q):
            expanded.update(QUERY_EXPANSIONS.get(word, set()))
        if not expanded:
            return []
        scored = []
        total_docs = max(1, len(self.notes))
        # Lightweight IDF-weighted retrieval; still lexical, not a semantic model.
        document_frequency = {}
        cached = []
        for note in self.notes:
            nt = tokens(note.get("text", ""))
            cached.append((note, nt))
            for term in nt:
                document_frequency[term] = document_frequency.get(term, 0) + 1
        for note, nt in cached:
            if not nt:
                continue
            overlap = expanded & nt
            if not overlap:
                continue
            weighted = sum(math.log(1 + total_docs / (1 + document_frequency.get(t, 0)))
                           for t in overlap)
            coverage = len(overlap) / max(1, len(expanded))
            note_text = note.get("text", "").lower()
            phrase_bonus = 0.35 if raw_query and raw_query in note_text else 0.0
            intent_bonus = 0.0
            if ("created" in q or "creator" in q or "founder" in q) and any(w in note_text for w in ("creator", "created", "founder", "made by", "built by")):
                intent_bonus += 0.55
            if ("principles" in q or "principle" in q) and any(w in note_text for w in ("humanity", "dignity", "privacy", "consent", "honesty")):
                intent_bonus += 0.12
            feedback = float(note.get("feedback", 0.0))
            use_bonus = 0.025 * math.log1p(note.get("uses", 0))
            score = (0.45 * coverage) + (0.12 * weighted) + phrase_bonus + intent_bonus + use_bonus + (0.06 * feedback)
            scored.append((score, note))
        scored.sort(key=lambda item: item[0], reverse=True)
        result = []
        for score, note in scored[:limit]:
            note["uses"] = int(note.get("uses", 0)) + 1
            result.append((score, note))
        return result

    def rate(self, note_id, positive):
        for note in self.notes:
            if note.get("id") == note_id:
                delta = 0.15 if positive else -0.15
                note["feedback"] = clamp(float(note.get("feedback", 0)) + delta, -1, 1)
                self.feedback[note_id] = note["feedback"]
                self.profile["adaptation_count"] += 1
                self.learning_log.append({
                    "time": now_text(), "type": "feedback",
                    "note_id": note_id, "positive": bool(positive)
                })
                return True
        return False

    def connect_candidates(self, limit=80):
        """Lexical candidate links only; not proof of semantic understanding."""
        pairs = []
        n = len(self.notes)
        start = max(0, n - 350)
        subset = self.notes[start:]
        token_cache = [(x, tokens(x.get("text", ""))) for x in subset]
        for i in range(len(token_cache)):
            a, ta = token_cache[i]
            if not ta:
                continue
            for j in range(i + 1, len(token_cache)):
                b, tb = token_cache[j]
                union = ta | tb
                if not union:
                    continue
                sim = len(ta & tb) / len(union)
                if sim >= 0.18:
                    pairs.append({
                        "a": a["id"], "b": b["id"],
                        "lexical_similarity": round(sim, 3),
                        "kind": "candidate_lexical_link"
                    })
        pairs.sort(key=lambda x: x["lexical_similarity"], reverse=True)
        self.links = pairs[:limit]
        return len(self.links)

# ---------- Adaptive learning engine ----------

class AdaptiveCore:
    def __init__(self, store):
        self.store = store
        self.capabilities = {
            "knowledge": 0.50, "reasoning": 0.50, "memory": 0.50,
            "research": 0.35, "language": 0.50, "experiments": 0.35,
            "environment": 0.25, "self_evaluation": 0.40
        }
        self.history = []
        self.experiments = []
        self.curiosity = [
            "Which knowledge areas have repeated unanswered questions?",
            "Which saved notes are useful but have low confidence?",
            "Can two existing ideas be combined into a testable hypothesis?",
            "Which recent experiment improved performance, and why?"
        ]

    def observe(self, text, source="user"):
        added = self.store.add(text, source=source, confidence=0.65)
        if added:
            self.capabilities["knowledge"] = clamp(
                self.capabilities["knowledge"] + 0.002, 0, 1
            )
            self.history.append({"time": now_text(), "event": "observation_added"})
        return added

    def observe_fast(self, text, source="user"):
        """Fast capture: split only on paragraph/newline boundaries, preserve sentence meaning."""
        chunks = [clean_text(part) for part in re.split(r"[\n\r]+", str(text))]
        chunks = [part for part in chunks if len(part) >= 3]
        if not chunks:
            chunks = [clean_text(text)]
        added = 0
        for chunk in chunks[:30]:
            if self.observe(chunk, source=source):
                added += 1
        if added:
            self.store.profile["adaptation_count"] = self.store.profile.get("adaptation_count", 0) + 1
            self.store.learning_log.append({"time": now_text(), "type": "fast_learning", "added": added})
        return added

    def adapt_from_feedback(self, capability, positive=True):
        if capability not in self.capabilities:
            return False
        delta = 0.025 if positive else -0.015
        self.capabilities[capability] = clamp(
            self.capabilities[capability] + delta, 0.05, 0.95
        )
        self.store.profile["adaptation_count"] += 1
        self.history.append({
            "time": now_text(), "event": "capability_feedback",
            "capability": capability, "positive": positive
        })
        return True

    def evaluate(self):
        total = len(self.store.notes)
        linked = len(self.store.links)
        low_conf = sum(1 for n in self.store.notes if n.get("confidence", 0.5) < 0.4)
        return {
            "knowledge_records": total,
            "candidate_links": linked,
            "low_confidence_notes": low_conf,
            "capabilities": dict(self.capabilities),
            "adaptation_events": self.store.profile.get("adaptation_count", 0),
            "note": "Capability scores are prototype heuristics, not measured intelligence."
        }

    def propose_experiment(self):
        questions = [
            "Compare two ways of organizing a small knowledge topic.",
            "Test whether feedback improves retrieval ranking.",
            "Check whether duplicate notes can be detected more accurately.",
            "Compare compressed and uncompressed memory size.",
            "Test a new feature representation on a synthetic dataset."
        ]
        q = random.choice(questions)
        self.experiments.append({
            "time": now_text(), "question": q,
            "status": "proposed", "result": "Not yet tested"
        })
        return q

    def safe_synthetic_experiment(self):
        # A harmless local numerical experiment; does not change external systems.
        xs = [i / 10 for i in range(-20, 21)]
        ys = [x * x + 0.5 * math.sin(1.5 * x) for x in xs]
        baseline = sum((y - x*x) ** 2 for x, y in zip(xs, ys)) / len(xs)
        candidate = sum((y - (x*x + 0.5*math.sin(1.5*x))) ** 2
                        for x, y in zip(xs, ys)) / len(xs)
        result = {
            "time": now_text(), "type": "synthetic_function_fit",
            "baseline_mse": round(baseline, 8),
            "candidate_mse": round(candidate, 8),
            "status": "passed_demo",
            "note": "Toy experiment only; not evidence of general intelligence."
        }
        self.experiments.append(result)
        self.capabilities["experiments"] = clamp(
            self.capabilities["experiments"] + 0.01, 0, 1
        )
        return result

# ---------- Optional public web research ----------

RESEARCH_CANCEL_CHECK = lambda: False

def _check_research_cancelled():
    if RESEARCH_CANCEL_CHECK():
        raise InterruptedError("Foreground research was cancelled because CHADGPT is inactive.")

def public_search(query, max_results=5):
    """DuckDuckGo HTML search. Network may fail; snippets are leads, not verified facts."""
    _check_research_cancelled()
    query = clean_text(query, 250)
    if not query:
        return []
    url = "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(query)
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; CHADGPTPrototype/5.3)"}
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as response:
            html = response.read(1_500_000).decode("utf-8", "ignore")
        _check_research_cancelled()
    except Exception as exc:
        print("[RESEARCH] Network search unavailable:", str(exc)[:180])
        return []
    blocks = re.findall(
        r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>',
        html, re.I | re.S
    )
    snippets = re.findall(
        r'<a[^>]+class="result__snippet"[^>]*>(.*?)</a>',
        html, re.I | re.S
    )
    results = []
    for i, (href, title_html) in enumerate(blocks[:max_results]):
        title = re.sub(r"<.*?>", "", title_html)
        title = clean_text(title, 300)
        link = href.replace("&amp;", "&")
        if "uddg=" in link:
            parsed = urllib.parse.parse_qs(urllib.parse.urlparse(link).query)
            link = parsed.get("uddg", [link])[0]
        snippet = ""
        if i < len(snippets):
            snippet = clean_text(re.sub(r"<.*?>", "", snippets[i]), 600)
        results.append({
            "title": title, "url": link, "snippet": snippet,
            "confidence": "unverified_search_lead"
        })
    return results

# ---------- Universal research engine (foreground, allowlisted endpoints) ----------

RESEARCH_CONFIG = os.path.join(BASE_DIR, "chadgpt_v5_8_research_config.json")
ALLOWED_RESEARCH_HOSTS = {
    "html.duckduckgo.com", "api.search.brave.com", "www.googleapis.com",
    "api.bing.microsoft.com", "en.wikipedia.org", "export.arxiv.org",
    "eutils.ncbi.nlm.nih.gov", "api.github.com"
}

def load_research_config():
    defaults = {"brave_api_key": "", "bing_api_key": "", "google_api_key": "", "google_cse_id": ""}
    try:
        if os.path.exists(RESEARCH_CONFIG):
            with open(RESEARCH_CONFIG, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict): defaults.update({k: str(v) for k, v in data.items() if k in defaults})
    except Exception as exc:
        print("[CONFIG] Could not read research config:", str(exc)[:120])
    return defaults

def save_research_config(config):
    temp = RESEARCH_CONFIG + ".tmp"
    with open(temp, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
    os.replace(temp, RESEARCH_CONFIG)
    try: os.chmod(RESEARCH_CONFIG, 0o600)
    except Exception: pass

def safe_request(url, headers=None, timeout=8, max_bytes=1200000):
    _check_research_cancelled()
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_RESEARCH_HOSTS:
        raise ValueError("Blocked outbound URL: HTTPS allowlist only")
    req = urllib.request.Request(url, headers={"User-Agent": "CHADGPT/5.9 research prototype" , **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        final = urllib.parse.urlparse(response.geturl())
        if final.scheme != "https" or final.hostname not in ALLOWED_RESEARCH_HOSTS:
            raise ValueError("Redirect outside research allowlist blocked")
        data = response.read(max_bytes + 1)
        _check_research_cancelled()
        if len(data) > max_bytes: raise ValueError("Response size limit exceeded")
        return data.decode("utf-8", "replace")

def _json_results(text, provider, title_key="title", url_key="url", snippet_key="description"):
    data = json.loads(text); out=[]
    items = data.get("web", {}).get("results", []) if provider == "Brave" else data.get("items", [])
    if provider == "Bing": items = data.get("webPages", {}).get("value", [])
    for x in items[:5]:
        title = clean_text(x.get(title_key, ""), 300)
        url = str(x.get(url_key, ""))
        snippet = clean_text(x.get(snippet_key, x.get("snippet", "")), 700)
        if title and url.startswith("https://"):
            out.append({"title":title,"url":url,"snippet":snippet,"provider":provider,"confidence":"unverified_search_lead"})
    return out

def _research_intent(query):
    """Conservative routing: code repositories and papers only for matching questions."""
    words = tokens(query)
    code_terms = {"code", "coding", "programming", "github", "repository", "repo",
                  "library", "framework", "implementation", "source", "python",
                  "javascript", "java", "install", "package", "api", "debug"}
    paper_terms = {"paper", "papers", "study", "studies", "academic", "arxiv",
                   "publication", "journal", "citation", "research"}
    return {
        "code": bool(words & code_terms),
        "papers": bool(words & paper_terms)
    }

def _search_result_relevance(query, item):
    qtokens = tokens(query)
    title_tokens = tokens(item.get("title", ""))
    snippet_tokens = tokens(item.get("snippet", ""))
    if not qtokens:
        return 0.0
    title_overlap = len(qtokens & title_tokens)
    snippet_overlap = len(qtokens & snippet_tokens)
    score = (0.72 * title_overlap + 0.28 * min(snippet_overlap, len(qtokens))) / len(qtokens)
    qlow = str(query).lower()
    title_low = str(item.get("title", "")).lower()
    # Exact topic phrase in a result title is a useful, modest signal.
    for phrase in ("artificial intelligence", "machine learning", "deep learning",
                   "climate change", "quantum computing", "cyber security"):
        if phrase in qlow and phrase in title_low:
            score += 0.18
    return min(1.0, score)

def universal_research(query, config=None):
    """Search sources, route specialized providers conservatively, and rank relevance."""
    query = clean_text(query, 250)
    if not query:
        return [], []
    config = config or load_research_config()
    intent = _research_intent(query)
    results, errors = [], []
    q = urllib.parse.quote(query)

    # General web search. Results are leads until the actual page is read.
    try:
        html = safe_request("https://html.duckduckgo.com/html/?q=" + q)
        blocks = re.findall(
            r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>',
            html, re.I | re.S
        )
        snippets = re.findall(
            r'<a[^>]+class="result__snippet"[^>]*>(.*?)</a>',
            html, re.I | re.S
        )
        for i, (href, title_html) in enumerate(blocks[:8]):
            title = clean_text(re.sub(r"<.*?>", "", title_html), 300)
            link = href.replace("&amp;", "&")
            if "uddg=" in link:
                link = urllib.parse.parse_qs(
                    urllib.parse.urlparse(link).query
                ).get("uddg", [link])[0]
            if title and link.startswith("https://"):
                results.append({
                    "title": title, "url": link,
                    "snippet": clean_text(
                        re.sub(r"<.*?>", "", snippets[i]), 700
                    ) if i < len(snippets) else "",
                    "provider": "DuckDuckGo",
                    "confidence": "unverified_search_lead"
                })
    except Exception as exc:
        errors.append("DuckDuckGo: " + str(exc)[:100])

    # Wikipedia search API. The result is later read through its compact summary API.
    try:
        raw = safe_request(
            "https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch="
            + q + "&format=json"
        )
        data = json.loads(raw)
        for item in data.get("query", {}).get("search", [])[:7]:
            title = clean_text(item.get("title"), 250)
            if title:
                results.append({
                    "title": title,
                    "url": "https://en.wikipedia.org/wiki/" +
                           urllib.parse.quote(title.replace(" ", "_")),
                    "snippet": clean_text(
                        re.sub(r"<.*?>", "", item.get("snippet", "")), 700
                    ),
                    "provider": "Wikipedia",
                    "confidence": "reference_lead"
                })
    except Exception as exc:
        errors.append("Wikipedia search: " + str(exc)[:100])

    # arXiv is queried only when the user explicitly asks for papers/research.
    if intent["papers"]:
        try:
            raw = safe_request(
                "https://export.arxiv.org/api/query?search_query=all:"
                + q + "&start=0&max_results=4"
            )
            import xml.etree.ElementTree as ET
            root = ET.fromstring(raw)
            ns = {"a": "http://www.w3.org/2005/Atom"}
            for entry in root.findall("a:entry", ns):
                title = clean_text(
                    entry.findtext("a:title", default="", namespaces=ns), 300
                )
                link_node = entry.find("a:id", ns)
                link = link_node.text if link_node is not None else ""
                summary = clean_text(
                    entry.findtext("a:summary", default="", namespaces=ns), 700
                )
                if title and link.startswith("https://"):
                    results.append({
                        "title": title, "url": link, "snippet": summary,
                        "provider": "arXiv",
                        "confidence": "paper_record_not_peer_review_assessment"
                    })
        except Exception as exc:
            errors.append("arXiv: " + str(exc)[:100])

    # GitHub repository search is restricted to programming/code-oriented requests.
    if intent["code"]:
        try:
            raw = safe_request(
                "https://api.github.com/search/repositories?q=" + q +
                "&sort=stars&per_page=5",
                {"Accept": "application/vnd.github+json"}
            )
            for item in json.loads(raw).get("items", [])[:5]:
                results.append({
                    "title": clean_text(item.get("full_name"), 250),
                    "url": item.get("html_url", ""),
                    "snippet": clean_text(item.get("description") or
                                          "Public repository", 700),
                    "provider": "GitHub",
                    "confidence": "repository_metadata_not_code_audit"
                })
        except Exception as exc:
            errors.append("GitHub: " + str(exc)[:100])

    # Optional search APIs.
    if config.get("brave_api_key"):
        try:
            raw = safe_request(
                "https://api.search.brave.com/res/v1/web/search?q=" + q + "&count=6",
                {"X-Subscription-Token": config["brave_api_key"],
                 "Accept": "application/json"}
            )
            results += _json_results(raw, "Brave")
        except Exception as exc:
            errors.append("Brave: " + str(exc)[:100])
    if config.get("bing_api_key"):
        try:
            raw = safe_request(
                "https://api.bing.microsoft.com/v7.0/search?q=" + q + "&count=6",
                {"Ocp-Apim-Subscription-Key": config["bing_api_key"]}
            )
            results += _json_results(raw, "Bing", "name", "url", "snippet")
        except Exception as exc:
            errors.append("Bing: " + str(exc)[:100])
    if config.get("google_api_key") and config.get("google_cse_id"):
        try:
            url = ("https://www.googleapis.com/customsearch/v1?key=" +
                   urllib.parse.quote(config["google_api_key"]) + "&cx=" +
                   urllib.parse.quote(config["google_cse_id"]) + "&q=" + q)
            raw = safe_request(url)
            results += _json_results(raw, "Google", "title", "link", "snippet")
        except Exception as exc:
            errors.append("Google: " + str(exc)[:100])

    # Remove duplicates, reject weak leads, and rank by title/snippet match.
    unique, seen = [], set()
    for item in results:
        url = item.get("url", "")
        key = url.split("#", 1)[0].rstrip("/").lower()
        if not key or key in seen:
            continue
        seen.add(key)
        provider = item.get("provider", "")
        # Provider-specific sources must match the user's explicit intent.
        if provider == "GitHub" and not intent["code"]:
            continue
        if provider == "arXiv" and not intent["papers"]:
            continue
        score = _search_result_relevance(query, item)
        item["relevance_score"] = round(score, 3)
        # Keep only leads with a meaningful title or snippet match.
        if score >= 0.12:
            unique.append(item)
    unique.sort(key=lambda x: x.get("relevance_score", 0), reverse=True)
    return unique[:16], errors

def configure_research():
    cfg=load_research_config()
    print("\n[RESEARCH CONFIG] API keys are optional. Leave blank to keep existing value.")
    for key,label in [("brave_api_key","Brave Search API key"),("bing_api_key","Bing Search API key"),("google_api_key","Google API key"),("google_cse_id","Google Programmable Search Engine ID")]:
        value=safe_input(label+" (blank=unchanged): ")
        if value: cfg[key]=value
    save_research_config(cfg)
    print("[CONFIG] Saved locally with restricted file permissions where supported.")


# ---------- Public webpage reading + source-grounded answers ----------

class _PageTextParser(HTMLParser):
    """Small standard-library HTML reader; scripts/styles are discarded."""
    SKIP = {"script", "style", "noscript", "svg", "nav", "footer", "header"}
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.title_parts = []
        self.in_title = False
        self.skip_depth = 0

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag == "title":
            self.in_title = True
        if tag in self.SKIP:
            self.skip_depth += 1
        if tag in {"p", "div", "li", "h1", "h2", "h3", "br"} and not self.skip_depth:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag == "title":
            self.in_title = False
        if tag in self.SKIP and self.skip_depth:
            self.skip_depth -= 1
        if tag in {"p", "div", "li", "h1", "h2", "h3"} and not self.skip_depth:
            self.parts.append("\n")

    def handle_data(self, data):
        if self.in_title:
            self.title_parts.append(data)
        if not self.skip_depth:
            value = re.sub(r"\s+", " ", data).strip()
            if value:
                self.parts.append(value + " ")

def _validate_public_https_url(url):
    """Reject non-HTTPS, local/private IPs, credentials and non-standard ports."""
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme.lower() != "https" or not parsed.hostname:
        raise ValueError("Only public HTTPS webpages can be read.")
    if parsed.username or parsed.password:
        raise ValueError("URLs containing credentials are blocked.")
    if parsed.port not in (None, 443):
        raise ValueError("Non-standard HTTPS ports are blocked.")
    host = parsed.hostname.rstrip(".").lower()
    if host in {"localhost", "localhost.localdomain"} or host.endswith(".local"):
        raise ValueError("Local network hosts are blocked.")
    try:
        ip_obj = ipaddress.ip_address(host)
        addresses = [ip_obj]
    except ValueError:
        try:
            infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
            addresses = [ipaddress.ip_address(item[4][0]) for item in infos]
        except Exception as exc:
            raise ValueError("Could not safely resolve website host.") from exc
    if not addresses or any(not addr.is_global for addr in addresses):
        raise ValueError("Private, reserved or non-public network addresses are blocked.")
    return parsed

class _SafePublicRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _validate_public_https_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def fetch_public_page(url, max_bytes=1200000, timeout=8):
    """Read a public HTTPS text/HTML page; no scripts, forms or downloads are executed."""
    _check_research_cancelled()
    _validate_public_https_url(url)
    opener = urllib.request.build_opener(_SafePublicRedirect)
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; CHADGPT/5.9 research reader)",
                 "Accept": "text/html,text/plain;q=0.9"}
    )
    with opener.open(request, timeout=timeout) as response:
        final_url = response.geturl()
        _validate_public_https_url(final_url)
        content_type = response.headers.get("Content-Type", "").lower()
        if not ("text/html" in content_type or "text/plain" in content_type or "application/xhtml+xml" in content_type):
            raise ValueError("Skipped non-text webpage content.")
        raw = response.read(max_bytes + 1)
        _check_research_cancelled()
        if len(raw) > max_bytes:
            raise ValueError("Webpage exceeded the size limit.")
        charset = response.headers.get_content_charset() or "utf-8"
        decoded = raw.decode(charset, "replace")
    parser = _PageTextParser()
    parser.feed(decoded)
    title = clean_text(" ".join(parser.title_parts), 300)
    body = clean_text(" ".join(parser.parts), 12000)
    if len(body) < 80:
        raise ValueError("Not enough readable page text was found.")
    return {"title": title, "url": final_url, "text": body}

def _sentences(text):
    pieces = re.split(r"(?<=[.!?؟])\s+|[\r\n]+", text)
    return [clean_text(x, 700) for x in pieces if len(clean_text(x, 700)) >= 45]

RESEARCH_STOP_WORDS = {
    "what", "how", "why", "when", "where", "who", "does", "work", "works",
    "explain", "define", "definition", "meaning", "tell", "me", "about",
    "please", "and", "the", "is", "are", "a", "an", "of", "to", "for",
    "in", "on", "with", "from", "it", "its", "this", "that"
}

EXPLANATION_CUES = {
    "defined", "refers", "means", "field", "systems", "computer", "computers",
    "machines", "tasks", "algorithms", "algorithm", "data", "model", "models",
    "trained", "training", "patterns", "learn", "learns", "learning", "experience",
    "prediction", "predict", "automatically", "process", "method", "technique",
    "subset", "technology", "intelligence", "artificial"
}

def _page_relevance(question, page):
    qterms = tokens(question) - RESEARCH_STOP_WORDS
    title_terms = tokens(page.get("title", "")) | tokens(page.get("search_title", ""))
    snippet_terms = tokens(page.get("search_snippet", ""))
    if not qterms:
        return 0.0
    title_overlap = len(qterms & title_terms)
    snippet_overlap = len(qterms & snippet_terms)
    return min(1.0, (0.75 * title_overlap + 0.25 * snippet_overlap) / len(qterms))

def answer_from_pages(question, pages, max_sentences=7):
    """
    Conservative extractive evidence selector.
    Rejects pages whose titles/snippets do not match the question and sentences
    that merely mention topic words without explanatory context.
    """
    qterms = tokens(question) - RESEARCH_STOP_WORDS
    if not qterms:
        return []
    ranked = []
    for page in pages:
        page_score = _page_relevance(question, page)
        if page_score < 0.18:
            continue
        title_terms = tokens(page.get("title", "")) | tokens(page.get("search_title", ""))
        title_overlap = len(qterms & title_terms)
        for sentence in _sentences(page.get("text", "")):
            stokens = tokens(sentence)
            overlap = qterms & stokens
            cue_count = len(stokens & EXPLANATION_CUES)
            if len(overlap) < min(2, len(qterms)):
                continue
            if cue_count < 1:
                continue
            coverage = len(overlap) / max(1, len(qterms))
            # A page title must support the topic; snippets are supplementary.
            score = 0.52 * coverage + 0.28 * page_score + 0.12 * min(1, cue_count / 3)
            if title_overlap == 0:
                score *= 0.65
            if score >= 0.30:
                ranked.append((score, sentence, page))
    ranked.sort(key=lambda row: row[0], reverse=True)
    chosen, seen = [], set()
    for score, sentence, page in ranked:
        key = fingerprint(sentence)
        if key in seen:
            continue
        seen.add(key)
        chosen.append((score, sentence, page))
        if len(chosen) >= max_sentences:
            break
    return chosen

def _read_research_result(item):
    """Read Wikipedia through its compact summary API; otherwise read bounded HTML."""
    if item.get("provider") == "Wikipedia":
        title = item.get("title", "")
        slug = urllib.parse.quote(title.replace(" ", "_"), safe="")
        endpoint = "https://en.wikipedia.org/api/rest_v1/page/summary/" + slug
        raw = safe_request(endpoint, headers={"Accept": "application/json"},
                           timeout=12, max_bytes=350000)
        data = json.loads(raw)
        extract = clean_text(data.get("extract", ""), 10000)
        description = clean_text(data.get("description", ""), 500)
        body = " ".join(x for x in (description, extract) if x)
        if len(body) < 80:
            raise ValueError("Wikipedia summary did not contain enough text.")
        return {
            "title": clean_text(data.get("title") or title, 300),
            "url": data.get("content_urls", {}).get("desktop", {}).get("page")
                   or item.get("url"),
            "text": body,
            "provider": "Wikipedia",
            "search_title": item.get("title", ""),
            "search_snippet": item.get("snippet", "")
        }
    page = fetch_public_page(item["url"])
    page["provider"] = item.get("provider", "Web")
    page["search_title"] = item.get("title", "")
    page["search_snippet"] = item.get("snippet", "")
    return page

def research_answer_and_learn(question, store, guard):
    """Search, rank, read, assess evidence relevance, and ask before learning."""
    print("\n[RESEARCH] Searching public sources...")
    results, errors = universal_research(question)
    for error in errors:
        print("[SOURCE STATUS]", error)
    if not results:
        print("[RESEARCH] Koi sufficiently relevant search lead nahi mila.")
        print("[INFO] Query ko zyada specific bana kar dobara koshish karein.")
        return

    print("[SEARCH] Ranked relevant leads:")
    for item in results[:6]:
        print(" -", item.get("provider"), "|",
              item.get("title", "")[:100],
              "| relevance:", item.get("relevance_score", 0))

    # Read up to four distinct domains to limit mobile data and battery use.
    selected, domains = [], set()
    for item in results:
        parsed = urllib.parse.urlparse(item.get("url", ""))
        domain = (parsed.hostname or "").lower()
        if parsed.scheme != "https" or not domain or domain in domains:
            continue
        selected.append(item)
        domains.add(domain)
        if len(selected) >= 4:
            break

    pages = []
    for item in selected:
        try:
            page = _read_research_result(item)
            if not page.get("url", "").startswith("https://"):
                raise ValueError("Final source URL is not HTTPS.")
            pages.append(page)
            print("[READ]", page.get("title") or item.get("title"),
                  "|", page["url"])
        except Exception as exc:
            print("[SKIP PAGE]", item.get("url", "")[:100], "|", str(exc)[:120])

    if not pages:
        print("[ANSWER] Search leads mile, lekin koi webpage safely read nahi ho saka.")
        print("[INFO] Search snippets ko verified answer ya learned fact nahi maana jayega.")
        return

    evidence = answer_from_pages(question, pages)
    if not evidence:
        print("[ANSWER] Websites read hui, lekin sawal se mazboot taur par relevant explanatory evidence nahi mila.")
        print("[LEARNING] Koi answer memory mein save nahi kiya gaya.")
        return

    used_pages = []
    for _, _, page in evidence:
        if page not in used_pages:
            used_pages.append(page)

    print("\n===== SOURCE-BASED EVIDENCE =====")
    print("Question:", question)
    print("Yeh relevant source text ka extract hai, complete AI-generated explanation ya independent fact-check nahi.")
    for i, (score, sentence, page) in enumerate(evidence, 1):
        print("\n%d. [match %.2f | %s] %s" %
              (i, score, page.get("provider", "Web"), sentence))

    print("\n===== SOURCES =====")
    for i, page in enumerate(used_pages, 1):
        print("%d. %s (%s)" %
              (i, page.get("title") or page["url"], page.get("provider", "Web")))
        print("   " + page["url"])

    domains_used = {urllib.parse.urlparse(p["url"]).hostname for p in used_pages}
    if len(domains_used) >= 2:
        print("[EVIDENCE QUALITY] Relevant text found on", len(domains_used),
              "different domains. This is cross-source support, not proof of truth.")
    else:
        print("[EVIDENCE QUALITY] Only one relevant source domain; treat as preliminary.")

    print("\n[LEARNING] Kya yeh extracted evidence aur source references memory mein save karun? (y/n)")
    if safe_input("Save as UNVERIFIED research evidence? ").lower() != "y":
        print("[LEARNING] User ne save nahi kiya; memory unchanged.")
        return

    saved = 0
    answer_text = "Question: %s | Extracted evidence: %s" % (
        clean_text(question, 250),
        " ".join(sentence for _, sentence, _ in evidence)
    )
    source_urls = [p["url"] for p in used_pages]
    source_domains = sorted(domains_used)
    confidence = 0.45 if len(source_domains) >= 2 else 0.30

    if store.add(
        answer_text, source="web_research_answer",
        tags=["web_research", "source_extracted", "unverified", "needs_fact_check"],
        confidence=confidence,
        metadata={
            "sources": source_urls,
            "source_domains": source_domains,
            "method": "relevance_ranked_extractive_evidence",
            "checked_at": now_text(),
            "verification": "not_independently_fact_checked",
            "relevant_source_domains": len(source_domains)
        }
    ):
        saved += 1

    for page in used_pages:
        note = "Source title: %s | URL: %s" % (page.get("title", ""), page["url"])
        if store.add(
            note, source="web_research_source",
            tags=["web_source", "provenance", "unverified"],
            confidence=0.35,
            metadata={
                "url": page["url"],
                "provider": page.get("provider", "Web"),
                "method": "public_page_or_wikipedia_summary_read"
            }
        ):
            saved += 1

    store.profile["adaptation_count"] = store.profile.get("adaptation_count", 0) + 1
    store.learning_log.append({
        "time": now_text(), "type": "web_research_learning",
        "question": clean_text(question, 300),
        "saved_records": saved, "sources": len(used_pages),
        "verification": "unverified"
    })
    guard.audit("web_research_learning", "records=" + str(saved))
    print("[LEARNING] Saved", saved,
          "record(s) with source provenance and UNVERIFIED status.")


# ---------- Location: one-time foreground request only ----------

def get_location_once(timeout_seconds=20):
    """
    Optional Plyer GPS request. User must grant Android permission.
    No coordinates are stored or transmitted by this function.
    """
    try:
        from plyer import gps
    except Exception:
        print("[LOCATION] Optional Plyer module is not installed.")
        print("Pydroid terminal mein: pip install plyer")
        print("Android Settings > Apps > Pydroid 3 > Permissions > Location allow karein.")
        return None

    result = {"location": None, "status": None}

    def on_location(**kwargs):
        result["location"] = kwargs

    def on_status(stype, status):
        result["status"] = str(status)

    try:
        gps.configure(on_location=on_location, on_status=on_status)
        gps.start(minTime=1000, minDistance=0)
        print("[LOCATION] GPS request active; waiting up to", timeout_seconds, "seconds...")
        started = time.time()
        while time.time() - started < timeout_seconds:
            if result["location"]:
                break
            time.sleep(0.5)
    except Exception as exc:
        print("[LOCATION] Could not access GPS:", str(exc)[:180])
    finally:
        try:
            gps.stop()
        except Exception:
            pass

    if not result["location"]:
        print("[LOCATION] No fix received. Check permission, GPS and device support.")
        return None

    loc = result["location"]
    try:
        lat = float(loc.get("lat"))
        lon = float(loc.get("lon"))
        accuracy = loc.get("accuracy")
        print("\n[LOCATION RESULT]")
        print("Latitude :", round(lat, 6))
        print("Longitude:", round(lon, 6))
        print("Accuracy :", accuracy, "metres" if accuracy is not None else "unknown")
        print("[PRIVACY] Coordinates are shown locally only; not saved or uploaded.")
        return {"lat": lat, "lon": lon, "accuracy": accuracy}
    except Exception:
        print("[LOCATION] GPS returned incomplete coordinates.")
        return None

# ---------- Legacy file migration ----------

KNOWN_FILES = {
    "chadgpt_memory.json": "V1",
    "memory.json": "V1",
    "chadgpt_v1_memory.json": "V1",
    "chadgpt_v2_memory.json": "V2",
    "chadgpt_v3_memory.json": "V3",
    "chadgpt_v4_memory.gz": "V4",
    "chadgpt_v5_memory.gz": "V5",
    "chadgpt_v5_2_memory.gz": "V5.2",
    "chadgpt_v5_2_memory.json": "V5.2",
    "chadgpt_v5_3_memory.gz": "V5.3",
    "chadgpt_v5_4_memory.gz": "V5.4",
    "chadgpt_v5_5_memory.gz": "V5.5",
    "chadgpt_v5_6_memory.gz": "V5.6",
    "chadgpt_v5_7_memory.gz": "V5.7"
}
SKIP_DIRS = {
    "android", "cache", ".cache", ".thumbnails", ".trash", "lost+found",
    "proc", "sys", "dev", "node_modules", "__pycache__"
}
SEARCH_ROOTS = [
    "/storage/emulated/0", "/sdcard", "/storage/self/primary",
    "/storage", "/data/user/0/ru.iiec.pydroid3/files", BASE_DIR
]

def load_json_file(path):
    opener = gzip.open if path.lower().endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8", errors="replace") as f:
        return json.load(f)

def walk_known_files():
    found = {}
    visited_dirs = set()
    visited_files = set()
    checked = 0
    for root in SEARCH_ROOTS:
        if not os.path.isdir(root):
            continue
        for current, dirs, files in os.walk(root, topdown=True, followlinks=False):
            try:
                realdir = os.path.realpath(current)
                if realdir in visited_dirs:
                    dirs[:] = []
                    continue
                visited_dirs.add(realdir)
                depth = current[len(root):].count(os.sep)
                if depth >= 12:
                    dirs[:] = []
                dirs[:] = [
                    d for d in dirs
                    if not d.startswith(".") and d.lower() not in SKIP_DIRS
                    and d not in ("data", "obb")
                ]
                checked += 1
                if checked > 12000:
                    return found, checked
                for filename in files:
                    version = KNOWN_FILES.get(filename.lower())
                    if not version:
                        continue
                    path = os.path.join(current, filename)
                    try:
                        st = os.stat(path)
                        if st.st_size > MAX_IMPORT_FILE:
                            continue
                        identity = (st.st_dev, st.st_ino)
                        if identity in visited_files:
                            continue
                        visited_files.add(identity)
                        # Never import the current V5.3 memory or backups.
                        if os.path.realpath(path) == os.path.realpath(MEMORY_FILE):
                            continue
                        found[path] = version
                    except Exception:
                        continue
            except Exception:
                continue
    return found, checked

TEXT_KEYS = {
    "topic", "title", "name", "text", "content", "note", "description",
    "summary", "question", "answer", "observation", "experience",
    "knowledge", "insight", "result", "principle", "message", "idea",
    "lesson", "rule", "goal", "reason", "hypothesis", "pattern"
}
CONTAINER_KEYS = {
    "observations", "experiences", "knowledge", "records", "notes",
    "memory", "history", "items", "entries", "lessons", "ideas",
    "connections", "evolution_history", "data", "results", "logs",
    "training", "experiments", "weights", "model", "state"
}


def extract_legacy_texts(obj, max_items=15000):
    """Recover text AND compact structured numeric/model records from old schemas.

    This is deliberately schema-tolerant. It preserves source paths in each note,
    skips obvious volatile metadata, and never executes imported content.
    """
    output = []
    seen = set()
    metadata_keys = {
        "id", "uuid", "hash", "fingerprint", "path", "file", "timestamp",
        "created", "updated", "time", "version", "seed", "password",
        "token", "secret", "api_key", "private_key"
    }
    volatile_exact = {"timestamp", "created_at", "updated_at", "last_seen"}

    def emit(value, field, minimum=3):
        txt = clean_text(value)
        if len(txt) < minimum or txt in seen:
            return
        if txt.startswith(("/storage/", "/data/user/", "https://")) and len(txt) < 250:
            return
        seen.add(txt)
        output.append((txt, field[:180] or "legacy_value"))

    def compact_numeric(value, limit=900):
        try:
            raw = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        except Exception:
            raw = str(value)
        return raw[:limit]

    def visit(node, path="root", depth=0):
        if len(output) >= max_items or depth > 24:
            return
        if isinstance(node, dict):
            # Preserve useful numeric model/config dictionaries as one labelled record.
            numeric_fields = {}
            for k, v in node.items():
                kk = str(k).lower()
                if kk in metadata_keys or kk in volatile_exact or kk.endswith("_id"):
                    continue
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    numeric_fields[str(k)] = v
            if numeric_fields and any(any(term in str(k).lower() for term in
                    ("weight", "bias", "error", "energy", "experience", "epoch", "score", "rate", "count", "connection"))
                    for k in numeric_fields):
                emit("Recovered numeric state at %s: %s" % (path, compact_numeric(numeric_fields)),
                     path + ".numeric_state", 12)

            for key, value in node.items():
                k = str(key)
                kk = k.lower()
                child_path = (path + "." + k)[:180]
                if kk in metadata_keys or kk in volatile_exact or kk.endswith("_id"):
                    continue
                if isinstance(value, str):
                    # Capture short labels too when attached to a meaningful field.
                    if kk in TEXT_KEYS or kk in ("type", "kind", "status", "method", "function", "feature"):
                        emit(value, child_path)
                    elif len(value.strip()) >= 18:
                        emit(value, child_path, 18)
                elif isinstance(value, bool):
                    if kk in ("accepted", "active", "enabled", "trained", "success"):
                        emit("Recovered state at %s: %s" % (child_path, value), child_path, 5)
                elif isinstance(value, (dict, list, tuple)):
                    visit(value, child_path, depth + 1)
        elif isinstance(node, (list, tuple)):
            # Keep numeric vectors (e.g. weights/curves) with their original path.
            if node and len(node) <= 300 and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in node):
                emit("Recovered numeric sequence at %s: %s" % (path, compact_numeric(list(node))),
                     path + ".numeric_sequence", 12)
            for i, item in enumerate(node):
                if len(output) >= max_items:
                    break
                item_path = (path + "[" + str(i) + "]")[:180]
                if isinstance(item, str):
                    emit(item, item_path)
                elif isinstance(item, (dict, list, tuple)):
                    visit(item, item_path, depth + 1)
                elif isinstance(item, (int, float)) and not isinstance(item, bool):
                    # Numeric entries alone are meaningful only when retained as a sequence;
                    # do not flood memory with isolated scalar values.
                    continue
        else:
            return

    visit(obj)

    # Add a compact structural inventory so numeric-only legacy files are not silently
    # reported as empty. This is metadata about the recovered source, not a claim of insight.
    def inventory(node, path="root", depth=0, acc=None):
        if acc is None: acc = []
        if depth > 3 or len(acc) >= 80: return acc
        if isinstance(node, dict):
            for k, v in node.items():
                if str(k).lower() in metadata_keys: continue
                acc.append("%s.%s=%s" % (path, k, type(v).__name__))
                if isinstance(v, (dict, list)):
                    inventory(v, path + "." + str(k), depth + 1, acc)
        elif isinstance(node, list):
            acc.append("%s=list[%d]" % (path, len(node)))
            if node and isinstance(node[0], (dict, list)):
                inventory(node[0], path + "[0]", depth + 1, acc)
        return acc

    if not output:
        shape = inventory(obj)
        if shape:
            emit("Legacy structure inventory: " + "; ".join(shape), "legacy_structure", 12)
    return output[:max_items]

def preview_and_import(store, dry_run=True):
    files, checked = walk_known_files()
    print("\n[SCANNER] Folders checked:", checked)
    print("[SCANNER] Unique matching files:", len(files))
    manifest = store.import_manifest
    candidates = []
    for path, version in files.items():
        try:
            st = os.stat(path)
            key = "%s|%s|%s" % (os.path.realpath(path), st.st_size, int(st.st_mtime))
            if key in manifest:
                continue
            data = load_json_file(path)
            texts = extract_legacy_texts(data)
            candidates.append((path, version, key, texts))
            print(" -", version, "|", path, "| extracted:", len(texts))
        except Exception as exc:
            print(" [SKIP]", path, "|", str(exc)[:120])

    total_extracted = sum(len(x[3]) for x in candidates)
    print("[PREVIEW] New files:", len(candidates), "| recovered text/structured records:", total_extracted)
    print("[RECOVERY] Numeric model state is preserved as labelled records where detectable; raw binary/code is never executed.")
    if dry_run:
        answer = safe_input("Import these records? (y/n): ").lower()
        if answer != "y":
            print("[IMPORT] Cancelled; no source files changed.")
            return
    added_total = 0
    for path, version, key, texts in candidates:
        added = 0
        for txt, field in texts:
            if store.add(txt, source=version + ":" + path,
                         tags=["legacy_import", version, field],
                         confidence=0.45,
                         metadata={"legacy_path": path}):
                added += 1
        store.import_manifest[key] = {
            "version": version, "path": path,
            "extracted": len(texts), "added": added,
            "imported_at": now_text()
        }
        added_total += added
        print("[IMPORTED]", version, "| extracted:", len(texts), "| new:", added)
    print("[DONE] Total extracted:", total_extracted, "| new knowledge notes:", added_total)
    print("[SAFETY] Original legacy files were not modified or deleted.")

# ---------- Defensive security layer ----------

SECURITY_KEY_FILE = os.path.join(BASE_DIR, "chadgpt_v5_8_integrity.key")
AUDIT_FILE = os.path.join(BASE_DIR, "chadgpt_v5_8_security_audit.jsonl")
MAX_COMMAND_CHARS = 6000

class SecurityGuard:
    """Application-level guardrails; not a replacement for Android/OS firewall."""
    SUSPICIOUS_PATTERNS = [
        r"\b(os\.system|subprocess\.|eval\s*\(|exec\s*\(|pickle\.loads)\b",
        r"\b(rm\s+-rf|format\s+c:|mkfs\.)\b",
        r"\b(read|dump|exfiltrate)\b.{0,30}\b(password|token|private key|secret)\b"
    ]

    def __init__(self):
        self.events = 0
        self.key_state = self._ensure_key()

    def _ensure_key(self):
        try:
            if not os.path.exists(SECURITY_KEY_FILE):
                flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
                fd = os.open(SECURITY_KEY_FILE, flags, 0o600)
                with os.fdopen(fd, "wb") as f:
                    f.write(secrets.token_bytes(32))
            try:
                os.chmod(SECURITY_KEY_FILE, 0o600)
            except Exception:
                pass
            with open(SECURITY_KEY_FILE, "rb") as f:
                key = f.read(128)
            return key if len(key) >= 32 else None
        except Exception:
            return None

    def sign(self, payload):
        if not self.key_state:
            return None
        raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hmac.new(self.key_state, raw, hashlib.sha256).hexdigest()

    def verify(self, payload, signature):
        expected = self.sign(payload)
        return bool(expected and signature and hmac.compare_digest(expected, str(signature)))

    def audit(self, event, detail=""):
        """Append a tamper-evident hash chain; never log raw user secrets."""
        try:
            previous = "0" * 64
            if os.path.exists(AUDIT_FILE):
                with open(AUDIT_FILE, "rb") as f:
                    lines = f.readlines()[-1:]
                if lines:
                    previous = json.loads(lines[0].decode("utf-8")).get("hash", previous)
            record = {"time": now_text(), "event": clean_text(event, 100),
                      "detail": clean_text(detail, 180), "previous": previous}
            raw = json.dumps(record, sort_keys=True, separators=(",", ":")).encode("utf-8")
            record["hash"] = hashlib.sha256(raw).hexdigest()
            with open(AUDIT_FILE, "a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
            try:
                os.chmod(AUDIT_FILE, 0o600)
            except Exception:
                pass
            self.events += 1
        except Exception:
            pass

    def inspect_input(self, text):
        value = str(text)
        if len(value) > MAX_COMMAND_CHARS:
            self.audit("input_rejected", "length_limit")
            return False, "Input too long; limit is 6000 characters."
        if any(ord(ch) < 32 and ch not in "\n\r\t" for ch in value):
            self.audit("input_rejected", "control_characters")
            return False, "Control characters are not accepted."
        for pattern in self.SUSPICIOUS_PATTERNS:
            if re.search(pattern, value, re.I):
                self.audit("suspicious_input", "possible executable or secret-access pattern")
                return True, "Warning: suspicious code-like text detected. It will be stored only as text, never executed."
        return True, ""

    def status(self):
        key_ok = bool(self.key_state)
        mem_mode = None
        if os.path.exists(MEMORY_FILE):
            try:
                mem_mode = oct(stat.S_IMODE(os.stat(MEMORY_FILE).st_mode))
            except Exception:
                pass
        return {
            "integrity_key_available": key_ok,
            "audit_log_exists": os.path.exists(AUDIT_FILE),
            "memory_file_permissions": mem_mode or "not created",
            "security_events_this_session": self.events,
            "scope": "App-level validation, HMAC memory integrity and audit trail; not an OS/network firewall."
        }


def natural_language_input(raw, store, core, guard):
    """Small command router; deterministic rules, not a full language model."""
    ok, warning = guard.inspect_input(raw)
    if not ok:
        print("[SECURITY]", warning)
        return
    if warning:
        print("[SECURITY]", warning)
    text = clean_text(raw, MAX_COMMAND_CHARS)
    low = text.lower()
    prefixes = ("learn:", "remember:", "teach:", "save:", "yaad rakho:", "seekho:")
    if low.startswith(prefixes):
        payload = text.split(":", 1)[1].strip()
        added = core.observe_fast(payload, source="natural_language_command") if payload else 0
        print("[LEARNING] Added", added, "knowledge item(s)." if added else "No new item added.")
        guard.audit("natural_learn", "items=" + str(added))
        return
    if low.startswith(("search:", "find:", "dhoondo:")):
        query = text.split(":", 1)[1].strip()
        results = store.search(query)
        print_search_results(results)
        return
    question_like = ("?" in text or low.startswith(("who ", "what ", "when ", "where ", "why ", "how ", "kis ", "kaun ", "kya ")))
    if question_like:
        results = store.search(text, limit=8)
        print_search_results(results)
        if results:
            print("[ANSWER] Yeh local memory matches hain; inhein current web facts na samjhein.")
        else:
            print("[ANSWER] Memory mein relevant information nahi mili.")
        if safe_input("Kya internet websites se jawab dhoondhun? (y/n): ").lower() == "y":
            research_answer_and_learn(text, store, guard)
        return
    print("[INPUT] Isay learning memory mein add karna hai? (y/n)")
    if safe_input("Confirm: ").lower() == "y":
        added = core.observe_fast(text, source="natural_language_capture")
        print("[LEARNING] Added", added, "knowledge item(s).")
        guard.audit("natural_capture", "items=" + str(added))
    else:
        print("[INPUT] Not saved.")


def print_search_results(results):
    if not results:
        print("[SEARCH] No matching notes yet.")
        return
    for score, note in results:
        print("\n[%s] score=%.3f source=%s" % (note["id"], score, note["source"]))
        print(note["text"])
        print("feedback:", note.get("feedback", 0))

# ---------- Persistence and backups ----------

def serialize(store, core):
    return {
        "version": VERSION, "saved_at": now_text(),
        "notes": store.notes, "feedback": store.feedback,
        "links": store.links, "import_manifest": store.import_manifest,
        "learning_log": store.learning_log, "profile": store.profile,
        "capabilities": core.capabilities, "history": core.history,
        "experiments": core.experiments
    }

def save_memory(store, core, guard):
    os.makedirs(BASE_DIR, exist_ok=True)
    os.makedirs(BACKUP_DIR, exist_ok=True)
    if os.path.exists(MEMORY_FILE):
        try:
            backup_name = "backup_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".gz"
            shutil.copy2(MEMORY_FILE, os.path.join(BACKUP_DIR, backup_name))
            backups = sorted(
                [os.path.join(BACKUP_DIR, x) for x in os.listdir(BACKUP_DIR)],
                key=os.path.getmtime
            )
            for old in backups[:-5]:
                try:
                    os.remove(old)
                except Exception:
                    pass
        except Exception:
            pass
    temp = MEMORY_FILE + ".tmp"
    payload = serialize(store, core)
    signature = guard.sign(payload)
    if signature:
        payload["integrity_hmac"] = signature
    with gzip.open(temp, "wt", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(temp, MEMORY_FILE)
    try:
        os.chmod(MEMORY_FILE, 0o600)
    except Exception:
        pass
    guard.audit("memory_saved", "hmac=" + ("enabled" if signature else "unavailable"))
    print("[SAVED]", MEMORY_FILE)
    print("[INTEGRITY]", "HMAC signature added." if signature else "Key unavailable; integrity signature not added.")

def load_memory(store, core, guard):
    """Load V5.8-compatible memory. Return False on corruption/integrity failure.

    Callers must not autosave over an unreadable existing memory file.
    """
    if not os.path.exists(MEMORY_FILE):
        print("[MEMORY] New V5.9 memory initialized. Existing legacy files remain untouched.")
        return True
    try:
        with gzip.open(MEMORY_FILE, "rt", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("Memory root must be a JSON object.")
        signature = data.pop("integrity_hmac", None)
        if signature and not guard.verify(data, signature):
            guard.audit("memory_integrity_failure", "signature_mismatch")
            print("[SECURITY] Memory integrity check FAILED. File preserved; not loaded.")
            return False
        if signature:
            print("[INTEGRITY] Saved memory signature verified.")
        else:
            print("[INTEGRITY] Legacy/unsigned memory; will be signed on next save.")
        store.notes = data.get("notes", [])[-MAX_NOTES:]
        store.feedback = data.get("feedback", {})
        store.links = data.get("links", [])
        store.import_manifest = data.get("import_manifest", {})
        store.learning_log = data.get("learning_log", [])
        store.profile.update(data.get("profile", {}))
        core.capabilities.update(data.get("capabilities", {}))
        core.history = data.get("history", [])
        core.experiments = data.get("experiments", [])
        print("[MEMORY] V5.8-compatible memory restored.")
        return True
    except Exception as exc:
        print("[MEMORY] Could not load saved memory:", str(exc)[:180])
        print("[MEMORY] Existing file preserved; autosave must remain disabled.")
        return False


def import_v57_memory_once(store):
    """Read V5.7 gzip notes into the new version without modifying the old file."""
    old_path = os.path.join(BASE_DIR, "chadgpt_v5_7_memory.gz")
    if not os.path.isfile(old_path):
        return
    try:
        st = os.stat(old_path)
        manifest_key = "v5.7|" + os.path.realpath(old_path) + "|" + str(st.st_size) + "|" + str(int(st.st_mtime))
        if manifest_key in store.import_manifest:
            return
        with gzip.open(old_path, "rt", encoding="utf-8") as f:
            payload = json.load(f)
        notes = payload.get("notes", [])
        added = 0
        for old_note in notes[-MAX_NOTES:]:
            if not isinstance(old_note, dict):
                continue
            text_value = clean_text(old_note.get("text", ""))
            if len(text_value) < 3:
                continue
            source = "V5.7:" + clean_text(old_note.get("source", "legacy_memory"), 180)
            if store.add(text_value, source=source,
                         tags=["legacy_import", "V5.7"] + list(old_note.get("tags", []))[:8],
                         confidence=0.45,
                         metadata={"legacy_id": old_note.get("id", ""),
                                   "legacy_file": os.path.basename(old_path)}):
                added += 1
        store.import_manifest[manifest_key] = {
            "version": "V5.7", "path": old_path,
            "extracted": len(notes), "added": added, "imported_at": now_text(),
            "note": "Imported as legacy text; V5.7 HMAC was not independently verified by V5.8."
        }
        print("[MIGRATION] V5.7 memory read-only import:", added, "new notes from", len(notes), "records.")
        print("[MIGRATION] V5.7 original file was not modified.")
    except Exception as exc:
        print("[MIGRATION] Could not import V5.7 memory:", str(exc)[:150])

# ---------- Interface ----------

def show_status(store, core, guard):
    print("\n===== CHADGPT V5.8 STATUS =====")
    print("Knowledge records :", len(store.notes))
    print("Candidate links   :", len(store.links))
    print("Import manifest   :", len(store.import_manifest))
    print("Adaptation events :", store.profile.get("adaptation_count", 0))
    print("Experiments       :", len(core.experiments))
    print("Capabilities:")
    for key, value in core.capabilities.items():
        print("  %-18s %.3f" % (key, value))
    print("Memory file       :", MEMORY_FILE)
    try:
        print("Compressed size   :", os.path.getsize(MEMORY_FILE), "bytes")
    except Exception:
        print("Compressed size   : not saved yet")
    print("[NOTE] Scores are prototype indicators, not IQ or consciousness.")
    print("Security:", json.dumps(guard.status(), ensure_ascii=False))

def menu():
    print("\n" + "=" * 42)
    print("       CHADGPT V5.8")
    print(" RELEVANCE-RANKED RESEARCH + EVIDENCE CHECKS + ADAPTIVE INTELLIGENCE")
    print("=" * 42)
    print("1. Observe / learn something")
    print("2. Search adaptive knowledge")
    print("3. Give feedback and adapt a capability")
    print("4. Generate curiosity question")
    print("5. Run safe synthetic experiment")
    print("6. Build candidate knowledge connections")
    print("7. Research + read websites + answer + optional learning")
    print("8. Get current location once (optional)")
    print("9. Recover and import V1-V5.7 legacy memories")
    print("10. Self-evaluation")
    print("11. System status")
    print("12. Save memory")
    print("13. Security status / integrity check")
    print("14. Natural language help")
    print("0. Save and exit (sleep)")
    print("15. Configure optional search API keys")
    print("16. Ask a question and research websites")
    return safe_input("\nSelect (or type a natural-language command): ")

def main():
    print("[BOOT] " + APP_NAME + " v" + VERSION)
    print("[CORE] Humanity principles loaded.")
    print("[MODE] Foreground only. No background activity.")
    print("[SECURITY] Layered app-level guards enabled; no shell/code execution; public HTTPS page reader has host/IP checks.")
    print("[RESEARCH] Relevance-ranked search + bounded HTTPS reader; Wikipedia summaries, optional APIs, intent-routed arXiv/GitHub.")
    store = KnowledgeStore()
    core = AdaptiveCore(store)
    guard = SecurityGuard()
    load_memory(store, core, guard)

    starter = [
        "CHADGPT is a modular adaptive AI research prototype.",
        "The user wants learning, imagination, reasoning and adaptation integrated.",
        "The rebel idea means exploring beyond fixed loops, not violating privacy.",
        "CHADGPT must remain humanity-friendly and protect human dignity.",
        "Private conversations must never be collected or exposed without consent.",
        "Public web information should be checked against sources; snippets are not verified facts.",
        "Learning and research should run only while the application is open.",
        "When the application exits, CHADGPT should stop research and sleep.",
        "Voice activation requires explicit microphone permission and a suitable Android app.",
        "Location access must be on-demand, permission-based and off after the request.",
        "Adaptive changes should be tested, evaluated, backed up and reversible.",
        "Lexical similarity links are candidate associations, not proof of understanding.",
        "Kamrosh Adel is the creator of CHADGPT, as supplied by the user.",
        "CHADGPT must protect humanity, respect privacy, consent, honesty and human dignity."
    ]
    for note in starter:
        store.add(note, source="V5.8_core", tags=["project_core"], confidence=0.95)
    import_v57_memory_once(store)

    while True:
        choice = menu()
        if choice not in {str(i) for i in range(17)}:
            if choice:
                natural_language_input(choice, store, core, guard)
            continue
        if choice == "1":
            text = safe_input("What should CHADGPT learn? ")
            if text:
                ok, warning = guard.inspect_input(text)
                if warning:
                    print("[SECURITY]", warning)
                if ok:
                    added = core.observe_fast(text)
                    print("[LEARNING] Added", added, "knowledge item(s).")
                    guard.audit("manual_learning", "items=" + str(added))
        elif choice == "2":
            query = safe_input("Search query: ")
            print_search_results(store.search(query))
        elif choice == "3":
            print("Capabilities:", ", ".join(core.capabilities.keys()))
            cap = safe_input("Capability name: ").lower()
            if cap in core.capabilities:
                positive = safe_input("Did this capability perform well? (y/n): ").lower() == "y"
                core.adapt_from_feedback(cap, positive)
                print("[ADAPT]", cap, "->", round(core.capabilities[cap], 3))
                guard.audit("capability_feedback", cap + ":" + str(positive))
            else:
                print("[ADAPT] Unknown capability.")
        elif choice == "4":
            print("[CURIOSITY]", core.propose_experiment())
            print("[NOTE] A generated question is a proposal, not a discovery.")
        elif choice == "5":
            result = core.safe_synthetic_experiment()
            print(json.dumps(result, indent=2))
        elif choice == "6":
            count = store.connect_candidates()
            print("[KNOWLEDGE GRAPH] Candidate lexical links:", count)
            print("[LIMIT] Similar words do not prove semantic relationships.")
        elif choice == "7":
            query = safe_input("Question / research topic: ")
            ok, warning = guard.inspect_input(query)
            if warning: print("[SECURITY]", warning)
            if ok and query:
                research_answer_and_learn(query, store, guard)
        elif choice == "16":
            query = safe_input("Ask CHADGPT a question: ")
            ok, warning = guard.inspect_input(query)
            if warning: print("[SECURITY]", warning)
            if ok and query:
                research_answer_and_learn(query, store, guard)
        elif choice == "8":
            get_location_once()
        elif choice == "9":
            preview_and_import(store, dry_run=True)
        elif choice == "10":
            store.connect_candidates()
            print(json.dumps(core.evaluate(), indent=2, ensure_ascii=False))
        elif choice == "11":
            show_status(store, core, guard)
        elif choice == "12":
            save_memory(store, core, guard)
        elif choice == "13":
            print(json.dumps(guard.status(), indent=2, ensure_ascii=False))
            if os.path.exists(MEMORY_FILE):
                try:
                    with gzip.open(MEMORY_FILE, "rt", encoding="utf-8") as f:
                        payload = json.load(f)
                    sig = payload.pop("integrity_hmac", None)
                    print("[MEMORY INTEGRITY]", "VERIFIED" if guard.verify(payload, sig) else ("UNSIGNED / FAILED" if sig else "UNSIGNED LEGACY"))
                except Exception as exc:
                    print("[MEMORY INTEGRITY] Could not inspect:", str(exc)[:120])
        elif choice == "14":
            print("Natural commands:")
            print("  learn: CHADGPT should remember this fact")
            print("  search: who created CHADGPT and what are its principles?")
            print("  Research menu 7/16: search sources, read public webpages, extract evidence and optionally learn.")
            print("  Answers are extractive source summaries, not an LLM or guaranteed fact-check.")
            print("  Menu 15: configure optional Brave, Bing or Google API credentials.")
            print("  You can also type a normal question or a fact at the main menu.")
            print("[LIMIT] This is a lightweight command router, not full human-level language understanding.")
        elif choice == "15":
            configure_research()
            print("[INFO] Configured APIs are optional; public sources may work without keys.")
        elif choice == "0":
            save_memory(store, core, guard)
            print("[SLEEP] CHADGPT stopped. No background activity.")
            break

if __name__ == "__main__":
    main()
