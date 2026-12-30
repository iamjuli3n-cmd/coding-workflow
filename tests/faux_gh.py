"""Remplace `gh` dans les tests : garde les issues dans un fichier, sans Internet."""

import json
import sys
from pathlib import Path

ICI = Path(sys.argv[1])
arguments = sys.argv[2:]
fichier = ICI / "github.json"
if (ICI / "coupure").exists():
    sys.exit("error connecting to api.github.com")
vide = {"etiquettes": [], "issues": [], "appels": []}
donnees = json.loads(fichier.read_text(encoding="utf-8")) if fichier.exists() else vide


def option(nom: str) -> list[str]:
    return [arguments[i + 1] for i, x in enumerate(arguments) if x == nom]


assert option("-R") == ["moi/essai"]
sys.stdin.reconfigure(encoding="utf-8")
sys.stdout.reconfigure(encoding="utf-8")
genre, action = arguments[:2]
donnees["appels"].append(f"{genre} {action}")
if genre == "pr":
    prs = donnees.setdefault("prs", [])
    if action == "create":
        prs.append(
            {
                "url": f"https://github.com/moi/essai/pull/{len(prs) + 1}",
                "head": option("--head")[0],
                "base": option("--base")[0],
                "body": sys.stdin.read(),
                "state": "OPEN",
            }
        )
        print(prs[-1]["url"])
    elif action == "list":
        print(
            json.dumps([x for x in prs if x["head"] in option("--head") and x["state"] == "OPEN"])
        )
    elif action == "view":
        print(json.dumps(next(x for x in prs if x["url"] == arguments[2])))
    elif (ICI / "ci.json").exists():
        reponses = json.loads((ICI / "ci.json").read_text(encoding="utf-8"))
        print(json.dumps([{"bucket": reponses[0]}]))
        (ICI / "ci.json").write_text(json.dumps(reponses[1:] or reponses), encoding="utf-8")
        sys.exit(8 if reponses[0] == "pending" else reponses[0] == "fail")
    else:
        sys.exit("no checks reported")
elif genre == "label" and action == "list":
    print(json.dumps([{"name": x} for x in donnees["etiquettes"]]))
elif genre == "label":
    donnees["etiquettes"].append(arguments[2])
elif action == "list":
    print(
        json.dumps([x | {"labels": [{"name": y} for y in x["labels"]]} for x in donnees["issues"]])
    )
elif action == "create":
    assert set(option("--label")) <= set(donnees["etiquettes"])
    issue = {
        "number": len(donnees["issues"]) + 11,
        "title": option("--title")[0],
        "body": sys.stdin.read(),
        "state": "OPEN",
        "labels": option("--label"),
        "comments": [],
    }
    donnees["issues"].append(issue)
    print(f"https://github.com/moi/essai/issues/{issue['number']}")
else:
    issue = next(x for x in donnees["issues"] if x["number"] == int(arguments[2]))
    if action == "comment":
        issue["comments"].append(sys.stdin.read())
    elif action in ("close", "reopen"):
        issue["state"] = "CLOSED" if action == "close" else "OPEN"
    elif action == "edit":
        assert set(option("--add-label")) <= set(donnees["etiquettes"])
        gardees = [x for x in issue["labels"] if x not in option("--remove-label")]
        issue["labels"] = gardees + option("--add-label")
        if option("--title"):
            issue["title"], issue["body"] = option("--title")[0], sys.stdin.read()
fichier.write_text(json.dumps(donnees), encoding="utf-8")
