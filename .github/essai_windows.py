"""Essai temporaire : temps d'ouverture (avant et après) et captures de la fenêtre sous Windows."""
import base64, ctypes, io, os, statistics, subprocess, sys, time
from ctypes import wintypes
from pathlib import Path
ici = Path.cwd(); vieux = ici.parent / "vieux"
subprocess.run("git fetch --depth 1 origin main", shell=True, check=True)
subprocess.run(f'git worktree add --no-checkout "{vieux}" FETCH_HEAD', shell=True, check=True)
subprocess.run("git checkout HEAD -- bureau moteur", shell=True, check=True, cwd=vieux)
CHRONO = r'''
import sys,time
t0=time.perf_counter(); sys.path.insert(0,'.')
import tkinter as tk, bureau.calculatrice_unites as c
c._ecran_net_sous_windows(); t1=time.perf_counter(); r=tk.Tk(); t2=time.perf_counter(); f=c.Fenetre(r); r.update(); t3=time.perf_counter()
L=[]
for e in ['5 kN * 2 m','8" x 600 mm en m²','100 psf x 12 pi en plf']*5:
    f.saisie.set(e); t=time.perf_counter(); f._apercu(); r.update_idletasks(); L.append(time.perf_counter()-t)
L.sort(); print(f"{1e3*(t1-t0):.1f} {1e3*(t2-t1):.1f} {1e3*(t3-t2):.1f} {1e3*L[7]:.2f}")
'''
r = {vieux: [], ici: []}
for _ in range(9):
    for d in r:
        r[d].append([float(x) for x in subprocess.run([sys.executable, "-c", CHRONO], cwd=d, capture_output=True, text=True, check=True).stdout.split()])
for d in r: print("CHRONO", d.name, "import, tk, fenetre, reponse (ms) :", [round(statistics.median(c), 2) for c in zip(*r[d])])
subprocess.run([sys.executable, "bureau/construire_exe.py"], cwd=vieux, check=True, capture_output=True)
EXCLUS = "ssl _ssl hashlib _hashlib bz2 _bz2 lzma _lzma socket _socket select multiprocessing unittest pydoc email http xml".split()
subprocess.run([sys.executable, "bureau/construire_exe.py", "--distpath", "mince", *[a for m in EXCLUS for a in ("--exclude-module", m)]], check=True, capture_output=True)
exes = {"avant": vieux / "dist/Datum-Calculatrice.exe", "apres": ici / "dist/Datum-Calculatrice.exe", "mince": ici / "mince/Datum-Calculatrice.exe"}
t = {k: [] for k in exes}
for _ in range(9):
    for k, e in exes.items():
        d = time.perf_counter(); code = subprocess.run([str(e), "--verification"]).returncode
        t[k].append(time.perf_counter() - d); assert code == 0, (k, code)
for k in t: print("EXE", k, exes[k].stat().st_size, "octets, mediane s", round(statistics.median(t[k]), 3), "min", round(min(t[k]), 3))
from PyInstaller.archive.readers import CArchiveReader
toc = CArchiveReader(str(exes["mince"])).toc
print("TOC", len(toc), sorted(((v[1], n) for n, v in toc.items()), reverse=True)[:14])
from PIL import ImageGrab
u = ctypes.windll.user32; ctypes.windll.shcore.SetProcessDpiAwareness(1)
u.FindWindowW.restype = wintypes.HWND
prefs = Path(os.environ["APPDATA"]) / "Datum" / "calculatrice-theme.txt"; prefs.parent.mkdir(exist_ok=True)
print("ECRAN", u.GetSystemMetrics(0), u.GetSystemMetrics(1), sys.getwindowsversion())
def capture(nom, h):
    b = wintypes.RECT(); u.GetWindowRect(wintypes.HWND(h), ctypes.byref(b))
    m = io.BytesIO(); ImageGrab.grab((b.left, b.top, b.right, b.bottom)).save(m, "PNG")
    s = base64.b64encode(m.getvalue()).decode()
    for i in range(0, len(s), 4000): print(f"IMG {nom} {s[i:i+4000]}")
def taper(texte):
    subprocess.run(["powershell", "-c", "Add-Type -A System.Windows.Forms; [Windows.Forms.SendKeys]::SendWait($env:TXT)"], env={**os.environ, "TXT": texte}, check=True)
for theme in ("sombre", "clair"):
    prefs.write_text(theme)
    p = subprocess.Popen([str(exes["mince"])]); h = None; d = time.time()
    while not h and time.time() - d < 20: h = u.FindWindowW(None, "Datum - Calculatrice d'unités"); time.sleep(.1)
    time.sleep(1.5); u.SetForegroundWindow(wintypes.HWND(h)); time.sleep(.3)
    b = wintypes.RECT(); u.GetWindowRect(wintypes.HWND(h), ctypes.byref(b))
    u.SetCursorPos(b.left + 200, b.top + 90); u.mouse_event(2, 0, 0, 0, 0); u.mouse_event(4, 0, 0, 0, 0); time.sleep(.3)
    taper("5 kN {*} 2 m{ENTER}"); taper('400 lb sur 3 po x 3 1/4" en kPa{ENTER}'); time.sleep(1)
    capture(theme, h)
    if theme == "clair":  # bascule en direct avec l'interrupteur
        u.SetCursorPos(b.right - 45, b.top + 55); u.mouse_event(2, 0, 0, 0, 0); u.mouse_event(4, 0, 0, 0, 0); time.sleep(1.2)
        capture("bascule", h); print("PREF", prefs.read_text())
    subprocess.run("taskkill /F /IM Datum-Calculatrice.exe", shell=True); time.sleep(1)
