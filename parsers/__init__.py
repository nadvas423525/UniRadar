import re, json, time, requests
from bs4 import BeautifulSoup
from urllib.robotparser import RobotFileParser
from urllib.parse import urljoin, urlparse
from datetime import datetime, date
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


def fetch(url, raw=False):
    agent = "UniRadar"
    session = requests.Session()
    session.headers.update({"User-Agent": agent})
    session.mount(
        "https://",
        HTTPAdapter(
            max_retries=Retry(
                total=1,
                status_forcelist=[502, 503, 504],
                respect_retry_after_header=False,
            )
        ),
    )

    def get(u):
        r = session.get(u, timeout=18, allow_redirects=False)
        if r.is_redirect:
            raise ValueError("Перенаправление")
        return r

    r = get(urljoin(url, "/robots.txt"))
    if r.status_code != 404:
        r.raise_for_status()
        rules = RobotFileParser()
        rules.parse(r.text.splitlines())
        if not rules.can_fetch(agent, url):
            raise ValueError("Запрет robots.txt")
        time.sleep(max(1, rules.crawl_delay(agent) or 0))
    r = get(url)
    r.raise_for_status()
    if raw:
        return r.content.decode("utf8")
    return BeautifulSoup(r.content.decode("utf8"), "html.parser")


months = "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split()


def dates(s):
    m = re.search(
        r"\b(\d{1,2})(?:\s*[-–—]\s*(\d{1,2}))?[. ]("
        + "|".join(months)
        + r"|\d{2})[. ](20\d\d)\b",
        s.lower(),
    )
    if not m:
        return None, None
    a, b, c, y = m.groups()

    def make(d):
        return date(
            int(y), int(c) if c.isdigit() else months.index(c) + 1, int(d)
        ).isoformat()

    return make(a), make(b) if b else None


def clock(s):
    m = re.search(r"\b([01]?\d|2[0-3]):[0-5]\d\b", s)
    return m[0].zfill(5) if m else None


def txt(a):
    return " ".join(a.get_text(" ", strip=True).split())


def link(a, base):
    x = a.select_one("a[href]")
    if x and x["href"].strip().startswith(("https://", "/")):
        return urljoin(base, x["href"])


D = "День открытых дверей"


def event(day, title=D, **extra):
    start, end = dates(day)
    return dict(date=start, end=end, title=title, **extra)


def itmo(s, url):
    for a in json.loads(s.select_one("#__NEXT_DATA__").string)["props"]["pageProps"][
        "events"
    ]:
        if not re.search(
            "открытых двер|абитуриент|поступлен|презентация программ", a["name"], re.I
        ):
            continue

        def dt(k):
            return datetime.strptime(a[k], "%m/%d/%Y").date().isoformat()

        u = a["site"]
        title = a["name"]
        fac = re.search("Факультет.*", title, re.I)
        row = dict(
            key=a["id"],
            date=dt("dateBegin"),
            end=dt("dateEnd") if a.get("dateEnd") else None,
            title=title,
            category=a["typeName"],
            url=u,
            faculty=fac[0] if fac else None,
            description=a.get("preview"),
            format={"ONLINE": "Онлайн", "OFFLINE": "Очно"}.get(a["formatType"]),
            level="Бакалавриат" if "бакалавр" in str(a["targetGroupList"]) else None,
        )
        if re.fullmatch("https://itmo.events/events/[0-9]+", u):
            try:
                info = txt(fetch(u)).split("О событии")[0]
                m = re.search(r"(\d\d:\d\d) • (.*?) Войти для регистрации", info)
                if m:
                    row.update(time=clock(m[1]), address=m[2], registration=u)
            except Exception as e:
                print("ИТМО, подробности", e)
        yield row


def smtu(s, url):
    for r in s.select("tr:has(td.event-name)"):
        f = txt(r.select_one(".event-name")).split("Корабел фест")[0].strip()
        for cell in r.select(".date-cell"):
            for d in re.findall(r"\d\d\.\d\d\.20\d\d", txt(cell)):
                yield event(
                    d,
                    D + " · " + f if not f.startswith("День") else f,
                    faculty=f if not f.startswith("День") else None,
                )


def spmi(s, url):
    info = txt(s)

    def when(k):
        m = re.search(
            "Время начала Дней открытых дверей " + k + r"\s*[-–]\s*(\d\d:\d\d)", info
        )
        return m[1] if m else None

    for r in s.select("tr"):
        cells = [txt(c) for c in r.select("td")]
        if not cells or not re.fullmatch(r"\d\d\.\d\d\.20\d\d", cells[0]):
            continue
        if len(cells) == 1:
            yield event(
                cells[0],
                time=when("Университета"),
                address=(
                    info.split("Адрес: ")[1].split(" Проезд:")[0][:140]
                    if "Адрес: " in info
                    else None
                ),
                format="Очно",
            )
        elif len(cells) >= 3 and cells[1]:
            yield event(
                cells[0],
                D + " · " + cells[1],
                faculty=cells[1],
                time=when("факультетов"),
                address=cells[3] if len(cells) > 3 else None,
            )


def spbu(s, url):
    for r in s.select("tr"):
        c = r.select("td")
        if len(c) != 7:
            continue
        d, t, l, p, a, _, _ = map(txt, c)
        stream = link(c[5], url)
        reg = link(c[6], url)
        if dates(d)[0]:
            yield event(
                d,
                D + " · " + p,
                time=clock(t),
                level=l,
                programs=p,
                address=a,
                stream=stream,
                registration=reg,
                format="Смешанный" if stream and a.startswith("г.") else None,
            )


def etu(s, url):
    for a in s.select('a.news-preview-link[href*="/sobytiya/"]'):
        info = txt(a.find_parent(class_="col-sm-6") or a)
        if "открытых дверей" in info.lower() and not dates(info)[0]:
            if not re.search("прош[её]л|состоялся", info, re.I):
                yield from announcement(txt(a), info, urljoin(url, a["href"]))
        if dates(info)[0] and "открытых дверей" in info.lower():
            yield event(
                info,
                txt(a),
                url=urljoin(url, a["href"]),
                time=clock(info),
                format=(
                    "Очно"
                    if "очный формат" in info
                    else "Онлайн" if "онлайн" in info else None
                ),
            )


def hse(s, url):
    for g in s.select(".ann-cards__group"):
        day = txt(g.h2)
        for item in g.select(".ann-cards__item"):
            title = txt(item.h3)
            if not re.search(
                "открытых двер|школа|абитуриент|вебинар|поступлен|презентаци",
                title,
                re.I,
            ):
                continue
            if not dates(day)[0]:
                if "открытых двер" in title.lower():
                    yield notice(title, day, link(item.h3, url) or url)
                continue
            period = re.search(r"(\d\d)\.(\d\d) — (\d\d)\.\2", txt(item))
            row = event(
                day,
                title,
                key=item["data-id"],
                category=D if "открытых двер" in title.lower() else "Для абитуриентов",
                url=link(item.h3, url),
                time=clock(txt(item)),
                format="Смешанный" if "Очно и онлайн" in txt(item) else None,
            )
            if period and row["date"].endswith(period[2] + "-" + period[1]):
                row["end"] = row["date"][:-2] + period[3]
            yield row


def guap(s, url):
    for a in s.select("article:has(time)"):
        info = txt(a.select_one("p.text-muted.mb-4"))
        faculty = txt(a.select_one(".h6")) if a.select_one(".h6") else None
        location = a.select_one(".text-break")
        level = txt(a.select_one(".text-body"))
        reg = a.select_one('a[aria-label^="Зарегистрироваться"]')
        yield dict(
            date=a.time["datetime"],
            title=D + " · " + (faculty or level),
            faculty=faculty,
            time=clock(info),
            level=level,
            format=(
                "Смешанный" if "Очно/онлайн" in info else info.split("·")[-1].strip()
            ),
            address=location.get_text(strip=True)
            .replace("ГУАП поступающим", "")
            .strip()
            or None,
            registration=reg["href"] if reg else None,
            status="Завершено" if "Мероприятие завершено" in txt(a) else "Предстоящее",
        )


def gasu(s, url):
    for a in s.select(".card li"):
        if not dates(txt(a))[0]:
            continue
        block = a.find_parent(class_="card")
        faculty = txt(block.find_previous(class_="card"))
        address = txt(block).split("по адресу: ")[-1].split(txt(block.li))[0].strip()
        yield event(
            txt(a),
            D + " · " + faculty,
            faculty=faculty,
            format="Очно" if "очном формате" in txt(block) else None,
            address=address if "по адресу:" in txt(block) else None,
            time=clock(txt(a).replace(".", ":")),
        )


def bstu(s, url):
    for a in s.select(".lpc-qa-2__item"):
        t = txt(a)
        if dates(t)[0] and "открытых дверей" in t.lower():
            m = re.search(
                r"(\d\d:\d\d) — начало мероприятия; (\d\d:\d\d) — окончание", t
            )
            yield event(
                t,
                time=m[1] if m else None,
                endTime=m[2] if m else None,
                format="Смешанный" if "онлайн+очно" in t else None,
                registration=link(a, url) if "Регистрация" in t else None,
            )


def gup(s, url):
    src = s.select_one('script[src^="/enroll/help/dod/script.js"]')["src"]
    data = fetch(urljoin(url, src), raw=True)
    schedule = data.split("var EVENTS = [")[1].split("];")[0]
    addr = re.search(r'var ADDR = "([^"]+)"', data)
    for entry in re.findall(r"\{([^{}]+)\}", schedule):
        obj = dict(re.findall(r'(\w+):\s*"([^"]+)"', entry))
        online = obj["fmt"] == "on"
        yield dict(
            date=obj["date"],
            title=D + " · " + obj["theme"],
            time=clock(obj["start"]),
            endTime=clock(obj["end"]),
            format="Онлайн" if online else "Очно",
            address=addr[1] if addr and not online else None,
            description=obj.get("who"),
            registration=obj.get("reg"),
        )


adapters = {
    fn.__name__: fn for fn in (itmo, spmi, smtu, spbu, etu, hse, guap, gasu, bstu, gup)
}


# These announcements lack a confirmed year or day. Keep them out of the calendar.
def notice(title, when, url):
    return dict(title=title, unconfirmed=when, url=url)


def registration(block):
    return next(
        (
            a["href"]
            for a in block.select('a[href^="https://"]')
            if "регистр" in txt(a).lower()
        ),
        None,
    )


def spbpu(s, url):
    for group in s.select(".od-group"):
        month = txt(group.select_one(".od-month"))
        year = re.search(r"\b20\d\d\b", month)
        for card in group.select(".od-card"):
            meta = txt(card.select_one(".od-meta"))
            faculty = txt(card.select_one(".od-card-title"))
            sub = card.select_one(".od-sub")
            topic = txt(sub) if sub else ""
            title = " · ".join(filter(None, [D, faculty, topic]))
            day = meta.split("·")[0].strip()
            date_text = day + " " + (year[0] if year else "")
            if not dates(date_text)[0]:
                yield notice(title, month + " · " + meta, url)
                continue
            place = card.select_one(".od-place")
            times = re.findall(r"\d{1,2}:\d{2}", meta)
            yield event(
                date_text,
                title,
                faculty=faculty,
                programs=topic or None,
                time=clock(meta) if "/" not in meta else None,
                endTime=(
                    clock(times[1])
                    if len(times) == 2 and re.search(r"\d\s*[–-]\s*\d", meta)
                    else None
                ),
                description=meta,
                level="Магистратура" if "магистр" in topic.lower() else None,
                address=txt(place) if place else None,
                registration=registration(card),
                format=(
                    "Онлайн" if "онлайн" in meta else "Очно" if "очно" in meta else None
                ),
            )


def herzen(s, url):
    for h in s.select("h1"):
        if "открытых дверей" not in txt(h).lower():
            continue
        day = re.sub(r"\s*\([^)]*\)\s*", " ", txt(h))
        info = txt(h.parent)
        hours = re.search(r"(\d\d:\d\d)\s*[-–]\s*(\d\d:\d\d)", info)
        address = re.search(r"ГДЕ:\s*(.*?)\s*\(", info)
        if not dates(day)[0]:
            yield notice(D, day, url)
        if dates(day)[0]:
            yield event(
                day,
                time=hours[1] if hours else None,
                endTime=hours[2] if hours else None,
                format="Очно" if address else None,
                address=address[1] if address else None,
                registration=registration(h.parent),
            )


def pgups(s, url):
    block = s.select_one("#content-col")
    info = txt(block)
    if "открытых дверей" not in info.lower():
        return
    when = re.search(r"Время проведения:\s*(.{1,55}?) Место проведения:", info)
    address = re.search(r"Место проведения:\s*(.+?) Для участия", info)
    if when and not dates(when[1])[0]:
        yield notice(D, when[1], url)
    if when and dates(when[1])[0]:
        yield event(
            when[1],
            time=clock(when[1]),
            address=address[1] if address else None,
            format="Очно" if address else None,
            registration=registration(block),
        )


def sutd(s, url):
    for a in s.select("h3 a[href]"):
        p = a.parent.find_next_sibling("p", class_="note")
        if not p or "дверей" not in txt(a).lower():
            continue
        info = txt(p)
        if dates(info)[0] and re.search(
            "состоится|приглашаем|пройд[её]т|жд[её]м", info, re.I
        ):
            yield event(info, txt(a), url=urljoin(url, a["href"]), time=clock(info))
        elif not dates(info)[0] and re.search(
            "состоится|приглашаем|пройд[её]т|жд[её]м", info, re.I
        ):
            yield from announcement(txt(a), info, urljoin(url, a["href"]))


def announcement(title, info, url):
    # Only use a date in the announcement body, never its publication timestamp.
    match = re.search(
        r"\b(?:\d{1,2}(?:[–-]\d{1,2})?\s+(?:"
        + "|".join(months)
        + r")(?:\s+20\d\d)?|\d{2}\.\d{2}\.20\d\d)\b",
        info,
        re.I,
    )
    if not match:
        yield notice(title, "Дата пока не указана", url)
        return
    when = match[0]
    t = re.match(
        r"(?:\s*г(?:ода|\.)?)?[,\s]*(?:в\s*)?([0-2]?\d[:.]\d{2})\b",
        info[match.end() :],
        re.I,
    )
    start = clock(t[1].replace(".", ":")) if t else None
    if not dates(when)[0]:
        yield notice(title, when + (" в " + start if start else ""), url)
        return
    yield event(
        when,
        title,
        url=url,
        time=start,
        format="Онлайн" if "онлайн" in info.lower() else None,
    )


def ranepa(s, url):
    seen = set()
    for a in s.select(".elementor-widget-wrap a[href]"):
        title = txt(a)
        if "открытых дверей" not in title.lower() or a["href"] in seen:
            continue
        block = a.find_parent(class_="elementor-widget-wrap")
        if not block or len(txt(block)) > 400:
            continue
        for row in announcement(title, txt(block), urljoin(url, a["href"])):
            seen.add(a["href"])
            yield row


def guga(s, url):
    for card in s.select(".main_news_block"):
        for a in card.select("a[href]"):
            if "открытых дверей" in txt(a).lower():
                yield from announcement(
                    txt(a),
                    txt(card.select_one(".main_news_text")),
                    urljoin(url, a["href"]),
                )


def ume(s, url):
    for block in s.select(".app-section__content"):
        if not block.p:
            continue
        info = txt(block.p)
        if "на день открытых дверей" not in info.lower():
            continue
        title = D + (
            " · Юридический институт"
            if "Юридического института" in info
            else " · Университет и колледж"
        )
        if "онлайн" in info.lower():
            title += " · Онлайн"
        yield from announcement(title, info, url)


adapters.update(
    {f.__name__: f for f in (spbpu, herzen, pgups, sutd, ranepa, guga, ume)}
)


def sut_article(page, url):
    body = page.select_one(".vt4")
    if not body:
        return
    info = txt(body)
    published = page.select_one(".vt291")
    stamp = dates(txt(published))[0] if published else None
    pattern = (
        r"день открытых дверей\s+(?:состоится|пройд[её]т)\s+(\d{1,2}\s+(?:"
        + "|".join(months)
        + r")(?:\s+20\d\d)?)(?:\s+(?:года\s+)?в\s+(\d{1,2}:\d{2}))?"
    )
    m = re.search(pattern, info, re.I)
    if not m:
        return
    day = m[1]
    description = None
    if not dates(day)[0]:
        # Only infer January for an explicitly upcoming event in this school year.
        context = info[max(0, m.start() - 120) : m.start()].lower()
        if (
            stamp
            and stamp[5:7] == "12"
            and day.lower().endswith("января")
            and "следующий" in context
            and "в этом учебном году" in context
            and re.search(
                r"поступлению в " + str(int(stamp[:4]) + 1) + r" году", info, re.I
            )
        ):
            day += " " + str(int(stamp[:4]) + 1)
            description = "Год определён по декабрьскому анонсу следующей встречи в этом учебном году и упоминанию приёмной кампании. Время уточняйте у вуза."
        else:
            yield notice(D, day, url)
            return
    yield event(
        day,
        D,
        url=url,
        time=clock(m[2] or ""),
        description=description,
        registration=registration(body),
    )


def sut(s, url):
    articles = []
    for a in s.select('a[href^="/bonchnews/"]'):
        title = a.select_one(".bltext") or a
        if "открытых дверей" in txt(title).lower():
            articles.append(urljoin(url, a["href"]))
    for article in list(dict.fromkeys(articles))[:4]:
        yield from sut_article(fetch(article), article)


adapters["sut"] = sut
