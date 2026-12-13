from parsers import *
from pathlib import Path
from zoneinfo import ZoneInfo
from hashlib import sha256
from concurrent.futures import ThreadPoolExecutor

tz = ZoneInfo("Europe/Moscow")


def now():
    return datetime.now(tz).isoformat(timespec="seconds")


def read(name):
    return json.loads(Path("data/" + name + ".json").read_text())


def collect(u):
    try:
        rows = list(adapters[u["adapter"]](fetch(u["source"]), u["source"]))
        if not rows:
            raise ValueError("Нет распознанных записей")
        for e in rows:
            if not isinstance(e.get("title"), str) or not e["title"].strip():
                raise ValueError("Пустое название")
            if e.get("unconfirmed"):
                if not e["url"].startswith("https://"):
                    e["url"] = u["source"]
                continue
            for key in ("time", "endTime"):
                if e.get(key) and clock(e[key]) != e[key]:
                    raise ValueError("Неверное время")
            date.fromisoformat(e["date"])
            if e.get("end") and date.fromisoformat(e["end"]) < date.fromisoformat(
                e["date"]
            ):
                raise ValueError("Неверные даты")
            for k in ["url", "registration", "stream"]:
                if e.get(k) and urlparse(e[k]).scheme != "https":
                    e[k] = None
        return rows, ""
    except Exception as e:
        return [], str(e)[:250]


def merge(db, u, rows, error, stamp):
    uid = u["id"]
    old = db["reports"].get(uid, {})
    notices = (
        [e for e in rows if e.get("unconfirmed")]
        if not error
        else old.get("notices", [])
    )
    rows = [e for e in rows if not e.get("unconfirmed")]
    status = "Ошибка" if error else "Работает"
    baseline = old.get("baseline", old.get("count", 0))
    if "распознанных" in error or (not error and len(rows) < baseline * 0.6):
        status = "Требует проверки"
    report = dict(
        status=status,
        count=len(rows),
        notices=notices,
        baseline=len(rows) if status == "Работает" else baseline,
        error=error,
        last=stamp if status == "Работает" else old.get("last"),
        new=0,
        changed=0,
    )
    db["reports"][uid] = report
    events = db["events"]
    pool = {k: v for k, v in events.items() if v["university"] == uid}
    seen = set()
    for e in rows:
        e = dict(e)
        e["url"] = e.get("url") or u["source"]
        key = e.pop("key", None) or (
            e["url"] if e["url"] != u["source"] else e["title"] + e["date"]
        )
        id = sha256((uid + str(key)).encode()).hexdigest()[:16]
        if id not in pool and e["url"] == u["source"]:
            matches = [
                k
                for k, v in pool.items()
                if v["title"] == e["title"]
                and k not in seen
                and v["date"] >= stamp[:10]
                and not any(
                    x["date"] == v["date"] and x["title"] == v["title"] for x in rows
                )
            ]
            if (
                len(matches) == 1
                and sum(
                    x["title"] == e["title"]
                    and not any(
                        v["date"] == x["date"] and v["title"] == x["title"]
                        for v in pool.values()
                    )
                    for x in rows
                )
                == 1
            ):
                id = matches[0]
            for k, v in pool.items():
                if v["title"] == e["title"] and v["date"] == e["date"]:
                    id = k
        if id in seen:
            continue
        seen.add(id)
        prev = pool.get(id, {})
        item = dict.fromkeys(
            "faculty programs level time end endTime format address description registration stream".split()
        )
        item.update(
            category=D,
            id=id,
            university=uid,
            name=u["name"],
            timezone="Europe/Moscow",
            first=prev.get("first", stamp),
            last=stamp,
            changed=prev.get("changed", stamp),
            status="Предстоящее",
        )
        item.update(e)
        if re.search("отмен[её]н", item["title"], re.I):
            item["status"] = "Отменено"
        if uid == "itmo" and prev and not item["time"] and prev["date"] == item["date"]:
            for k in ["time", "address", "registration"]:
                item[k] = prev[k]
        diff = {
            k: [prev.get(k), v]
            for k, v in item.items()
            if k not in ["last", "changed"] and prev.get(k) != v
        }
        if diff:
            item["changed"] = stamp
            report["changed" if prev else "new"] += 1
            db["history"].insert(0, dict(id=id, at=stamp, diff=diff if prev else {}))
        events[id] = item
    if not error:
        for k, v in pool.items():
            if k not in seen and v["date"] >= stamp[:10] and v["status"] != "Отменено":
                v["status"] = "Требует проверки"


def validate(db, universities):
    ids = {u["id"] for u in universities}
    if not ids or len(ids) != len(universities):
        raise ValueError("Ошибка в реестре")
    for key, e in db["events"].items():
        if key != e["id"] or e["university"] not in ids or not e["title"]:
            raise ValueError("Повреждённая запись")
        date.fromisoformat(e["date"])
    if any(h["id"] not in db["events"] for h in db["history"]):
        raise ValueError("В истории неизвестное событие")
    if not db["events"] or not db["reports"]:
        raise ValueError("Пустая база или нет активных сборщиков")


def main():
    path = Path("data/radar.json")
    db = read("radar") if path.exists() else dict(events={}, history=[], reports={})
    start = time.monotonic()
    db["run"] = now()
    us = [u for u in read("universities") if u["adapter"]]
    with ThreadPoolExecutor(4) as p:
        db["reports"] = {
            u["id"]: db["reports"][u["id"]] for u in us if u["id"] in db["reports"]
        }
        for u, (rows, err) in zip(us, p.map(collect, us)):
            merge(db, u, rows, err, now())
            print(u["id"], db["reports"][u["id"]])
            if db["reports"][u["id"]]["status"] != "Работает":
                print("::warning::Проверьте источник " + u["id"])
    db["seconds"] = round(time.monotonic() - start, 1)
    db["success"] = max(
        (r["last"] for r in db["reports"].values() if r["last"]), default=None
    )
    db["archive"] = [
        k for k, v in db["events"].items() if (v["end"] or v["date"]) < now()[:10]
    ]
    validate(db, read("universities"))
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(db, ensure_ascii=False, indent=2) + "\n")
    json.loads(tmp.read_text())
    tmp.replace(path)


if __name__ == "__main__":
    main()
