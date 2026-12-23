"""BSM special projects: run with an optional installed HOI4 directory."""
from collections import Counter
from pathlib import Path
import re
import sys

MOD = Path(__file__).resolve().parents[1] / "bakasekai"
COMMON = MOD / "common"
SP = COMMON / "special_projects"
FIELDS = {"physics": "air", "society": "land", "engineering": "naval"}


def script(path):
    return re.sub(r"(?m)#.*$", "", path.read_text(encoding="utf-8-sig"))


def projects(folder):
    result = {}
    for path in folder.glob("*.txt"):
        data = script(path)
        for m in re.finditer(r"(?m)^((?:sp|bsm_sr)_\w+)\s*=\s*\{", data):
            name = m[1]
            depth = 1
            for brace in re.finditer("[{}]", data[m.end():]):
                depth += 1 if brace[0] == "{" else -1
                if depth == 0:
                    break
            assert depth == 0 and name not in result, name
            result[name] = data[m.end():m.end() + brace.start()]
    return result


def main():
    db = projects(SP / "projects")
    vanilla = {k for k in db if k.startswith("sp_")}
    if len(sys.argv) > 1:
        installed = projects(Path(sys.argv[1]) / "common/special_projects/projects")
        assert vanilla == set(installed), vanilla ^ set(installed)
    assert len(vanilla) == 49
    specs = {"specialization_" + v for v in FIELDS.values()}
    definitions = script(SP / "specialization/specializations.txt")
    assert set(re.findall(r"(?m)^(specialization_\w+) =", definitions)) == specs
    facilities = script(COMMON / "buildings/00_buildings.txt")
    assert Counter(re.findall(r"specialization\s*=\s*\{\s*(\w+)", facilities)) == Counter(specs)
    labels = Counter()
    for path in (MOD / "localisation/japanese").rglob("*.yml"):
        labels.update(re.findall(r"(?m)^\s*(\w+):", path.read_text(encoding="utf-8-sig", errors="replace")))
    techs = script(COMMON / "technologies/_bsm_sr_discoveries.txt")
    ids = set(re.findall(r"(?m)^  (bsm_tech_\w+) =", techs))
    assert len(ids) == 15
    graph = {}
    distribution = Counter()
    for name, body in db.items():
        field = re.search(r"\bspecialization\s*=\s*(\w+)", body)[1]
        assert field in specs, name
        distribution[field] += 1
        if name in vanilla:
            continue
        for suffix in ("", "_desc", "_completed"):
            assert labels[name + suffix] == 1, name + suffix
        group = name.split("_")[2]
        if group in FIELDS:
            assert field == "specialization_" + FIELDS[group], name
        graph[name] = set(re.findall(r"(?m)^ +has_country_flag = (\w+)_completed", body))
        tech = "bsm_tech_" + name[7:]
        if tech in ids:
            assert tech + " = 1" in body and "has_tech = " + tech in body, tech
            assert labels[tech] == labels[tech + "_desc"] == 1
        else:
            assert "bsm_sr_complete_" + name[7:] + " = yes" in body, name
    assert len(graph) == 49 and all("bsm_sr_" + k[9:] in graph for k in ids)
    done = set()
    while len(done) < len(graph):
        ready = {k for k, parents in graph.items() if parents <= done} - done
        assert ready, set(graph) - done
        done.update(ready)
    print(f"PASS vanilla={len(vanilla)} BSM={len(graph)} new_tech={len(ids)}", dict(distribution))


if __name__ == "__main__":
    main()
