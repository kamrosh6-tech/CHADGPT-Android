from pathlib import Path
from datetime import datetime
import shutil
import sys

main = Path("main.py")
source = main.read_text(encoding="utf-8")

backup = Path(
    "main.py.backup_self_repair_" +
    datetime.now().strftime("%Y%m%d_%H%M%S")
)
shutil.copy2(main, backup)

def replace_once(old, new, label):
    global source
    count = source.count(old)
    if count != 1:
        raise RuntimeError(
            f"{label}: expected 1 match, found {count}. No changes saved."
        )
    source = source.replace(old, new, 1)

try:
    replace_once(
        "from pathlib import Path\n",
        "from pathlib import Path\nfrom self_repair import SelfRepairEngine\n",
        "Import"
    )

    replace_once(
        'os.environ["CHADGPT_DATA_DIR"] = str(self.data_dir)\n',
        'os.environ["CHADGPT_DATA_DIR"] = str(self.data_dir)\n'
        '        self.repair = SelfRepairEngine(\n'
        '            data_dir=self.data_dir / "diagnostics"\n'
        '        )\n',
        "Repair initialization"
    )

    replace_once(
        "        return self.root_box\n",
        "        Clock.schedule_once(self.start_self_diagnostics, 1)\n"
        "        return self.root_box\n",
        "Diagnostic scheduling"
    )

    methods = '''    def start_self_diagnostics(self, *_):
        """Run diagnostics away from the Kivy UI thread."""
        def worker():
            try:
                self.repair.run_diagnostics()
            except Exception as exc:
                try:
                    self.repair.record_error(
                        exc, source="startup_diagnostics"
                    )
                except Exception:
                    pass

        threading.Thread(
            target=worker,
            name="CHADGPT-Diagnostics",
            daemon=True
        ).start()

    def show_status(self, *_):
'''

    replace_once(
        "    def show_status(self, *_):\n",
        methods,
        "Status method"
    )

    replace_once(
        '        report["security"] = self.guard.status()\n',
        '        report["security"] = self.guard.status()\n'
        '        diagnostic = self.repair.last_report or {}\n'
        '        report["self_diagnostics"] = {\n'
        '            "version": self.repair.VERSION,\n'
        '            "status": "READY" if diagnostic else "RUNNING",\n'
        '            "device": diagnostic.get("device", {}),\n'
        '            "project_checks": diagnostic.get("project_checks", []),\n'
        '            "recent_errors": diagnostic.get("recent_errors", []),\n'
        '            "report_file": str(self.repair.report_file)\n'
        '        }\n',
        "Status diagnostics"
    )

    compile(source, "main.py", "exec")
    main.write_text(source, encoding="utf-8")

    print("INTEGRATION PATCH: SUCCESS")
    print("BACKUP:", backup)
    print("MAIN.PY SYNTAX: PASS")

except Exception as exc:
    print("PATCH FAILED:", exc)
    print("Original main.py has not been overwritten.")
    sys.exit(1)
