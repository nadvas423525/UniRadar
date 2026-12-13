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
