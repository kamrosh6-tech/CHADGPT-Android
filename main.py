# -*- coding: utf-8 -*-
"""CHADGPT Android V6.0 - stable Kivy shell around the V5.8-compatible engine.

The engine is shipped as ordinary Python source inside the signed APK. No dynamic
bytecode loading, downloaded code execution, background services or hidden tracking.
"""
__version__ = "6.0.0"

import os
import json
import gzip
import time
import threading
import traceback
import urllib.parse
import urllib.request
import urllib.error
import ipaddress
import socket

from kivy.app import App
from kivy.clock import Clock
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.utils import platform
from kivy.properties import StringProperty, BooleanProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.popup import Popup
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button



class _SameHostHTTPSRedirect(urllib.request.HTTPRedirectHandler):
    """Never forward a configured provider API key to another host or scheme."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old = urllib.parse.urlparse(req.full_url)
        new = urllib.parse.urlparse(newurl)
        if new.scheme != 'https' or new.hostname != old.hostname or new.port not in (None, 443):
            raise urllib.error.HTTPError(newurl, code, 'Cross-host or insecure provider redirect blocked', headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


KV = r'''
#:import dp kivy.metrics.dp
BoxLayout:
    orientation: 'vertical'
    padding: dp(10)
    spacing: dp(7)
    canvas.before:
        Color:
            rgba: (0.035, 0.055, 0.09, 1)
        Rectangle:
            pos: self.pos
            size: self.size
    BoxLayout:
        size_hint_y: None
        height: dp(54)
        Label:
            text: '[b]CHADGPT[/b]\n[size=11sp]Adaptive Companion · ' + app.engine_version + '[/size]'
            markup: True
            halign: 'left'
            valign: 'middle'
            text_size: self.size
        Label:
            text: app.status_text
            color: (0.35,0.9,0.6,1) if app.ready else (1,0.72,0.32,1)
            size_hint_x: None
            width: dp(112)
            font_size: '11sp'
    BoxLayout:
        size_hint_y: None
        height: dp(42)
        spacing: dp(4)
        Button:
            text: 'Chat'
            on_release: app.show_tab('chat')
        Button:
            text: 'Memory'
            on_release: app.show_tab('memory')
        Button:
            text: 'Research'
            on_release: app.show_tab('research')
        Button:
            text: 'Tools'
            on_release: app.show_tab('tools')
    ScrollView:
        id: output_scroll
        do_scroll_x: False
        BoxLayout:
            id: content
            orientation: 'vertical'
            size_hint_y: None
            height: self.minimum_height
            spacing: dp(8)
            padding: dp(2)
    BoxLayout:
        size_hint_y: None
        height: dp(54)
        spacing: dp(6)
        TextInput:
            id: prompt
            hint_text: 'Ask, search, or teach CHADGPT…'
            multiline: False
            disabled: not app.ready
            on_text_validate: app.submit_prompt()
        Button:
            text: 'Send'
            size_hint_x: None
            width: dp(76)
            disabled: not app.ready
            on_release: app.submit_prompt()
'''


class CHADGPTApp(App):
    active = BooleanProperty(False)
    ready = BooleanProperty(False)
    status_text = StringProperty('STARTING')
    engine_version = StringProperty('V6.0')

    def build(self):
        self.title = 'CHADGPT'
        self.root = Builder.load_string(KV)
        self.base = self.user_data_dir
        self.engine = None
        self.store = None
        self.core = None
        self.guard = None
        self.repair = None
        self.provider = {'endpoint': '', 'model': '', 'api_key': '', 'enabled': False}
        self.config_path = os.path.join(self.base, 'provider_config.json')
        self.last_response = ''
        self.current_tab = 'chat'
        self._busy = False
        self._busy_lock = threading.Lock()
        self._work_cancel = threading.Event()
        self._gps_active = False
        self._startup_error = ''
        os.makedirs(self.base, exist_ok=True)
        self._log('BOOT', 'CHADGPT V6.0 UI created; engine initialization scheduled.')
        self._append('CHADGPT V6.0 is starting safely. Existing memory will be read without deleting the original.', 'Starting')
        self._startup_thread = threading.Thread(target=self._startup_worker, name='CHADGPT-startup', daemon=True)
        self._startup_thread.start()
        return self.root

    # ---------- Diagnostics and startup ----------
    def _log(self, event, detail=''):
        try:
            path = os.path.join(self.base, 'startup.log')
            with open(path, 'a', encoding='utf-8') as f:
                f.write('%s | %s | %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), event, str(detail)[:1200]))
        except Exception:
            pass

    def _startup_worker(self):
        try:
            # Import inside the guarded worker so an engine import failure does not
            # prevent the Kivy shell from opening and displaying diagnostics.
            from engines import engine_v5_9 as engine
            self.engine = engine
            from self_repair import SelfRepairEngine
            self.repair = SelfRepairEngine(data_dir=os.path.join(self.base, 'diagnostics'))
            # Keep V5.8 Android storage names: this is essential for memory continuity.
            engine.BASE_DIR = self.base
            def existing_path(primary, *legacy_names):
                candidates = [os.path.join(self.base, primary)] + [os.path.join(self.base, name) for name in legacy_names]
                return next((path for path in candidates if os.path.exists(path)), candidates[0])
            # Prefer the V5.8 app filenames, but detect the standalone-engine filenames too.
            engine.MEMORY_FILE = existing_path('chadgpt_memory.gz', 'chadgpt_v5_8_memory.gz')
            engine.BACKUP_DIR = existing_path('backups', 'chadgpt_v5_8_backups')
            engine.SECURITY_KEY_FILE = existing_path('integrity.key', 'chadgpt_v5_8_integrity.key')
            engine.AUDIT_FILE = existing_path('security_audit.jsonl', 'chadgpt_v5_8_security_audit.jsonl')
            engine.RESEARCH_CONFIG = existing_path('research_config.json', 'chadgpt_v5_8_research_config.json')

            store = engine.KnowledgeStore()
            core = engine.AdaptiveCore(store)
            guard = engine.SecurityGuard()
            memory_ok = engine.load_memory(store, core, guard)
            if memory_ok is False:
                raise RuntimeError('Existing memory failed validation. It has been preserved; autosave is disabled until it is recovered.')
            # Legacy import is read-only and idempotent; original V5.7 file is untouched.
            engine.import_v57_memory_once(store)
            starters = [
                'CHADGPT is a modular adaptive AI research companion.',
                'Human life, dignity and wellbeing come first; protect privacy and respect consent.',
                'CHADGPT researches public information only and preserves source provenance.',
                'No background research, microphone listening or hidden tracking when the app is inactive.',
                'Prototype scores are heuristics, not proof of general intelligence or consciousness.',
                'CHADGPT must remain humanity-friendly and must never become hostile or harm people.'
            ]
            for note in starters:
                store.add(note, source='CHADGPT_V6.0_core', tags=['humanity_core'], confidence=0.98)
            self.store, self.core, self.guard = store, core, guard
            self.provider = self._read_config()
            self._log('STARTUP_OK', 'Engine, security and memory initialized; notes=%d' % len(store.notes))
            Clock.schedule_once(self._startup_done, 0)
        except Exception as exc:
            self._startup_error = '%s\n%s' % (exc, traceback.format_exc())
            self._log('STARTUP_FAILED', self._startup_error)
            Clock.schedule_once(self._startup_failed, 0)

    def _startup_done(self, _dt):
        self.ready = True
        self.status_text = '● READY'
        self._clear()
        self.show_tab('chat')
        self._append('Engine V6.0 loaded. Local memory is ready. Internet research and online AI are used only after your action.', 'Ready')

    def _startup_failed(self, _dt):
        self.ready = False
        self.status_text = 'STARTUP ERROR'
        self._append('The interface opened, but the engine could not initialize. Your existing memory has not been deleted. Open the app-private startup.log for details.', 'Startup problem')
        self._append(self._startup_error[:1800])

    def on_start(self):
        self.active = True
        if self.ready:
            self.status_text = '● READY'

    def on_pause(self):
        self.active = False
        self._work_cancel.set()
        self._stop_gps()
        self.status_text = '○ PAUSED'
        self._save_memory()
        return True

    def on_resume(self):
        self.active = True
        # Do not clear cancellation for a worker that may still be unwinding.
        # _begin_work clears it only when a new foreground task is accepted.
        self.status_text = '● READY' if self.ready else 'STARTING'

    def on_stop(self):
        self.active = False
        self._work_cancel.set()
        self._stop_gps()
        self._save_memory()

    # ---------- UI helpers ----------
    def _append(self, text, title=None):
        try:
            content = self.root.ids.content
            if title:
                content.add_widget(Label(text='[b]' + str(title) + '[/b]', markup=True,
                                         size_hint_y=None, height=dp(28), halign='left'))
            lab = Label(text=str(text), size_hint_y=None, halign='left', valign='top')
            lab.bind(width=lambda inst, width: setattr(inst, 'text_size', (width, None)))
            lab.bind(texture_size=lambda inst, size: setattr(inst, 'height', size[1] + dp(14)))
            content.add_widget(lab)
            Clock.schedule_once(lambda _dt: setattr(self.root.ids.output_scroll, 'scroll_y', 0), 0)
        except Exception as exc:
            self._log('UI_APPEND_FAILED', exc)

    def _clear(self):
        self.root.ids.content.clear_widgets()

    def _button(self, label, callback):
        button = Button(text=label, size_hint_y=None, height=dp(44))
        button.bind(on_release=lambda *_: callback())
        self.root.ids.content.add_widget(button)

    def show_tab(self, tab):
        self.current_tab = tab
        if not self.ready:
            self._clear()
            self._append('CHADGPT is initializing. Please wait; no data is being removed.', 'Starting')
            return
        self._clear()
        if tab == 'chat':
            self._append('Ask a question, use learn: to save a note, or search: to find local memory.', 'Welcome')
            self._append('Without a configured AI provider, CHADGPT still supports local memory, adaptive tools and source-based public research. It does not bundle a large language model.')
            self._append('Examples: learn: My project goal is…  |  search: privacy  |  What is machine learning?')
        elif tab == 'memory':
            self._append('Knowledge records: %d' % len(self.store.notes), 'Knowledge Memory')
            for _, note in self.store.search('humanity privacy research learning', limit=15):
                self._append('• ' + note.get('text', '') + '\nSource: ' + note.get('source', '') + '\nConfidence: ' + str(note.get('confidence', '?')))
            self._append('Use search: followed by a topic in the input field for a focused search.')
        elif tab == 'research':
            self._append('Research uses public HTTPS sources only after you submit a question. Search results are leads; extracted evidence may be incomplete and is not automatically fact-checked.', 'Public Research')
            self._append('Type your topic in the bottom field and press Send to begin research.')
        elif tab == 'tools':
            self._append('Optional tools and privacy controls', 'CHADGPT Tools')
            self._button('Configure AI provider', self.configure_provider)
            self._button('Speak last response', self.speak_last)
            self._button('One-time location', self.location_once)
            self._button('Build knowledge links', self.build_links)
            self._button('Safe synthetic experiment', self.experiment)
            self._button('System status', self.status)
            self._button('Save memory now', self.save_now)
            self._button('Security and privacy notes', self.security_info)
            self._button('V6.0 Self-Diagnostics', self.run_diagnostics)

    # ---------- Input and local intelligence ----------
    def submit_prompt(self):
        if not self.ready:
            self._append('CHADGPT is still starting. Please wait.')
            return
        text = self.root.ids.prompt.text.strip()
        self.root.ids.prompt.text = ''
        if not text:
            return
        ok, warning = self.guard.inspect_input(text)
        if not ok:
            self._append(warning, 'Input blocked')
            return
        self._append(text, 'You')
        low = text.lower()
        if low.startswith(('learn:', 'remember:', 'teach:')):
            count = self.core.observe_fast(text.split(':', 1)[1], source='user')
            self._append('Saved %d new note(s).' % count, 'Memory')
            self._save_memory()
            return
        if low.startswith(('search:', 'find:')):
            hits = self.store.search(text.split(':', 1)[1], limit=10)
            self._append('\n\n'.join(n.get('text', '') for _, n in hits) if hits else 'No matching local notes.', 'Local memory search')
            return
        if self.current_tab == 'research':
            self.research(text)
            return
        hits = self.store.search(text, limit=5)
        if hits:
            local = '\n'.join('• ' + n.get('text', '') for _, n in hits[:4])
            self.last_response = local
            self._append(local, 'Local memory matches')
        if self.provider.get('enabled') and self.provider.get('endpoint') and self.provider.get('model') and self.provider.get('api_key'):
            self._call_model(text)
        else:
            self._append('No online AI provider is configured. This app has no bundled LLM; offline answers are limited to saved knowledge and prototype tools.')
            self._button('Research this question on public websites', lambda q=text: self.research(q))

    # ---------- Optional online model ----------
    @staticmethod
    def _valid_provider_endpoint(endpoint):
        try:
            parsed = urllib.parse.urlparse(endpoint.strip())
            if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password:
                return False
            if parsed.port not in (None, 443) or parsed.query or parsed.fragment:
                return False
            host = parsed.hostname.lower()
            if host in ('localhost', 'localhost.localdomain'):
                return False
            try:
                address = ipaddress.ip_address(host)
                if not address.is_global:
                    return False
            except ValueError:
                pass
            return True
        except Exception:
            return False

    def _call_model(self, question):
        if not self.active or self._work_cancel.is_set():
            return
        if not self._valid_provider_endpoint(self.provider.get('endpoint', '')):
            self._append('Provider endpoint must be a public HTTPS URL. API key was not sent.', 'Provider blocked')
            return
        if not self._begin_work():
            self._append('Another task is already running. Please wait.')
            return
        def worker():
            try:
                endpoint = self.provider['endpoint'].rstrip('/')
                url = endpoint if endpoint.endswith('/chat/completions') else endpoint + '/chat/completions'
                payload = json.dumps({
                    'model': self.provider['model'],
                    'messages': [
                        {'role': 'system', 'content': 'You are CHADGPT, a helpful, honest, privacy-respecting research companion. State uncertainty. Do not claim consciousness. Respect consent and human safety.'},
                        {'role': 'user', 'content': question}
                    ],
                    'temperature': 0.35
                }).encode('utf-8')
                req = urllib.request.Request(url, data=payload, headers={
                    'Content-Type': 'application/json',
                    'Authorization': 'Bearer ' + self.provider['api_key'],
                    'User-Agent': 'CHADGPT/6.0'
                })
                host = urllib.parse.urlparse(url).hostname
                addresses = {item[4][0] for item in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)}
                if not addresses or any(not ipaddress.ip_address(addr).is_global for addr in addresses):
                    raise ValueError('Provider host resolved to a non-public network address; request blocked.')
                opener = urllib.request.build_opener(_SameHostHTTPSRedirect)
                with opener.open(req, timeout=10) as response:
                    raw = response.read(1_500_001)
                if len(raw) > 1_500_000:
                    raise ValueError('Provider response exceeded the 1.5 MB limit.')
                data = json.loads(raw.decode('utf-8'))
                answer = data['choices'][0]['message']['content']
                if not isinstance(answer, str):
                    raise ValueError('Provider returned an unsupported response format.')
                self.last_response = answer[:12000]
                if not self._work_cancel.is_set():
                    Clock.schedule_once(lambda _dt: self._append(self.last_response, 'AI provider response'))
            except Exception as exc:
                self._log('PROVIDER_ERROR', exc)
                if not self._work_cancel.is_set():
                    message = 'AI provider error: ' + str(exc)[:220]
                    Clock.schedule_once(lambda _dt, msg=message: self._append(msg, 'Provider error'))
            finally:
                self._end_work()
        threading.Thread(target=worker, name='CHADGPT-provider', daemon=True).start()

    def _read_config(self):
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if not isinstance(data, dict):
                raise ValueError('Provider config must be an object.')
            return {
                'endpoint': str(data.get('endpoint', ''))[:500],
                'model': str(data.get('model', ''))[:200],
                'api_key': str(data.get('api_key', ''))[:2000],
                'enabled': bool(data.get('enabled', False))
            }
        except FileNotFoundError:
            return {'endpoint': '', 'model': '', 'api_key': '', 'enabled': False}
        except Exception as exc:
            self._log('CONFIG_READ_ERROR', exc)
            return {'endpoint': '', 'model': '', 'api_key': '', 'enabled': False}

    def _write_config(self):
        tmp = self.config_path + '.tmp'
        try:
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(self.provider, f, ensure_ascii=False)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.config_path)
            try:
                os.chmod(self.config_path, 0o600)
            except Exception:
                pass
        finally:
            if os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except Exception:
                    pass

    # ---------- Public research ----------
    def _begin_work(self):
        with self._busy_lock:
            if self._busy:
                return False
            self._busy = True
            self._work_cancel.clear()
            if self.engine is not None:
                self.engine.RESEARCH_CANCEL_CHECK = lambda: self._work_cancel.is_set() or not self.active
            return True

    def _end_work(self):
        with self._busy_lock:
            self._busy = False

    def research(self, question):
        if not self.active or self._work_cancel.is_set():
            return
        if not self._begin_work():
            self._append('Another task is already running. Please wait.')
            return
        self._append('Searching public sources…', 'Research')
        def worker():
            try:
                results, errors = self.engine.universal_research(question)
                if self._work_cancel.is_set():
                    return
                pages = []
                domains = set()
                for item in results[:12]:
                    if self._work_cancel.is_set():
                        return
                    parsed = urllib.parse.urlparse(item.get('url', ''))
                    host = parsed.hostname
                    if not host or host in domains:
                        continue
                    domains.add(host)
                    try:
                        page = self.engine._read_research_result(item)
                        if page:
                            pages.append(page)
                    except Exception as exc:
                        self._log('PAGE_READ_ERROR', exc)
                    if len(pages) >= 4:
                        break
                evidence = self.engine.answer_from_pages(question, pages)
                lines = []
                for score, sentence, page in evidence:
                    lines.append('[%.2f] %s — %s' % (score, sentence, page.get('title', 'Source')))
                for page in pages:
                    lines.append('SOURCE: %s\n%s' % (page.get('title', ''), page.get('url', '')))
                if errors:
                    lines.append('Provider notes: ' + '; '.join(errors[:3]))
                if not evidence:
                    lines.append('No sufficiently relevant evidence found. Nothing was learned.')
                output = '\n\n'.join(lines)
                if not self._work_cancel.is_set():
                    Clock.schedule_once(lambda _dt: self._research_done(output, question, evidence, pages))
            except Exception as exc:
                self._log('RESEARCH_ERROR', traceback.format_exc())
                if not self._work_cancel.is_set():
                    message = 'Research failed: ' + str(exc)[:220]
                    Clock.schedule_once(lambda _dt, msg=message: self._append(msg, 'Research error'))
            finally:
                self._end_work()
        threading.Thread(target=worker, name='CHADGPT-research', daemon=True).start()

    def _research_done(self, output, question, evidence, pages):
        if not self.active:
            return
        self.last_response = output
        self._append(output or 'No evidence returned.', 'Source-based evidence')
        if not evidence:
            return
        row = BoxLayout(spacing=dp(8), padding=dp(8))
        popup = Popup(title='Save research to memory?', size_hint=(.9, .35))
        save_button = Button(text='Save as UNVERIFIED')
        skip_button = Button(text='Do not save')
        save_button.bind(on_release=lambda *_: (self._save_research(question, evidence, pages), popup.dismiss()))
        skip_button.bind(on_release=lambda *_: popup.dismiss())
        row.add_widget(save_button)
        row.add_widget(skip_button)
        popup.content = row
        popup.open()

    def _save_research(self, question, evidence, pages):
        domains = sorted({urllib.parse.urlparse(p.get('url', '')).hostname for p in pages if p.get('url')})
        text = 'Question: ' + question + ' | Evidence: ' + ' '.join(sentence for _, sentence, _ in evidence)
        self.store.add(text, source='web_research_answer', tags=['web_research', 'unverified', 'needs_fact_check'],
                       confidence=.4 if len(domains) > 1 else .25,
                       metadata={'sources': [p.get('url') for p in pages], 'verification': 'not_independently_fact_checked'})
        for page in pages:
            self.store.add('Source: ' + page.get('title', '') + ' | ' + page.get('url', ''),
                           source='web_research_source', tags=['source', 'unverified'], confidence=.3)
        self._save_memory()
        self._append('Research evidence saved as UNVERIFIED with source URLs.', 'Learning')

    # ---------- Settings and optional device tools ----------
    def configure_provider(self):
        box = BoxLayout(orientation='vertical', spacing=dp(6), padding=dp(8))
        fields = []
        for label, key, hint in [
            ('Public HTTPS base URL (example: https://api.example.com/v1)', 'endpoint', 'https://'),
            ('Model name', 'model', 'model-name'),
            ('API key (stored in app-private storage)', 'api_key', 'Paste key')
        ]:
            box.add_widget(Label(text=label, size_hint_y=None, height=dp(32)))
            field = TextInput(text=self.provider.get(key, ''), hint_text=hint, password=(key == 'api_key'),
                              multiline=False, size_hint_y=None, height=dp(42))
            box.add_widget(field)
            fields.append((key, field))
        row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        popup = Popup(title='AI model connection', content=box, size_hint=(.94, .8))
        save = Button(text='Save & enable')
        cancel = Button(text='Cancel')
        row.add_widget(save)
        row.add_widget(cancel)
        box.add_widget(row)
        def do_save(*_):
            candidate = dict(self.provider)
            for key, field in fields:
                candidate[key] = field.text.strip()
            if not self._valid_provider_endpoint(candidate['endpoint']):
                self._append('Only public HTTPS provider endpoints are accepted. Your API key was not sent.', 'Invalid endpoint')
                return
            if not candidate['model'] or not candidate['api_key']:
                self._append('Model name and API key are required.', 'Missing settings')
                return
            candidate['enabled'] = True
            self.provider = candidate
            self._write_config()
            popup.dismiss()
            self._append('Provider settings saved in app-private storage. Android Keystore encryption is not implemented.', 'Settings')
        save.bind(on_release=do_save)
        cancel.bind(on_release=popup.dismiss)
        popup.open()

    def speak_last(self):
        if not self.last_response:
            self._append('There is no response to speak yet.')
            return
        try:
            from plyer import tts
            tts.speak(self.last_response[:3000])
        except Exception as exc:
            self._append('Text-to-speech unavailable: ' + str(exc)[:150])

    def location_once(self):
        if platform != 'android':
            self._append('One-time GPS is available only in the Android build.')
            return
        try:
            from android.permissions import Permission, request_permissions
            permissions = [Permission.ACCESS_FINE_LOCATION, Permission.ACCESS_COARSE_LOCATION]
            def permission_result(_permissions, grants):
                if not grants or not any(grants):
                    Clock.schedule_once(lambda _dt: self._append('Location permission was not granted. No location was read.'))
                    return
                Clock.schedule_once(lambda _dt: self._start_gps())
            request_permissions(permissions, permission_result)
            self._append('Android permission requested. Location is read only after permission and is not uploaded or saved.')
        except Exception as exc:
            self._append('Location permission request failed: ' + str(exc)[:150])

    def _start_gps(self):
        try:
            from plyer import gps
            def on_location(**kwargs):
                lat, lon = kwargs.get('lat'), kwargs.get('lon')
                Clock.schedule_once(lambda _dt: self._append('One-time location: %s, %s. Not uploaded or saved.' % (lat, lon), 'Location'))
                self._stop_gps()
            gps.configure(on_location=on_location)
            gps.start(minTime=1000, minDistance=0)
            self._gps_active = True
            Clock.schedule_once(lambda _dt: self._stop_gps(), 20)
        except Exception as exc:
            self._append('GPS unavailable: ' + str(exc)[:150])

    def _stop_gps(self):
        if not self._gps_active:
            return
        try:
            from plyer import gps
            gps.stop()
        except Exception:
            pass
        self._gps_active = False

    # ---------- Adaptive tools, memory and security ----------
    def build_links(self):
        count = self.store.connect_candidates()
        self._append('Built %d candidate lexical links. Similar words are associations, not proof of understanding.' % count, 'Knowledge connections')
        self._save_memory()

    def experiment(self):
        result = self.core.safe_synthetic_experiment()
        self._append(json.dumps(result, ensure_ascii=False, indent=2), 'Safe synthetic experiment')
        self._save_memory()

    def status(self):
        result = self.core.evaluate()
        result['security'] = self.guard.status()
        result['app_version'] = __version__
        self._append(json.dumps(result, ensure_ascii=False, indent=2), 'System status')

    def save_now(self):
        self._save_memory()
        self._append('Memory save requested. Check status/log if an error is reported.', 'Storage')

    def _save_memory(self):
        if not self.ready or self.engine is None:
            return
        try:
            self.engine.save_memory(self.store, self.core, self.guard)
            self._log('MEMORY_SAVED', 'notes=%d' % len(self.store.notes))
        except Exception as exc:
            self._log('MEMORY_SAVE_FAILED', traceback.format_exc())
            if self.root:
                message = 'Memory save failed: ' + str(exc)[:180]
                Clock.schedule_once(lambda _dt, msg=message: self._append(msg, 'Storage warning'))


    def run_diagnostics(self):
        if not self.ready or self.repair is None:
            self._append('Diagnostics engine is not ready.', 'Diagnostics')
            return
        if not self.active:
            self._append('Open CHADGPT in the foreground to run diagnostics.')
            return

        self._append('Checking app files and local device status...', 'V6.0 Diagnostics')

        def worker():
            try:
                report = self.repair.run_diagnostics()
                summary = {
                    'version': report.get('version'),
                    'time': report.get('time'),
                    'device': report.get('device', {}),
                    'project_checks': report.get('project_checks', []),
                    'safe_repairs': report.get('safe_repairs', []),
                    'recent_error_count': len(report.get('recent_errors', []))
                }
                if not self._work_cancel.is_set():
                    Clock.schedule_once(
                        lambda _dt, result=summary: self._diagnostics_done(result), 0
                    )
            except Exception as exc:
                try:
                    self.repair.record_error(exc, source='diagnostics')
                except Exception:
                    pass
                message = str(exc)[:300]
                if not self._work_cancel.is_set():
                    Clock.schedule_once(
                        lambda _dt, msg=message: self._append(msg, 'Diagnostics error'), 0
                    )

        threading.Thread(
            target=worker, name='CHADGPT-diagnostics', daemon=True
        ).start()

    def _diagnostics_done(self, report):
        if not self.active:
            return
        self._append(
            json.dumps(report, ensure_ascii=False, indent=2),
            'V6.0 Diagnostics Report'
        )
        self._append(
            'Report saved in app-private diagnostics storage. '
            'Diagnostics suggest fixes; they do not automatically rewrite application code.'
        )

    def security_info(self):
        self._append('Privacy: no background research, always-on microphone or hidden tracking. Network requests start only after user action. API keys are stored in app-private storage but are not Android-Keystore encrypted. App-level checks are not a firewall or a guarantee against compromise.', 'Security and privacy')
        self._append('CHADGPT must remain humanity-friendly, respect dignity, privacy, consent and authorized access, and never use its capabilities to harm people.')


if __name__ == '__main__':
    CHADGPTApp().run()
