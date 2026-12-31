"""The page is static: if the hourly job dies, only the reader's own clock can tell that the readings are old."""

import json
import os
import re
import shutil
import subprocess
from datetime import datetime, timedelta, timezone

import pytest

PUBLIC = os.path.join(os.path.dirname(__file__), "..", "..", "public")
NODE = shutil.which("node")


def _page(expr: str, hours_old: float) -> object:
    """Run kaun.js plus the page's own `usable` on a feed written hours_old ago, when all was well."""
    t = (datetime.now(timezone.utc) - timedelta(hours=hours_old)).isoformat()
    with open(os.path.join(PUBLIC, "kaun.js"), encoding="utf-8") as f:
        shared = f.read()
    with open(os.path.join(PUBLIC, "index.html"), encoding="utf-8") as f:
        usable = re.search(r"^const usable = .*$", f.read(), re.M).group(0)
    js = f"""globalThis.location = {{search: "?lang=en"}};
{shared}
{usable}
const t = {json.dumps(t)};
const s = {{now: {{aqi: 90, stale: false, latest_hour: t}}}};
const h = {{status: "ok", latest_measured: t}};
console.log(JSON.stringify({expr}));"""
    r = subprocess.run([NODE, "-"], input=js, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.mark.skipif(not NODE, reason="needs node")
def test_a_dead_job_does_not_read_as_now():
    assert _page("[!!usable(s), outageHTML(h)]", 3) == [True, ""]
    ok, notice = _page("[!!usable(s), outageHTML(h)]", 30)
    assert ok is False and "stopped arriving" in notice
    assert "running late" in _page("outageHTML(h)", 7)
    assert _page("liveHealth(null)", 1) is None


def _sentence(now: str) -> str:
    with open(os.path.join(PUBLIC, "index.html"), encoding="utf-8") as f:
        body = re.search(r"^function sentence\(s\) \{.*?^\}", f.read(), re.M | re.S).group(0)
    return _page(f"(() => {{ {body} return sentence({{name: 'X', now: {now}}}); }})()", 2)


@pytest.mark.skipif(not NODE, reason="needs node")
def test_a_silent_station_is_not_reported_as_free_of_spikes():
    assert "No unusual spike" in _sentence("{aqi: 90, category: 'Good', stale: false, latest_hour: t}")
    silent = _sentence("undefined")
    assert "no current reading" in silent and "No unusual spike" not in silent
