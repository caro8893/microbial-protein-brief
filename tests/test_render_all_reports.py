"""Check that every saved report draws without errors, in every tab.

The real drawing happens in scripts/render_check.py, which imports app.py and calls the
same functions the website calls. It runs here in a separate process, because importing
the page here would disturb the other tests that drive the page with Streamlit's AppTest.

This is the regression test for the AttributeError seen on the deployed app on
8 December 2026, together with the stale-module guard test below. No internet is used.
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_all_saved_reports_render_in_every_tab():
    result = subprocess.run([sys.executable, str(ROOT / "scripts" / "render_check.py")],
                            capture_output=True, text=True, cwd=ROOT, timeout=600)
    tail = "\n".join(result.stdout.strip().split("\n")[-15:])
    assert result.returncode == 0, f"a report failed to render:\n{tail}\n{result.stderr[-2000:]}"
    assert "49 reports checked, 0 problem(s)." in result.stdout, tail


def test_stale_module_guard_reloads_changed_files():
    """Changed brief/*.py files are reloaded before the page uses them.

    The host can rerun app.py after an update while keeping the previously imported
    `brief` modules in memory. The new app.py then calls a function the remembered module
    does not have yet, which is what crashed the deployed page.
    """
    script = "\n".join([
        f"import sys; sys.path.insert(0, {str(ROOT)!r})",
        "import app",
        "from brief import ui",
        "assert getattr(ui, '_mpb_loaded_at', None), 'modules record when they were loaded'",
        "assert app.freshen_brief_modules() is False, 'nothing changed, nothing reloaded'",
        "ui._mpb_loaded_at = 1.0          # pretend brief/ui.py changed since it was imported",
        "reloaded = []",
        "app.importlib.reload = lambda m: reloaded.append(m.__name__)",
        "assert app.freshen_brief_modules() is True",
        "assert 'brief.ui' in reloaded, reloaded",
        "print('guard ok')",
    ])
    result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True,
                            cwd=ROOT, timeout=300)
    assert "guard ok" in result.stdout, result.stdout + result.stderr[-2000:]
