import json, os, datetime, urllib.request

USER = os.environ.get("GH_USER", "polarspetroll")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = os.environ.get("OUT_FILE", "data.json")

# Repos hidden from the site. Private repos never appear.
EXCLUDE = {USER, f"{USER}.github.io", "JS-Keylogger"}
# Shown first. Add the GitHub topic "featured" to any repo to feature it too.
FEATURED = ["dns-signaling-thesis", "ttc-ghost-bus", "vetvoice-ai", "payment-reconciliation"]

def api(path):
    req = urllib.request.Request("https://api.github.com" + path)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "site-sync")
    if TOKEN:
        req.add_header("Authorization", "Bearer " + TOKEN)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def build():
    user = api(f"/users/{USER}")
    repos, page = [], 1
    while True:
        batch = api(f"/users/{USER}/repos?per_page=100&type=owner&sort=pushed&page={page}")
        repos += batch
        if len(batch) < 100:
            break
        page += 1
    own = [r for r in repos if not r["fork"] and not r.get("private") and r.get("visibility", "public") == "public"]
    langs = {}
    for r in own:
        try:
            for k, v in api(f"/repos/{USER}/{r['name']}/languages").items():
                langs[k] = langs.get(k, 0) + v
        except Exception:
            pass
    total = sum(langs.values()) or 1
    items = sorted(langs.items(), key=lambda kv: -kv[1])
    top = [[k, round(v / total * 100, 1)] for k, v in items[:8]]
    rest = round(sum(v for _, v in items[8:]) / total * 100, 1)
    if rest:
        top.append(["Other", rest])

    shown = [r for r in own if r["name"] not in EXCLUDE]
    def is_feat(r):
        return r["name"] in FEATURED or "featured" in (r.get("topics") or [])
    def key(r):
        if r["name"] in FEATURED:
            return (0, FEATURED.index(r["name"]), "")
        return (1 if is_feat(r) else 2, 0, "")
    shown.sort(key=lambda r: (key(r)[0], key(r)[1], -datetime.datetime.fromisoformat(r["pushed_at"].replace("Z", "+00:00")).timestamp()))
    projects = [{"n": r["name"], "l": r.get("language") or "Other", "f": 1 if is_feat(r) else 0,
                 "d": (r.get("description") or "").strip(), "s": r["stargazers_count"]} for r in shown]

    return {
        "generated": datetime.datetime.utcnow().strftime("%Y-%m-%d"),
        "tiles": [["Public repos", len(own)], ["Stars earned", sum(r["stargazers_count"] for r in own)],
                  ["Forks", sum(r["forks_count"] for r in own)], ["Followers", user["followers"]]],
        "langs": top,
        "projects": projects,
    }

if __name__ == "__main__":
    data = build()
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1)
    print("ok", len(data["projects"]), "projects,", len(data["langs"]), "languages")
