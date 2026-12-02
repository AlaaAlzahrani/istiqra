"""API keys live in the project's .env file (git-ignored), one per line:
    OPENALEX_API_KEY=...
    ANTHROPIC_API_KEY=..."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FILE = os.path.join(ROOT, ".env")


def read(name):
    """Returns (value, where it came from). Looks in .env, .env.txt, then the environment."""
    for filename in (".env", ".env.txt"):          # Windows hides extensions, so .env is often saved as .env.txt
        path = os.path.join(ROOT, filename)
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8-sig", errors="ignore") as f:     # utf-8-sig drops the BOM Notepad adds
            lines = [line.strip() for line in f]
        for line in lines:
            if line.lower().startswith("export "):
                line = line[7:].strip()
            if "=" not in line or line.startswith("#"):
                continue
            key, value = line.split("=", 1)
            if key.strip().upper() != name.upper():
                continue
            value = value.split(" #")[0].strip().strip('"').strip("'").strip()
            if value:
                return value, filename
    value = os.environ.get(name, "").strip()
    return (value, "environment variable") if value else ("", "")


def get(name, where_to_get):
    """The key from .env or the environment. If missing, ask once and append it to .env."""
    value, source = read(name)
    if value:
        print("Using %s from %s (%s...%s)" % (name, source, value[:4], value[-3:]))
        return value
    value = input("No %s found in %s. Paste it (%s) and press Enter: " % (name, ENV_FILE, where_to_get)).strip()
    with open(ENV_FILE, "a", encoding="utf-8") as f:
        f.write("\n%s=%s\n" % (name, value))
    print("Saved to .env (git-ignored). Delete that line to remove it.")
    return value
