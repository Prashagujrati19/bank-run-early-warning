"""Build the PDFs. Needs Tectonic: on PATH, or set TECTONIC to its location."""
import os
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCAL = HERE.parents[1] / "tools" / "tectonic" / "tectonic.exe"
exe = os.environ.get("TECTONIC") or shutil.which("tectonic") or str(LOCAL)
if LOCAL.exists():
    os.environ.setdefault("TECTONIC_CACHE_DIR", str(HERE.parents[1] / "cache" / "tectonic"))
for name in ("Bank_Run_Report", "Risk_Memo"):
    r = subprocess.run([exe, "-X", "compile", f"{name}.tex"], cwd=HERE, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    print(name, "built" if r.returncode == 0 else "FAILED")
    print("\n".join(l for l in r.stderr.splitlines() if "error" in l.lower() or "Overfull" in l
                    if "Fontconfig" not in l))
