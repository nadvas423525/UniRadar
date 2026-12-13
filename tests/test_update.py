from update import *
import pytest


@pytest.mark.parametrize(
    "day,result",
    [
        ("15 января 2027 года", "2027-01-15"),
        ("15.01.2027", "2027-01-15"),
        ("15 января", None),
        ("15 января, 12:00", None),
        ("15–16 января 2027", "2027-01-15"),
    ],
)
def test_date(day, result):
    assert dates(day)[0] == result
    assert clock("15 января, 12:00") == "12:00"
    assert dates("15–16 января 2027")[1] == "2027-01-16"


def test_table():
    assert [
        e["date"]
        for e in smtu(
            BeautifulSoup(Path("tests/schedule.html").read_text(), "html.parser"), ""
        )
    ] == ["2026-12-25", "2027-01-25"]


def test_merge():
    db = dict(events={}, reports={}, history=[])

    def run(rows, error=""):
        merge(db, read("universities")[0], rows, error, "2026-12-13")

    e = dict(date="2026-12-20", title="Встреча", key="abc")
    run([e, e])
    run([], "Ошибка")
    assert len(db["events"]) == 1 and len(db["history"]) == 1
    run([dict(e, date="2027-01-01", time="12:30")])
    assert "date" in db["history"][0]["diff"]
    run([dict(e, title="Встреча отменена")])
    assert list(db["events"].values())[0]["status"] == "Отменено"


def test_guap():
    html = '<article><p class="h6">Институт</p><time datetime="2027-01-22"></time><p class="text-muted mb-4">16:00 МСК · Очно</p><p class="text-break">Адрес</p><p class="text-body">Бакалавриат</p></article>'
    row = next(guap(BeautifulSoup(html, "html.parser"), ""))
    assert row["time"] == "16:00" and row["faculty"] == "Институт"


def test_snapshot():
    db = read("radar")
    validate(db, read("universities"))
    db["events"].clear()
    with pytest.raises(ValueError):
        validate(db, read("universities"))


def test_outage_and_recovery(tmp_path, monkeypatch):
    import update

    us = read("universities")
    db = read("radar")
    monkeypatch.chdir(tmp_path)
    Path("data").mkdir()
    for k, obj in [("universities", us), ("radar", db)]:
        Path("data/" + k + ".json").write_text(json.dumps(obj))

    def fail(url):
        raise TimeoutError("Таймаут")

    monkeypatch.setattr(update, "fetch", fail)
    update.main()
    offline = read("radar")
    for key in ("success", "events", "history"):
        assert offline[key] == db[key]
    assert all(r["status"] == "Ошибка" for r in offline["reports"].values())
    monkeypatch.setattr(
        update, "fetch", lambda url: BeautifulSoup("<html/>", "html.parser")
    )
    update.main()
    assert read("radar")["events"] == db["events"]


def test_drop_and_recovery():
    u = read("universities")[1]
    db = dict(events={}, history=[], reports={})
    rows = [dict(title=str(i), date="2027-01-02") for i in range(10)]
    for n in (10, 2, 2, 10):
        merge(db, u, rows[:n], "", "2026-12-01")
        assert len(db["events"]) == 10
        assert db["reports"][u["id"]]["status"] == (
            "Работает" if n == 10 else "Требует проверки"
        )


def test_moved_table_row():
    u = read("universities")[1]
    db = dict(events={}, history=[], reports={})
    for d in ("2026-12-31", "2027-01-01", "2027-01-01"):
        merge(db, u, [dict(title="ДОД", date=d)], "", "2026-12-01")
    assert len(db["events"]) == 1 and len(db["history"]) == 2


def test_poly():
    html = '<section class="od-group"><h3 class="od-month">Январь 2027</h3><article class="od-card"><p class="od-meta">23 января · 14:00 · очно</p><h4 class="od-card-title">Инженерно-строительный институт</h4></article></section>'
    result = next(spbpu(BeautifulSoup(html, "html.parser"), ""))
    assert result["date"] == "2027-01-23" and result["time"] == "14:00"
    assert next(
        spbpu(
            BeautifulSoup(html.replace("23 января", "День уточняется"), "html.parser"),
            "",
        )
    )["unconfirmed"]


def test_herzen():
    html = "<div><h1>День открытых дверей в Герценовском! 21 января (четверг) 2027 года</h1>16:00 - 18:00</div>"
    result = next(herzen(BeautifulSoup(html, "html.parser"), ""))
    assert result["date"] == "2027-01-21" and result["endTime"] == "18:00"


def test_unknown_year():
    db = dict(events={}, history=[], reports={})
    u = next(u for u in read("universities") if u["id"] == "ume")

    def run(day):
        html = (
            '<div class="app-section__content"><p>Приглашаем '
            + day
            + " в 12:00 (мск) на День открытых дверей университета и колледжа</p></div>"
        )
        merge(
            db,
            u,
            list(ume(BeautifulSoup(html, "html.parser"), u["source"])),
            "",
            "2026-12-13",
        )

    run("17 января")
    assert db["reports"]["ume"]["notices"] and not db["events"]
    merge(db, u, [], "Ошибка", "2026-12-14")
    assert db["reports"]["ume"]["notices"]
    run("17 января 2027")
    assert not db["reports"]["ume"]["notices"] and len(db["events"]) == 1


def test_other_sources():
    def parse(fn, html):
        return next(fn(BeautifulSoup(html, "html.parser"), "https://example.org/"))

    assert (
        parse(
            pgups,
            '<div id="content-col">День открытых дверей Время проведения: 15 ноября 2026 в 12:00 Место проведения: Санкт-Петербург Для участия</div>',
        )["date"]
        == "2026-11-15"
    )
    assert (
        parse(
            sutd,
            '<h3><a href="/news/">День открытых дверей</a></h3><p class="note">4 декабря 2026 года в 17:00 состоится встреча</p>',
        )["date"]
        == "2026-12-04"
    )
    assert parse(
        guga,
        '<div class="main_news_block"><a href="/news/">День открытых дверей</a><p class="main_news_text">28 января в 15:00</p></div>',
    )["unconfirmed"]
    assert parse(
        ranepa,
        '<div class="elementor-widget-wrap"><a href="/dod/">День открытых дверей</a>26 января в 16:00</div>',
    )["unconfirmed"]


def test_new_post_reschedule_and_repeat(monkeypatch):
    import update

    db = dict(events={}, history=[], reports={})
    u = next(u for u in read("universities") if u["id"] == "guga")

    def check(content):
        html = "".join(
            f'<div class="main_news_block"><a href="/news/{key}/">День открытых дверей {key}</a><p class="main_news_text">{body}</p></div>'
            for key, body in content.items()
        )
        monkeypatch.setattr(
            update, "fetch", lambda url: BeautifulSoup(html, "html.parser")
        )
        rows, err = collect(u)
        assert not err
        merge(db, u, rows, err, "2026-12-13")

    posts = {"a": "28 января в 15:00"}
    check(posts)
    assert not db["events"]
    posts["a"] = "28 января 2027 в 15:00"
    check(posts)
    first = next(iter(db["events"]))
    posts.update(a="29.01.2027 в 18:30", b="4 февраля 2027")
    check(posts)
    check(posts)
    assert len(db["events"]) == 2 and len(db["history"]) == 3
    assert db["events"][first]["date"] == "2027-01-29"
    assert db["events"][first]["time"] == "18:30"
    assert any(
        h["diff"].get("date") == ["2027-01-28", "2027-01-29"] for h in db["history"]
    )


def test_sut(monkeypatch):
    import parsers

    page = BeautifulSoup(
        '<a href="/bonchnews/abitur/report"><span class="date">8 декабря 2026</span><span class="bltext">В СПбГУТ прошел День открытых дверей</span></a>',
        "html.parser",
    )

    def parse(text):
        article = BeautifulSoup(
            '<span class="vt291">8 декабря 2026</span><div class="vt4">'
            + text
            + "</div>",
            "html.parser",
        )
        monkeypatch.setattr(parsers, "fetch", lambda url: article)
        return list(sut(page, "https://priem.sut.ru/"))

    assert not parse("В СПбГУТ прошел День открытых дверей")
    assert (
        parse("День открытых дверей состоится 22 января.")[0]["unconfirmed"]
        == "22 января"
    )
    assert (
        parse(
            "Следующий, заключительный в этом учебном году, общеуниверситетский День открытых дверей состоится 22 января. Информация по поступлению в 2027 году."
        )[0]["date"]
        == "2027-01-22"
    )
    assert (
        parse("День открытых дверей пройдёт 24 января 2027 года в 16:00")[0]["time"]
        == "16:00"
    )
