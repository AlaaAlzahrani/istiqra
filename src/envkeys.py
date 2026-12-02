"""API keys live in the project's .env (git-ignored). One reader for every key.   .env example:
    OPENALEX_API_KEY=...
    ANTHROPIC_API_KEY=..."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def read(name):
    """Returns (value, source). Looks in .env, .env.txt (Windows can hide the extension), then the environment."""
    for fn in (".env", ".env.txt"):
        p = os.path.join(ROOT, fn)
        if not os.path.exists(p): continue
        for line in open(p, encoding="utf-8-sig", errors="ignore"):          # utf-8-sig strips Notepad's invisible BOM
            line = line.strip()
            if line.lower().startswith("export "): line = line[7:].strip()
            if "=" not in line or line.startswith("#"): continue
            k, v = line.split("=", 1)
            if k.strip().upper() == name.upper():
                v = v.split(" #")[0].strip().strip('"').strip("'").strip()
                if v: return v, fn
    v = os.environ.get(name, "").strip()
    return (v, "environment variable") if v else ("", "")

def get(name, where_to_get):
    """Key from .env/environment; if missing, ask once (visible input) and save it to .env."""
    v, src = read(name)
    if v:
        print("Using %s from %s (%s...%s)" % (name, src, v[:4], v[-3:])); return v
    v = input("No %s found in %s. Paste it (%s) and press Enter: " % (name, os.path.join(ROOT, ".env"), where_to_get)).strip()
    with open(os.path.join(ROOT, ".env"), "a", encoding="utf-8") as f: f.write("\n%s=%s\n" % (name, v))
    print("Saved to .env (git-ignored). Delete that line to remove it.")
    return v
