# -*- coding: utf-8 -*-
"""
CHADGPT Android application shell.
Stable package identity: org.chadgpt.mobile
Future releases should update this same app package, increasing versionCode.
"""
import os
import sys
import threading
import importlib.util
from pathlib import Path
from self_repair import SelfRepairEngine

from kivy.app import App
from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.utils import platform


APP_VERSION = "5.8.0"
PACKAGE_ID = "org.chadgpt.mobile"


def make_label(text, size=sp(14), color=(0.90, 0.94, 1, 1), height=None, bold=False):
    w = Label(
        text=text, font_size=size, color=color, bold=bold,
        halign="left", valign="middle",
        size_hint_y=None if height else 1,
        height=height if height else 0
    )
    w.bind(width=lambda inst, value: setattr(inst, "text_size", (value, None)))
    if height is None:
        w.size_hint_y = None
        w.bind(texture_size=lambda inst, value: setattr(inst, "height", max(dp(26), value[1] + dp(8))))
    return w


class ChadGPTMobile(App):
    title = "CHADGPT"

    def build(self):
        self.data_dir = Path(self.user_data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        os.environ["CHADGPT_DATA_DIR"] = str(self.data_dir)
        self.repair = SelfRepairEngine(
            data_dir=self.data_dir / "diagnostics"
        )

        # Keep the active engine in app-private writable storage.
        bundled_engine = Path(__file__).with_name("engine_v5_8.py")
        engine_dir = self.data_dir / "engine"
        engine_dir.mkdir(parents=True, exist_ok=True)
        active_engine = engine_dir / "current_engine.py"
        if not active_engine.exists():
            shutil_copy(bundled_engine, active_engine)

        self.engine_path = active_engine
        self.engine = self.load_engine(active_engine)
        self.store = self.engine.KnowledgeStore()
        self.core = self.engine.AdaptiveCore(self.store)
        self.guard = self.engine.SecurityGuard()
        self.engine.load_memory(self.store, self.core, self.guard)

        starter = [
            "CHADGPT is a modular adaptive AI research prototype.",
            "Human life, dignity and wellbeing come first.",
            "Protect privacy, consent and authorized access.",
            "Be honest about abilities, uncertainty, errors and limitations.",
            "Learning and research run only while the application is open.",
            "When the application exits, CHADGPT stops research and sleeps.",
            "Public web information must retain source references and uncertainty labels.",
            "Kamrosh Adel is the creator of CHADGPT, as supplied by the user."
        ]
        for item in starter:
            self.store.add(item, source="CHADGPT_app_core", tags=["project_core"], confidence=0.95)

        self.last_question = ""
        self.last_evidence = []
        self.last_pages = []
        self.busy = False
        self.is_foreground = True

        self.root_box = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(12))
        self.root_box.canvas.before.clear()
        from kivy.graphics import Color, Rectangle
        with self.root_box.canvas.before:
            Color(0.035, 0.055, 0.09, 1)
            self.bg_rect = Rectangle(pos=self.root_box.pos, size=self.root_box.size)
        self.root_box.bind(pos=self._update_bg, size=self._update_bg)

        header = BoxLayout(size_hint_y=None, height=dp(58), spacing=dp(8))
        brand = BoxLayout(orientation="vertical")
        brand.add_widget(Label(text="[b]CHADGPT[/b]", markup=True, font_size=sp(23),
                               color=(0.55, 0.82, 1, 1), halign="left"))
        brand.add_widget(Label(text="Adaptive research companion  •  v" + APP_VERSION,
                               font_size=sp(11), color=(0.65, 0.73, 0.84, 1), halign="left"))
        header.add_widget(brand)
        self.status_badge = Label(text="● READY", color=(0.35, 0.9, 0.65, 1),
                                  size_hint_x=None, width=dp(90), font_size=sp(12))
        header.add_widget(self.status_badge)
        self.root_box.add_widget(header)

        self.output_scroll = ScrollView()
        self.output = Label(
            text=("Welcome! Main CHADGPT hoon.\n"
                  "Research, learning aur memory yahin se use karein.\n\n"
                  "Note: web answers source-based extracts hain; guaranteed facts ya human-level reasoning nahi."),
            markup=False, color=(0.90, 0.94, 1, 1), font_size=sp(14),
            halign="left", valign="top", size_hint_y=None
        )
        self.output.bind(width=lambda inst, value: setattr(inst, "text_size", (value - dp(12), None)))
        self.output.bind(texture_size=lambda inst, value: setattr(inst, "height", value[1] + dp(24)))
        self.output_scroll.add_widget(self.output)
        self.root_box.add_widget(self.output_scroll)

        self.question = TextInput(
            hint_text="Apna sawal likhein…", multiline=True, size_hint_y=None,
            height=dp(88), font_size=sp(15), padding=[dp(10), dp(10)],
            background_color=(0.10, 0.15, 0.23, 1),
            foreground_color=(1, 1, 1, 1), hint_text_color=(0.6, 0.68, 0.78, 1),
            cursor_color=(0.5, 0.8, 1, 1)
        )
        self.root_box.add_widget(self.question)

        send_row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        self.research_btn = self.make_button("Research", (0.12, 0.42, 0.72, 1))
        self.research_btn.bind(on_release=self.start_research)
        send_row.add_widget(self.research_btn)
        learn_btn = self.make_button("Learn", (0.12, 0.48, 0.38, 1))
        learn_btn.bind(on_release=self.learn_text)
        send_row.add_widget(learn_btn)
        self.root_box.add_widget(send_row)

        nav = GridLayout(cols=4, size_hint_y=None, height=dp(48), spacing=dp(6))
        for label, callback in [
            ("Memory", self.search_memory), ("Status", self.show_status),
            ("Save", self.save_now), ("Updates", self.update_info)
        ]:
            b = self.make_button(label, (0.16, 0.22, 0.32, 1))
            b.bind(on_release=callback)
            nav.add_widget(b)
        self.root_box.add_widget(nav)

        footer = BoxLayout(size_hint_y=None, height=dp(34))
        footer.add_widget(Label(
            text="Foreground only  •  Privacy first  •  Humanity Core",
            font_size=sp(10), color=(0.58, 0.68, 0.8, 1)
        ))
        self.root_box.add_widget(footer)
        Clock.schedule_once(self.start_self_diagnostics, 1)
        return self.root_box

    def _update_bg(self, *_):
        self.bg_rect.pos = self.root_box.pos
        self.bg_rect.size = self.root_box.size

    def make_button(self, text, color):
        return Button(text=text, background_normal="", background_down="",
                      background_color=color, color=(1, 1, 1, 1),
                      font_size=sp(13), bold=True)

    def load_engine(self, path):
        spec = importlib.util.spec_from_file_location("chadgpt_active_engine", str(path))
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        required = [
            "VERSION", "KnowledgeStore", "AdaptiveCore", "SecurityGuard",
            "load_memory", "save_memory", "universal_research",
            "_read_research_result", "answer_from_pages"
        ]
        missing = [name for name in required if not hasattr(module, name)]
        if missing:
            raise RuntimeError("Engine update is missing compatible interfaces: " + ", ".join(missing))
        return module

    def set_output(self, text):
        self.output.text = str(text)
        self.output_scroll.scroll_y = 0

    def set_busy(self, value):
        self.busy = value
        self.research_btn.disabled = value
        self.status_badge.text = "● RESEARCHING" if value else "● READY"
        self.status_badge.color = (1, 0.72, 0.25, 1) if value else (0.35, 0.9, 0.65, 1)

    def start_research(self, *_):
        question = self.question.text.strip()
        if not question:
            self.set_output("Pehle apna sawal likhein.")
            return
        if self.busy:
            return
        ok, warning = self.guard.inspect_input(question)
        if warning:
            self.set_output("[SECURITY]\n" + warning)
        if not ok:
            return
        self.last_question = question
        self.last_evidence = []
        self.last_pages = []
        self.set_busy(True)
        self.set_output("Public sources search ho rahe hain…\n"
                        "Research sirf app khuli hone par chalegi.")
        threading.Thread(target=self._research_worker, args=(question,), daemon=True).start()

    def _research_worker(self, question):
        lines = ["QUESTION: " + question, "", "[RESEARCH] Searching public sources…"]
        try:
            results, errors = self.engine.universal_research(question)
            if not self.is_foreground:
                Clock.schedule_once(lambda dt: self._research_done("[SLEEP] App background mein chali gayi; current research stage rok di gayi.", [], []), 0)
                return
            for err in errors:
                lines.append("[SOURCE STATUS] " + str(err))
            if not results:
                lines.append("\nKoi sufficiently relevant search lead nahi mila.")
                Clock.schedule_once(lambda dt: self._research_done("\n".join(lines), [], []), 0)
                return

            lines.append("\nRANKED SEARCH LEADS:")
            for item in results[:6]:
                lines.append("- %s | %s | relevance %s" % (
                    item.get("provider"), item.get("title"),
                    item.get("relevance_score", 0)
                ))

            selected, domains = [], set()
            for item in results:
                from urllib.parse import urlparse
                domain = (urlparse(item.get("url", "")).hostname or "").lower()
                if not domain or domain in domains:
                    continue
                selected.append(item)
                domains.add(domain)
                if len(selected) >= 4:
                    break

            pages = []
            for item in selected:
                if not self.is_foreground:
                    lines.append("[SLEEP] App background mein gayi; mazeed pages read nahi kiye.")
                    break
                try:
                    page = self.engine._read_research_result(item)
                    if page.get("url", "").startswith("https://"):
                        pages.append(page)
                        lines.append("[READ] %s | %s" % (page.get("title"), page.get("url")))
                except Exception as exc:
                    lines.append("[SKIP] %s | %s" % (item.get("title"), str(exc)[:120]))

            evidence = self.engine.answer_from_pages(question, pages)
            if not evidence:
                lines.append("\n[ANSWER] Pages read hui, lekin sawal ke liye strong explanatory evidence nahi mila.")
                lines.append("[LEARNING] Koi evidence save nahi kiya gaya.")
            else:
                lines.append("\nSOURCE-BASED EVIDENCE (extracts, not a complete AI-generated answer):")
                for i, (score, sentence, page) in enumerate(evidence, 1):
                    lines.append("%d. [match %.2f | %s] %s" % (
                        i, score, page.get("provider", "Web"), sentence
                    ))
                used = []
                for _, _, page in evidence:
                    if page not in used:
                        used.append(page)
                lines.append("\nSOURCES:")
                for i, page in enumerate(used, 1):
                    lines.append("%d. %s\n   %s" % (i, page.get("title"), page.get("url")))
                domains_used = {__import__("urllib.parse", fromlist=["urlparse"]).urlparse(p["url"]).hostname for p in used}
                lines.append("\n[EVIDENCE QUALITY] %d relevant source domain(s); preliminary evidence, not proof." % len(domains_used))
                lines.append("\nIf you want to store this as UNVERIFIED evidence, press 'Save evidence' below.")
            Clock.schedule_once(lambda dt: self._research_done("\n".join(lines), evidence, pages), 0)
        except Exception as exc:
            lines.append("[ERROR] " + str(exc)[:250])
            Clock.schedule_once(lambda dt: self._research_done("\n".join(lines), [], []), 0)

    def _research_done(self, text, evidence, pages):
        self.last_evidence = evidence
        self.last_pages = pages
        self.set_output(text)
        self.set_busy(False)
        if evidence:
            self.show_save_evidence_popup()

    def show_save_evidence_popup(self):
        box = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(12))
        box.add_widget(Label(text="Kya extracted evidence aur source references ko UNVERIFIED status ke saath memory mein save karna hai?",
                             color=(0.1, 0.1, 0.1, 1)))
        row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        popup = Popup(title="Learning permission", content=box, size_hint=(0.88, 0.34))
        yes = Button(text="Save evidence")
        no = Button(text="Not now")
        yes.bind(on_release=lambda *_: (self.save_evidence(), popup.dismiss()))
        no.bind(on_release=popup.dismiss)
        row.add_widget(yes)
        row.add_widget(no)
        box.add_widget(row)
        popup.open()

    def save_evidence(self):
        if not self.last_evidence:
            return
        used = []
        for _, _, page in self.last_evidence:
            if page not in used:
                used.append(page)
        answer = "Question: %s | Extracted evidence: %s" % (
            self.last_question,
            " ".join(sentence for _, sentence, _ in self.last_evidence)
        )
        domains = sorted({__import__("urllib.parse", fromlist=["urlparse"]).urlparse(p["url"]).hostname for p in used})
        metadata = {
            "status": "UNVERIFIED",
            "source_urls": [p["url"] for p in used],
            "source_domains": domains,
            "method": "extractive sentence matching",
            "saved_by_explicit_user_consent": True
        }
        added = self.store.add(
            answer, source="web_research_answer",
            tags=["web_research", "source_extracted", "unverified", "needs_fact_check"],
            confidence=0.30 if len(domains) < 2 else 0.45,
            metadata=metadata
        )
        source_record = "Research sources for: %s | %s" % (
            self.last_question, " ; ".join(metadata["source_urls"])
        )
        added_source = self.store.add(
            source_record, source="web_research_sources",
            tags=["source_provenance", "unverified"],
            confidence=0.35, metadata=metadata
        )
        self.save_now()
        self.set_output(self.output.text + "\n\n[LEARNING] Saved %d new record(s) as UNVERIFIED." % (int(added) + int(added_source)))

    def learn_text(self, *_):
        text = self.question.text.strip()
        if not text:
            self.set_output("Learn karne ke liye pehle text likhein.")
            return
        ok, warning = self.guard.inspect_input(text)
        if warning:
            self.set_output("[SECURITY]\n" + warning)
        if not ok:
            return
        count = self.core.observe_fast(text)
        self.save_now()
        self.set_output("[LEARNING] %d record(s) added to local knowledge memory." % count)

    def search_memory(self, *_):
        query = self.question.text.strip()
        if not query:
            self.set_output("Memory search ke liye sawal ya keywords likhein.")
            return
        results = self.store.search(query, limit=8)
        if not results:
            self.set_output("Local memory mein matching notes nahi mile.")
            return
        lines = ["LOCAL MEMORY MATCHES (not current web facts):"]
        for score, note in results:
            lines.append("\n[%s] score %.3f | %s" % (note.get("id"), score, note.get("source")))
            lines.append(note.get("text", ""))
            if note.get("tags"):
                lines.append("Tags: " + ", ".join(note["tags"]))
        self.set_output("\n".join(lines))

    def start_self_diagnostics(self, *_):
        """Run diagnostics away from the Kivy UI thread."""
        self.diagnostics_state = "RUNNING"

        def worker():
            state = "READY"
            try:
                self.repair.run_diagnostics()
            except Exception as exc:
                state = "ERROR"
                try:
                    self.repair.record_error(
                        exc, source="startup_diagnostics"
                    )
                except Exception:
                    pass

            Clock.schedule_once(
                lambda dt: setattr(self, "diagnostics_state", state), 0
            )

        threading.Thread(
            target=worker,
            name="CHADGPT-Diagnostics",
            daemon=True
        ).start()

    def show_status(self, *_):
        report = self.core.evaluate()
        report["app_version"] = APP_VERSION
        report["engine_version"] = str(self.engine.VERSION)
        report["memory_file"] = str(self.data_dir / ("chadgpt_v" + str(self.engine.VERSION).replace(".", "_") + "_memory.gz"))
        report["security"] = self.guard.status()
        diagnostic = self.repair.last_report or {}
        report["self_diagnostics"] = {
            "version": self.repair.VERSION,
            "status": getattr(self, "diagnostics_state", "PENDING"),
            "device": diagnostic.get("device", {}),
            "project_checks": diagnostic.get("project_checks", []),
            "recent_errors": diagnostic.get("recent_errors", []),
            "report_file": str(self.repair.report_file)
        }
        self.set_output("CHADGPT STATUS\n\n" + str(report))

    def save_now(self, *_):
        try:
            self.engine.save_memory(self.store, self.core, self.guard)
            self.status_badge.text = "● SAVED"
            Clock.schedule_once(lambda dt: setattr(self.status_badge, "text", "● READY"), 2)
        except Exception as exc:
            self.set_output("[SAVE ERROR] " + str(exc))

    def update_info(self, *_):
        self.set_output(
            "APP UPDATE SYSTEM\n\n"
            "CHADGPT uses one stable Android package: " + PACKAGE_ID + "\n"
            "Future releases (5.9, 6.0, etc.) will be built as updates to this same app.\n"
            "Install the newer APK over the existing app; do NOT uninstall the old app.\n"
            "Android will preserve app-private memory when package identity and signing key match.\n\n"
            "For safety, updates are installed as signed APK releases rather than executing arbitrary downloaded Python files.\n"
            "This prototype does not yet contain an automatic in-app APK downloader."
        )

    def on_pause(self):
        # Stop advancing the research pipeline when the app loses foreground focus.
        self.is_foreground = False
        self.save_now()
        return True

    def on_resume(self):
        self.is_foreground = True

    def on_stop(self):
        try:
            self.save_now()
        except Exception:
            pass


def shutil_copy(source, destination):
    import shutil
    shutil.copy2(str(source), str(destination))


if __name__ == "__main__":
    ChadGPTMobile().run()
