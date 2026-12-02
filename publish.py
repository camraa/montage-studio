"""Publie une mise à jour de Montage Studio sur GitHub Releases (lancé par PUBLIER_MAJ.bat).

  python publish.py                      version suivante automatique, notes = dernier commit
  python publish.py 1.0.1 "Correction du scan Battle Royale"
  python publish.py 1.0.1 --notes-file notes.txt [--min-base 1.0.0] [--no-upload]
  python publish.py --version-build      écrit _version.py pour l'exe (= dernière version publiée)
  python publish.py --nouvelle-cle       crée la clé de signature des mises à jour (une seule fois)

1. écrit la version dans _version.py (pas dans git : rien à committer après une publication)
2. compile le code (.pyc) + interface/polices/musiques -> update-<version>.zip (quelques Mo)
3. crée latest.json (empreinte SHA-256), le signe avec ta clé privée si les mises à jour signées sont
   activées (update_key.py rempli), et envoie les deux fichiers dans une release GitHub (outil gh)
Avant tout : les tests (dossier tests) doivent passer, sinon rien n'est publié.

  python publish.py --installateur
     met dist/MontageStudio_Setup.exe (+ .bin) en ligne dans la release fixe "installateur"
     -> lien à donner aux clients : https://github.com/<dépôt>/releases/tag/installateur
"""
import argparse
import hashlib
import json
import os
import py_compile
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from updater import APP_MODULES, BASE_VERSION, normalize_repo, public_key  # noqa: E402
import signature  # noqa: E402

ASSETS = ["studio", "polices", "musiques", "intro.mp3", "outro.mp3", "icone.ico", "icone.png"]


def repo_name():
    p = HERE / "update_repo.txt"
    if p.exists() and normalize_repo(p.read_text(encoding="utf-8")):
        repo = normalize_repo(p.read_text(encoding="utf-8"))
        p.write_text(repo + "\n", encoding="utf-8")
        return repo
    sys.exit("[ERREUR] update_repo.txt manquant (fais Pull origin dans GitHub Desktop)")


def set_version(v):
    (HERE / "_version.py").write_text(f'VERSION = "{v}"\n', encoding="utf-8")


def _vt(v):
    return tuple(int(x) for x in v.split("."))


def local_version():
    m = re.search(r'"(\d+\.\d+\.\d+)"', (HERE / "_version.py").read_text(encoding="utf-8")) \
        if (HERE / "_version.py").exists() else None
    return m.group(1) if m else BASE_VERSION


def published_version(repo):
    """Plus haute version publiée sur GitHub (tags vX.Y.Z) ; None si inconnue."""
    exe = shutil.which("gh")
    if not exe:
        return None
    r = subprocess.run([exe, "release", "list", "--repo", repo, "--limit", "100", "--json", "tagName"],
                       capture_output=True, text=True)
    if r.returncode:
        return None
    tags = [t["tagName"][1:] for t in json.loads(r.stdout or "[]") if re.fullmatch(r"v\d+\.\d+\.\d+", t["tagName"])]
    return max(tags, key=_vt) if tags else None


def next_version(repo):
    best = max([v for v in (local_version(), published_version(repo)) if v], key=_vt)
    a, b, c = _vt(best)
    return f"{a}.{b}.{c + 1}"


def last_commit_subject():
    try:
        r = subprocess.run(["git", "-C", str(HERE), "log", "-1", "--pretty=%s"], capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else ""
    except OSError:
        return ""


def build_package(version, out_dir):
    tmp = Path(tempfile.mkdtemp())
    code = tmp / "code.zip"
    with zipfile.ZipFile(code, "w", zipfile.ZIP_DEFLATED) as z:
        for m in sorted(APP_MODULES):
            src = HERE / f"{m}.py"
            pyc = tmp / f"{m}.pyc"
            py_compile.compile(str(src), cfile=str(pyc), doraise=True,
                               invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
            z.write(pyc, f"{m}.pyc")
    pkg = out_dir / f"update-{version}.zip"
    with zipfile.ZipFile(pkg, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(code, "code.zip")
        for a in ASSETS:
            p = HERE / a
            if p.is_dir():
                for f in sorted(p.rglob("*")):
                    if f.is_file() and "__pycache__" not in f.parts:
                        z.write(f, "assets/" + f.relative_to(HERE).as_posix())
            elif p.exists():
                z.write(p, f"assets/{a}")
    shutil.rmtree(tmp, ignore_errors=True)
    return pkg


# ------------------------------------------------------------------ signature des mises à jour
def key_file():
    """Clé PRIVÉE : sur ton PC uniquement (jamais dans le dépôt ni sur GitHub). Garde-en une copie (clé USB...)."""
    if os.environ.get("MONTAGE_CLE_PRIVEE"):
        return Path(os.environ["MONTAGE_CLE_PRIVEE"])
    return Path(os.environ.get("APPDATA") or Path.home()) / "MontageStudio-publication" / "cle_privee_maj.txt"


def new_key():
    f = key_file()
    if f.exists():
        sys.exit(f"[ERREUR] une clé existe déjà : {f}\n"
                 "  Ne la remplace pas : les apps installées n'accepteraient plus tes mises à jour.")
    seed = signature.new_seed()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(seed.hex() + "\n", encoding="utf-8")
    pub = signature.public_key(seed).hex()
    kp = HERE / "update_key.py"
    s = re.sub(r'^PUBLIC_KEY = ".*"$', f'PUBLIC_KEY = "{pub}"', kp.read_text(encoding="utf-8"), flags=re.M)
    kp.write_text(s, encoding="utf-8")
    print(f"[OK] clé privée créée : {f}\n"
          "     -> fais-en une copie de secours (clé USB, gestionnaire de mots de passe). Sans elle, plus de mise à jour.\n"
          f"[OK] clé publique écrite dans update_key.py : {pub}\n"
          "Ensuite :\n"
          "  1. envoie update_key.py sur GitHub (commit)\n"
          "  2. GitHub refait l'installateur (Actions > « Publier l'installateur » > Run workflow) : les apps installées avec ce nouvel installateur\n"
          "     refuseront toute mise à jour qui n'est pas signée par toi\n"
          "  3. publie ensuite les mises à jour avec PUBLIER_MAJ.bat (GitHub ne publie plus tout seul :\n"
          "     il n'a pas ta clé, et c'est justement le but)")


def load_seed():
    """Clé privée si les mises à jour signées sont activées ; None sinon. Arrête tout si elle manque."""
    pub = public_key()
    if not pub:
        return None
    f = key_file()
    if not f.exists():
        sys.exit(f"[ERREUR] mises à jour signées activées (update_key.py) mais clé privée introuvable : {f}\n"
                 "  Remets ta copie de secours à cet endroit (ou indique-la avec MONTAGE_CLE_PRIVEE).")
    seed = bytes.fromhex(f.read_text(encoding="utf-8").strip())
    if signature.public_key(seed).hex() != pub:
        sys.exit("[ERREUR] la clé privée ne correspond pas à la clé publique de update_key.py")
    return seed


def run_checks():
    """Les tests doivent passer avant toute publication."""
    r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(HERE / "tests"), "-t", str(HERE)],
                       cwd=str(HERE))
    if r.returncode:
        sys.exit("[ERREUR] des tests échouent : mise à jour NON publiée")


def gh(*args, check=True):
    exe = shutil.which("gh")
    if not exe:
        return None
    return subprocess.run([exe, *args], check=check)


INSTALL_TAG = "installateur"
INSTALL_NOTES = """## Installer Montage Studio

**Sans carte NVIDIA** (ou pour aller au plus simple) : télécharge `MontageStudio_Setup_SansNVIDIA.exe` et lance-le. Un seul fichier.

**Avec une carte NVIDIA** (analyse et rendu bien plus rapides) :
1. Télécharge `MontageStudio_Setup.exe` **et** les fichiers `MontageStudio_Setup-1.bin`, `-2.bin`... dans le **même dossier**
   (GitHub limite chaque fichier à 2 Go, l'installateur NVIDIA est donc découpé).
2. Lance `MontageStudio_Setup.exe`.

Windows 10/11 64 bits. Les mises à jour arrivent ensuite toutes seules dans l'app.
"""
CPU_PREFIX = "MontageStudio_Setup_SansNVIDIA"


def installer_files(edition):
    """Fichiers de l'installateur d'une édition dans dist/ : « nvidia » (exe + .bin) ou « cpu » (un seul exe)."""
    dist = HERE / "dist"
    if edition == "cpu":
        return sorted(dist.glob(CPU_PREFIX + "*.exe")) + sorted(dist.glob(CPU_PREFIX + "*.bin"))
    return [f for f in sorted(dist.glob("MontageStudio_Setup*.exe")) + sorted(dist.glob("MontageStudio_Setup*.bin"))
            if not f.name.startswith(CPU_PREFIX)]


def same_edition(name, edition):
    cpu = name.startswith(CPU_PREFIX)
    return cpu if edition == "cpu" else (name.startswith("MontageStudio_Setup") and not cpu)


def ensure_repo(repo):
    if repo.endswith("/montage-studio"):        # dépôt du code lui-même (public) : existe forcément
        return
    if gh("repo", "view", repo, check=False).returncode != 0:
        print(f"[GITHUB] création du dépôt public {repo} (il ne contiendra que l'installateur et les mises à jour)")
        gh("repo", "create", repo, "--public", "--add-readme", "--description", "Téléchargement et mises à jour de Montage Studio")


def publish_installer():
    """Met l'installateur d'une édition (--edition=nvidia, par défaut, ou --edition=cpu) dans la release fixe
    « installateur ». Les fichiers de l'autre édition restent en place."""
    repo = repo_name()
    edition = next((x.split("=", 1)[1] for x in sys.argv if x.startswith("--edition=")), "nvidia")
    files = installer_files(edition)
    if not any(f.suffix == ".exe" for f in files):
        sys.exit("[ERREUR] installateur introuvable dans dist/ (il est fabriqué par le workflow « Publier l'installateur »)")
    total = sum(f.stat().st_size for f in files)
    print(f"[INFO] édition {edition} : {len(files)} fichier(s), {total / 1e9:.2f} Go à envoyer : ça peut prendre un moment")
    if not shutil.which("gh"):
        sys.exit(f"[ERREUR] outil GitHub (gh) absent. Envoi manuel : https://github.com/{repo}/releases/new?tag={INSTALL_TAG}")
    ensure_repo(repo)
    r = subprocess.run([shutil.which("gh"), "release", "view", INSTALL_TAG, "--repo", repo, "--json", "assets"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        gh("release", "create", INSTALL_TAG, *map(str, files), "--repo", repo, "--latest=false",
           "--title", "Télécharger Montage Studio", "--notes", INSTALL_NOTES)
    else:
        keep = {f.name for f in files}
        for a in json.loads(r.stdout or "{}").get("assets", []):        # anciennes parties de cette édition
            if same_edition(a["name"], edition) and a["name"] not in keep:
                gh("release", "delete-asset", INSTALL_TAG, a["name"], "--repo", repo, "--yes", check=False)
        gh("release", "upload", INSTALL_TAG, *map(str, files), "--repo", repo, "--clobber")
        gh("release", "edit", INSTALL_TAG, "--repo", repo, "--notes", INSTALL_NOTES)
    link = f"https://github.com/{repo}/releases/tag/{INSTALL_TAG}"
    print(f"[OK] installateur en ligne. Lien à donner à tes clients :\n     {link}")
    try:
        subprocess.run(["clip"], input=link.encode(), check=False)
        print("     (lien copié dans le presse-papiers)")
    except OSError:
        pass


def main():
    if "--installateur" in sys.argv:
        return publish_installer()
    if "--nouvelle-cle" in sys.argv:
        return new_key()
    if "--version-build" in sys.argv:          # build : l'exe prend la dernière version publiée
        v = max([x for x in (local_version(), published_version(repo_name())) if x], key=_vt)
        set_version(v)
        return print(f"     version de l'app : {v}")
    ap = argparse.ArgumentParser()
    ap.add_argument("version", nargs="?", default="auto")
    ap.add_argument("notes", nargs="?", default="")
    ap.add_argument("--notes-file")
    ap.add_argument("--min-base", default=BASE_VERSION)
    ap.add_argument("--no-upload", action="store_true")
    a = ap.parse_args()
    if public_key() and os.environ.get("GITHUB_ACTIONS"):
        print("[INFO] mises à jour signées : GitHub n'a pas ta clé privée, publie avec PUBLIER_MAJ.bat sur ton PC")
        return
    seed = load_seed()
    if not seed:
        print("[ATTENTION] mise à jour NON signée (crée une clé : PUBLIER_MAJ.bat --nouvelle-cle)")
    run_checks()
    repo = repo_name()
    v = next_version(repo) if a.version in ("auto", "") else a.version.lstrip("v")
    if not re.fullmatch(r"\d+\.\d+\.\d+", v):
        sys.exit("[ERREUR] version au format X.Y.Z (ex : 1.0.1)")
    notes = Path(a.notes_file).read_text(encoding="utf-8") if a.notes_file else (a.notes or last_commit_subject())
    print(f"[MAJ] version {v} : {notes or '(sans notes)'}")

    set_version(v)
    out = HERE / "dist" / "maj" / f"v{v}"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    pkg = build_package(v, out)
    blob = pkg.read_bytes()
    sha = hashlib.sha256(blob).hexdigest()
    manifest = {"version": v, "url": f"https://github.com/{repo}/releases/download/v{v}/{pkg.name}",
                "sha256": sha, "min_base": a.min_base, "notes": notes, "size": len(blob)}
    if seed:
        manifest = signature.sign_manifest(manifest, seed)
    (out / "latest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[OK] paquet {pkg.name} ({len(blob) / 1e6:.1f} Mo) + latest.json -> {out}")

    if a.no_upload:
        return
    if not shutil.which("gh"):
        print("[INFO] outil GitHub (gh) absent : envoi manuel.\n"
              f"  1. Ouvre https://github.com/{repo}/releases/new?tag=v{v}\n"
              f"  2. Glisse les 2 fichiers de {out}\n  3. Clique 'Publish release'")
        return
    ensure_repo(repo)
    gh("release", "create", f"v{v}", str(pkg), str(out / "latest.json"), "--repo", repo,
       "--title", f"Montage Studio {v}", "--notes", notes or f"Montage Studio {v}")
    print(f"[OK] mise à jour {v} publiée : toutes les apps la recevront à leur prochain lancement")


if __name__ == "__main__":
    main()
