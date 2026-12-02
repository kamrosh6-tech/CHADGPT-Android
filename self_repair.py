# CHADGPT Self-Diagnostic Engine
# Safe first-stage implementation - standard library only

import ast
import json
import os
import re
import sys
import time
import shutil
import platform
import traceback
from pathlib import Path


class SelfRepairEngine:
    VERSION = "0.1"

    def __init__(self, data_dir=None):
        self.root = Path(__file__).resolve().parent
        self.data_dir = Path(
            data_dir or os.environ.get(
                "CHADGPT_DATA_DIR", str(self.root)
            )
        )
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self.log_file = self.data_dir / "self_repair_log.json"
        self.report_file = self.data_dir / "diagnostic_report.json"

        self.history = self._load_history()
        self.last_report = {}

    def _load_history(self):
        try:
            data = json.loads(self.log_file.read_text("utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def _save_history(self):
        temp = self.log_file.with_suffix(".tmp")
        temp.write_text(
            json.dumps(self.history[-100:], ensure_ascii=False, indent=2),
            encoding="utf-8"
        )
        os.replace(str(temp), str(self.log_file))

    def record_error(self, error, source="application"):
        if isinstance(error, BaseException):
            error_type = type(error).__name__
            message = str(error)[:500]
            trace = "".join(
                traceback.format_exception(
                    type(error), error, error.__traceback__
                )
            )[-2500:]
        else:
            error_type = "ReportedError"
            message = str(error)[:500]
            trace = ""

        # Redact common credentials from both messages and tracebacks.
        pattern = (
            r'(?i)(token|password|secret|api[_-]?key)'
            r'(\s*[:=]\s*)[^\s,;]+'
        )
        message = re.sub(pattern, r'\1\2[REDACTED]', message)
        trace = re.sub(pattern, r'\1\2[REDACTED]', trace)

        item = {
            "time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "source": str(source)[:100],
            "type": error_type,
            "message": message,
            "traceback": trace
        }

        self.history.append(item)
        self.history = self.history[-100:]

        try:
            self._save_history()
        except Exception:
            pass

        return item

    def device_status(self):
        result = {
            "platform": platform.platform(),
            "python": sys.version.split()[0],
            "architecture": platform.machine(),
            "cpu_count": os.cpu_count(),
            "ram_total_mb": None,
            "ram_available_mb": None,
            "storage_free_mb": None
        }

        try:
            pages = os.sysconf("SC_PHYS_PAGES")
            page_size = os.sysconf("SC_PAGE_SIZE")
            result["ram_total_mb"] = pages * page_size // (1024 * 1024)
        except Exception:
            pass

        try:
            pages = os.sysconf("SC_AVPHYS_PAGES")
            page_size = os.sysconf("SC_PAGE_SIZE")
            result["ram_available_mb"] = pages * page_size // (1024 * 1024)
        except Exception:
            pass

        try:
            result["storage_free_mb"] = (
                shutil.disk_usage(str(self.data_dir)).free
                // (1024 * 1024)
            )
        except Exception:
            pass

        available = result["ram_available_mb"]
        result["recommended_workers"] = (
            1 if available is None or available < 512
            else 2 if available < 1024
            else 3
        )

        return result

    def inspect_project(self):
        files = [
            "main.py",
            "engine_v5_8.py",
            "chadgpt_v5_8.py",
            "self_repair.py"
        ]

        checks = []

        for name in files:
            path = self.root / name

            if not path.is_file():
                checks.append({
                    "file": name,
                    "status": "MISSING"
                })
                continue

            try:
                ast.parse(
                    path.read_text(encoding="utf-8"),
                    filename=name
                )
                status = "PASS"
                detail = "Python syntax valid"
            except Exception as exc:
                status = "ERROR"
                detail = str(exc)[:300]

            checks.append({
                "file": name,
                "status": status,
                "detail": detail
            })

        return checks

    def classify_error(self, message):
        text = str(message).lower()

        rules = [
            ("missing_dependency",
             ["no module named", "modulenotfounderror"]),
            ("missing_file",
             ["no such file", "filenotfounderror"]),
            ("permission",
             ["permission denied", "permissionerror"]),
            ("memory",
             ["out of memory", "memoryerror"]),
            ("android_api",
             ["preadv", "pwritev"]),
            ("network",
             ["connection refused", "timed out", "network is unreachable"]),
            ("syntax",
             ["syntaxerror", "indentationerror"]),
            ("disk",
             ["no space left on device"])
        ]

        for category, patterns in rules:
            if any(pattern in text for pattern in patterns):
                return category

        return "unknown"

    def suggest_fix(self, category):
        suggestions = {
            "missing_dependency":
                "Check requirements and install the missing compatible package.",
            "missing_file":
                "Check the expected path and restore from a verified backup.",
            "permission":
                "Check app-private directory permissions; do not request broad access.",
            "memory":
                "Reduce workload, process one task at a time and release unused data.",
            "android_api":
                "Check Android NDK API compatibility; preadv/pwritev may require API 24.",
            "network":
                "Check internet connectivity, DNS and HTTPS endpoint availability.",
            "syntax":
                "Inspect the reported file and line; prepare a patch and test separately.",
            "disk":
                "Inspect storage usage; only remove confirmed disposable cache files.",
            "unknown":
                "Collect the complete error and inspect its root cause before changing code."
        }
        return suggestions.get(category, suggestions["unknown"])

    def safe_repairs(self):
        """Only repair this module's own diagnostic storage."""
        actions = []

        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            actions.append("Diagnostic directory verified")
        except Exception as exc:
            actions.append("Directory check failed: " + str(exc)[:150])

        # Remove only an interrupted temporary report owned by this module.
        for path in (
            self.log_file.with_suffix(".tmp"),
            self.report_file.with_suffix(".tmp")
        ):
            try:
                if path.is_file():
                    path.unlink()
                    actions.append("Removed stale diagnostic temp file")
            except Exception:
                pass

        return actions

    def diagnose_build_log(self, log_path):
        path = Path(log_path)

        if not path.is_file():
            return {"status": "MISSING_LOG", "path": str(path)}

        try:
            content = path.read_text(
                encoding="utf-8", errors="replace"
            )[-500000:]
        except Exception as exc:
            return {"status": "READ_ERROR", "detail": str(exc)}

        patterns = [
            r".{0,180}(?:error:|fatal error:|exception|traceback|"
            r"BUILD FAILED|command failed).{0,250}"
        ]

        matches = []
        for pattern in patterns:
            matches.extend(re.findall(pattern, content, re.I))

        matches = list(dict.fromkeys(matches))[-30:]

        categories = []
        for match in matches:
            category = self.classify_error(match)
            categories.append({
                "category": category,
                "message": match[:400],
                "suggestion": self.suggest_fix(category)
            })

        return {
            "status": "ANALYZED",
            "log_file": path.name,
            "errors_found": len(categories),
            "findings": categories
        }

    def run_diagnostics(self):
        report = {
            "version": self.VERSION,
            "time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "device": self.device_status(),
            "project_checks": self.inspect_project(),
            "safe_repairs": self.safe_repairs(),
            "recent_errors": self.history[-10:]
        }

        self.last_report = report

        temp = self.report_file.with_suffix(".tmp")
        temp.write_text(
            json.dumps(report, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )
        os.replace(str(temp), str(self.report_file))

        return report
