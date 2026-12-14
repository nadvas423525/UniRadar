import { useState as state, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  Radar as Logo,
  LayoutDashboard,
  CalendarDays,
  CalendarRange,
  GraduationCap,
  Heart,
  History,
  Activity,
  Settings,
  PanelLeft,
  Bell,
  Sun,
  Moon,
  ChevronLeft,
  ChevronRight,
  MapPin,
  Clock,
  ArrowUpRight,
  ArrowRight,
  Sparkles,
  Bookmark,
  Menu,
  X,
  Search,
  CalendarPlus,
  Landmark,
} from "lucide-react";
import {
  type Radar,
  type University,
  type EventItem as E,
  iso,
  add,
  human,
  stamp,
  calendar,
  download,
  local,
} from "./model";
import "./style.css";
const names = [
  "Главная",
  "Все мероприятия",
  "Календарь",
  "Университеты",
  "Избранное",
  "История изменений",
  "Состояние системы",
  "Настройки",
  "Уведомления",
];
const icons = [
  LayoutDashboard,
  CalendarRange,
  CalendarDays,
  GraduationCap,
  Heart,
  History,
  Activity,
  Settings,
];
const fields = {
  name: "Вуз",
  format: "Формат",
  faculty: "Факультет",
  programs: "Программа",
  level: "Уровень",
  category: "Категория",
  status: "Статус",
};
const labels: Record<string, string> = {
  ...fields,
  title: "Название",
  date: "Дата",
  time: "Время",
  address: "Адрес",
  registration: "Регистрация",
  end: "Окончание",
  stream: "Трансляция",
  description: "Описание",
  url: "Источник",
  endTime: "Время окончания",
};
const defaults = {
  fav: [] as string[],
  light: false,
  local: false,
  read: "",
  subjects: "Русский язык, профильная математика, информатика",
  topics:
    "программной инженерии, программная инженерия, информатик, информационн, искусственн, вычислительн, цифровых",
  filters: {} as Record<string, string>,
};
function prefs(value: unknown): typeof defaults {
  if (!value || typeof value !== "object") throw Error();
  const x = { ...defaults, ...value };
  if (
    !Array.isArray(x.fav) ||
    x.fav.some((v) => typeof v !== "string") ||
    !x.filters ||
    typeof x.filters !== "object" ||
    Array.isArray(x.filters) ||
    Object.values(x.filters).some((v) => typeof v !== "string") ||
    [x.topics, x.read, x.subjects].some((v) => typeof v !== "string") ||
    typeof x.local !== "boolean" ||
    typeof x.light !== "boolean"
  )
    throw Error();
  return x;
}
function App({ db, us }: { db: Radar; us: University[] }) {
  const route = () =>
    /^#[0-8]$/.test(location.hash) ? Number(location.hash.slice(1)) : 0;
  const [page, go] = state(route),
    [fold, toggle] = state(false),
    [mobile, open] = state(false),
    [selected, show] = state<E>(),
    [p, set] = state<typeof defaults>(() => {
      try {
        return prefs(JSON.parse(localStorage.radar || "{}"));
      } catch {
        return defaults;
      }
    });
  const [memoryOnly, setMemory] = state(false);
  const [q, query] = state(""),
    [uni, select] = state(""),
    [kind, change] = state(""),
    [when, since] = state(""),
    [tab, choose] = state(0),
    [mode, range] = state("Месяц");
  const [now, tick] = state(Date.now()),
    today = iso(new Date(now + 10800000)),
    [day, pick] = state(today);
  useEffect(() => {
    const on = () => {
      range("Месяц");
      change("");
      since("");
      if (route() !== 3) filterNotices(false);
      go(route());
      open(false);
      select("");
      query("");
      window.scrollTo(0, 0);
    };
    window.onhashchange = on;
    const t = setInterval(() => tick(Date.now()), 60000);
    return () => clearInterval(t);
  }, []);
  useEffect(() => {
    try {
      localStorage.radar = JSON.stringify(p);
      setMemory(false);
    } catch {
      setMemory(true);
    }
    document.body.className = p.light ? "light" : "";
  }, [p]);
  const f = p.filters,
    filter = (key: string, v: string) =>
      set({ ...p, filters: { ...f, [key]: v } });
  const fav = (id: string) => p.fav.includes(id);
  const save = (id: string) => {
    const Icon = id.length === 16 ? Bookmark : Heart;
    return (
      <button
        title={fav(id) ? "Убрать из избранного" : "В избранное"}
        className={fav(id) ? "active" : ""}
        onClick={() =>
          set({
            ...p,
            fav: fav(id) ? p.fav.filter((x) => x !== id) : [...p.fav, id],
          })
        }
      >
        <Icon fill={fav(id) ? "currentColor" : "none"} />
      </button>
    );
  };
  const all = Object.values(db.events)
    .map((e) => ({
      ...e,
      status:
        (e.end || e.date) < today && e.status !== "Отменено"
          ? "Завершено"
          : e.status === "Предстоящее" &&
              e.date === today &&
              e.time &&
              Date.parse(e.date + "T" + e.time + ":00+03:00") <= now
            ? e.endTime &&
              Date.parse(e.date + "T" + e.endTime + ":00+03:00") <= now
              ? "Завершено"
              : "Время начала прошло"
            : e.status,
    }))
    .sort((a, b) =>
      (a.date + (a.time || "99")).localeCompare(b.date + (b.time || "99")),
    );
  const detail = selected && all.find((e) => e.id === selected.id);
  const future = all.filter(
      (e) =>
        !["Завершено", "Отменено", "Время начала прошло"].includes(e.status),
    ),
    week = future.filter((e) => e.date < add(today, 7)),
    recent = future.filter((e) => now - Date.parse(e.first) < 86400000);
  const home = future.filter(
    (e) => !e.level || /бакалавр|специалитет/i.test(e.level),
  );
  const reports = Object.values(db.reports),
    good = reports.filter((r) => r.status === "Работает").length,
    stale = !db.success || now - Date.parse(db.success) > 7200000;
  const near = (e: E) => week.includes(e),
    match = (e: E) =>
      p.topics
        .split(",")
        .some(
          (t) =>
            t.trim() &&
            [e.title, e.programs, e.faculty]
              .join(" ")
              .toLowerCase()
              .includes(t.trim().toLowerCase()),
        );
  const university = (e: E) => us.find((u) => u.id === e.university)!;
  const options = (
    values: string[],
    v: string,
    setV: (v: string) => void,
    label = "",
  ) => (
    <select
      aria-label={label || v}
      value={v}
      onChange={(e) => setV(e.target.value)}
    >
      {label && <option value="">{label}</option>}
      {values.map((x) => (
        <option key={x}>{x}</option>
      ))}
    </select>
  );
  const uniSelect = options(
    us.map((u) => u.name),
    uni,
    select,
    "Все вузы",
  );
  const found = all.filter(
    (e) =>
      (f.status || e.status !== "Завершено") &&
      (!f.from || e.date >= f.from) &&
      (!f.to || e.date <= f.to) &&
      (!f.fav || fav(e.university)) &&
      (!f.interest || match(e)) &&
      Object.keys(fields).every((k) => !f[k] || e[k as keyof E] === f[k]) &&
      [e.title, e.faculty, e.programs, e.name, university(e).full]
        .join(" ")
        .toLowerCase()
        .includes((f.q || "").trim().toLowerCase()),
  );
  if (f.sort)
    found.sort((a, b) =>
      f.sort === "По вузу"
        ? a.name.localeCompare(b.name)
        : f.sort === "По добавлению"
          ? b.first.localeCompare(a.first)
          : f.sort === "По изменению"
            ? b.changed.localeCompare(a.changed)
            : 0,
    );
  const source = (e: E) => (
    <a href={e.url} target="_blank" rel="noreferrer">
      Источник <ArrowUpRight />
    </a>
  );
  const links = (e: E) => (
    <div className="row">
      {source(e)}
      {e.registration &&
        !["Отменено", "Завершено", "Время начала прошло"].includes(
          e.status,
        ) && <a href={e.registration}>Регистрация ↗</a>}
      {e.stream && <a href={e.stream}>Трансляция ↗</a>}
    </div>
  );
  const empty = (
    <article className="empty">
      <Logo /> Здесь пока нет событий
    </article>
  );
  function list(events: E[], view = "Список") {
    return !events.length ? (
      empty
    ) : (
      <div className={view === "Карточки" ? "grid" : ""}>
        {events.map((e) => {
          const days = Math.round(
            (Date.parse(e.date) - Date.parse(today)) / 86400000,
          );
          return (
            <article key={e.id} className={"event " + e.university}>
              <div className="date">
                {e.date.slice(-2)}
                <small>{human(e.date).split(" ")[1].slice(0, 3)}</small>
                {e.date.slice(0, 4) !== today.slice(0, 4) && (
                  <small>{e.date.slice(0, 4)}</small>
                )}
              </div>
              <div className="grow">
                <div className="row">
                  <strong>{e.name}</strong>
                  {db.reports[e.university]?.status !== "Работает" && (
                    <small className="warn">Проверьте источник</small>
                  )}
                  {e.format && (
                    <em className={e.format === "Онлайн" ? "purple" : ""}>
                      {e.format}
                    </em>
                  )}
                  {recent.includes(e) && <em className="mint">Новое</em>}
                  {match(e) && (
                    <span title="По интересам">
                      <Sparkles />
                    </span>
                  )}
                  {e.status !== "Предстоящее" && <small>{e.status}</small>}
                  {db.history.some((h) => h.id === e.id && h.diff.date) && (
                    <small>Дата изменена</small>
                  )}
                </div>
                <button className="title" onClick={() => show(e)}>
                  {e.title}
                </button>
                {view !== "Таблица" && (
                  <>
                    <small className="row">
                      <Clock />
                      {e.time
                        ? e.time + (e.endTime ? " – " + e.endTime : "")
                        : "Время уточняется"}
                      {p.local && e.time && " · местное " + local(e)}{" "}
                      {days >= 0 &&
                        " · " + (days ? "через " + days + " дн." : "сегодня")}
                      {e.address && (
                        <>
                          <MapPin />
                          {e.address}
                        </>
                      )}
                    </small>
                    {links(e)}
                  </>
                )}
              </div>
              {save(e.id)}
            </article>
          );
        })}
      </div>
    );
  }
  const month = day.slice(0, 7) + "-01",
    base = mode === "Месяц" ? month : day,
    start =
      mode === "День"
        ? day
        : add(base, -((new Date(base).getUTCDay() + 6) % 7));
  function move(n: number) {
    const d = new Date(month);
    d.setUTCMonth(d.getUTCMonth() + n);
    pick(mode === "Месяц" ? iso(d) : add(day, mode === "Неделя" ? 7 * n : n));
  }
  const visible = future.filter((e) => !uni || e.name === uni);
  function cal(mini = false) {
    return (
      <article className={"cal " + (mini ? "mini" : "")}>
        <div className="row">
          <b className="grow">
            {new Date(day).toLocaleString("ru", {
              month: "long",
              year: "numeric",
              timeZone: "UTC",
            })}
          </b>
          <button title="Назад" onClick={() => move(-1)}>
            <ChevronLeft />
          </button>
          <button title="Вперёд" onClick={() => move(1)}>
            <ChevronRight />
          </button>
        </div>
        <div className="days">
          {mode !== "День" &&
            "Пн Вт Ср Чт Пт Сб Вс"
              .split(" ")
              .map((x) => <small key={x}>{x}</small>)}
          {Array.from(
            { length: mode === "День" ? 1 : mode === "Неделя" ? 7 : 42 },
            (_, i) => {
              const d = add(start, i),
                a = visible.filter(
                  (e) => e.date <= d && (e.end || e.date) >= d,
                );
              return (
                <div
                  key={d}
                  className={
                    (d === today ? "today " : "") +
                    (d === day ? "chosen " : "") +
                    (mode === "Месяц" && !d.startsWith(month.slice(0, 7))
                      ? "muted"
                      : "")
                  }
                >
                  <button
                    title={human(d)}
                    onClick={() => {
                      pick(d);
                      if (mini) location.hash = "2";
                    }}
                  >
                    {Number(d.slice(-2))}
                  </button>
                  {mini
                    ? a.length > 0 && <i />
                    : a.map((e) => (
                        <button
                          key={e.id}
                          className={e.format === "Онлайн" ? "purple" : "chip"}
                          onClick={() => show(e)}
                        >
                          {e.name} {e.time}
                        </button>
                      ))}
                </div>
              );
            },
          )}
        </div>
      </article>
    );
  }
  const history = db.history.filter(
    (h) =>
      (!uni || db.events[h.id].name === uni) &&
      (!when || h.at.startsWith(when)) &&
      (!kind ||
        (kind === "Новое"
          ? !Object.keys(h.diff).length
          : Object.keys(h.diff).some((k) => labels[k] === kind))),
  );
  function log(rows: typeof history) {
    return rows.length
      ? rows.map((h, i) => {
          const e = db.events[h.id];
          return (
            <article key={i}>
              <small>
                {stamp(h.at)} · {e.name}
                {fav(e.university) && " ♥"} ·{" "}
                {Object.keys(h.diff).length ? "Изменение" : "Новое"}
              </small>
              <button className="title" onClick={() => show(e)}>
                {e.title}
              </button>
              {Object.entries(h.diff).map(([k, v]) => (
                <p key={k}>
                  {labels[k] || k} · {v[0] || "—"} → {v[1] || "—"}
                </p>
              ))}
            </article>
          );
        })
      : empty;
  }
  const pending = reports.reduce((n, r) => n + (r.notices?.length || 0), 0);
  const [onlyNotices, filterNotices] = state(false);
  const cards = us
    .filter(
      (u) => page !== 3 || !onlyNotices || db.reports[u.id]?.notices?.length,
    )
    .filter((u) =>
      page === 4
        ? fav(u.id)
        : page === 0
          ? fav(u.id)
          : (u.name + " " + u.full).toLowerCase().includes(q.toLowerCase()),
    )
    .map((u) => {
      const a = future.filter((e) => e.university === u.id),
        r = db.reports[u.id];
      return (
        <article key={u.id}>
          <div className="row">
            <b className="grow">{u.name}</b>
            {save(u.id)}
          </div>
          <p>{u.full}</p>
          <small>
            {r?.status || "Сбор не настроен"} · {stamp(r?.last)}
          </small>
          <p>
            Предстоит {a.length} {a[0] && " · " + human(a[0].date)}
          </p>
          <div className="row">
            <a href={u.site}>Сайт ↗</a>
            {u.admission && <a href={u.admission}>Приёмная комиссия ↗</a>}
            {u.source && <a href={u.source}>Источник ↗</a>}
          </div>
          {u.reason && <p className="warn">{u.reason}</p>}
          {!!r?.notices?.length && (
            <div className="unconfirmed">
              <b>Дата требует уточнения</b>
              <small>
                В анонсе нет года или точного дня. Сверьте дату с вузом.
              </small>
              {r.notices.map((n, i) => (
                <p key={i}>
                  {n.unconfirmed}
                  <a href={n.url} target="_blank" rel="noreferrer">
                    {n.title} ↗
                  </a>
                </p>
              ))}
            </div>
          )}
          <details>
            <summary>Расписание и история</summary>
            {list(a)}
            <h3>Архив</h3>
            {list(
              all.filter((e) => e.university === u.id && !future.includes(e)),
            )}
            {log(db.history.filter((h) => db.events[h.id].university === u.id))}
          </details>
        </article>
      );
    });
  const next = new Date(now);
  next.setUTCMinutes(38, 0, 0);
  if (+next <= now) next.setUTCHours(next.getUTCHours() + 1);
  const stats = [good, future.length, week.length, recent.length];
  const alert = db.history.filter(
    (h) => !p.read || Date.parse(h.at) > Date.parse(p.read),
  );
  const search = (
    <input
      placeholder="Поиск по названию"
      value={q}
      onChange={(e) => query(e.target.value)}
    />
  );
  return (
    <div className={fold ? "fold" : ""}>
      <aside className={mobile ? "open" : ""}>
        <div className="brand">
          <Logo />
          <span>UniRadar</span>
          <button
            onClick={() => {
              toggle(!fold);
              open(false);
            }}
          >
            <PanelLeft />
          </button>
        </div>
        {icons.map((Icon, i) => (
          <a
            title={names[i]}
            key={i}
            href={"#" + i}
            onClick={() => open(false)}
            className={page === i ? "active" : ""}
          >
            <Icon />
            <span>{names[i]}</span>
          </a>
        ))}
        <footer>
          <small>
            {stale ? "⚠ Данные устарели" : "● Обновлено"}
            <br />
            {stamp(db.success)} МСК
          </small>
        </footer>
      </aside>
      <main>
        <header className="row">
          <button className="mobile" onClick={() => open(true)}>
            <Menu />
          </button>
          <MapPin /> Санкт-Петербург <span className="grow" />
          <button title="Тема" onClick={() => set({ ...p, light: !p.light })}>
            {p.light ? <Moon /> : <Sun />}
          </button>
          <a title="Уведомления" href="#8">
            <Bell />
            {alert.length > 0 && <i />}
          </a>
        </header>
        {memoryOnly && (
          <p className="warn">
            Браузер запретил сохранение. До закрытия вкладки экспортируйте
            избранное в настройках.
          </p>
        )}
        {good < reports.length && (
          <p className="warn">
            Часть источников требует проверки. <a href="#6">Посмотреть отчёт</a>
          </p>
        )}
        {stale && (
          <p className="warn">
            Данные могут быть устаревшими. Проверьте расписание на сайте вуза.
          </p>
        )}
        {page === 0 ? (
          <>
            <section>
              <em className="mint">Поступление 2027</em>
              <h1>Добро пожаловать!</h1>
              <small>Сегодня {human(today)} · время по Москве</small>
            </section>
            <div className="stats">
              {[
                "Активных вузов",
                "Предстоящих событий",
                "В ближайшие 7 дней",
                "Новых за сутки",
              ].map((l, i) => {
                const Icon = [Landmark, CalendarRange, Clock, Sparkles][i];
                return (
                  <article key={l}>
                    <Icon />
                    <b>{stats[i]}</b>
                    <small>{l}</small>
                  </article>
                );
              })}
            </div>
            {pending > 0 && (
              <a
                className="pending-link"
                href="#3"
                onClick={() => filterNotices(true)}
              >
                Анонсы без точной даты · {pending} <ArrowRight />
              </a>
            )}
            <div className="layout">
              <div>
                <div className="row">
                  <h2 className="grow">Ближайшие события</h2>
                  <a href="#1">
                    Все <ArrowRight />
                  </a>
                </div>
                <div className="row tabs">
                  {["Ближайшие", "7 дней", "Новые"].map((t, i) => (
                    <button
                      key={t}
                      className={tab === i ? "active" : ""}
                      onClick={() => choose(i)}
                    >
                      {t}
                    </button>
                  ))}
                </div>
                {list(
                  home
                    .filter((e) =>
                      tab === 1
                        ? near(e)
                        : tab === 2
                          ? recent.includes(e)
                          : true,
                    )
                    .slice(0, 6),
                )}
              </div>
              <div>
                <h2>Календарь</h2>
                {cal(true)}
                <h3>Избранные вузы</h3>
                {cards.length ? (
                  cards
                ) : (
                  <article>
                    <small>Отметьте любимые вузы сердечком</small>
                    <p>
                      <a href="#3">
                        Выбрать вузы <ArrowRight />
                      </a>
                    </p>
                  </article>
                )}
                <h3>Последние изменения</h3>
                {log(db.history.slice(0, 2))}
              </div>
            </div>
          </>
        ) : (
          <h1>{names[page]}</h1>
        )}
        {page === 1 && (
          <>
            <article className="row">
              <Search />
              <input
                placeholder="Вуз, факультет, программа…"
                value={f.q || ""}
                onChange={(e) => filter("q", e.target.value)}
              />
              {Object.entries(fields).map(([k, label]) => (
                <span key={k}>
                  {options(
                    [
                      ...new Set(
                        all.map((e) => e[k as keyof E]).filter(Boolean),
                      ),
                    ],
                    f[k] || "",
                    (v) => filter(k, v),
                    label,
                  )}
                </span>
              ))}
              {["from", "to"].map((k, i) => (
                <label key={k}>
                  {i ? "До" : "С"}{" "}
                  <input
                    type="date"
                    value={f[k] || ""}
                    onChange={(e) => filter(k, e.target.value)}
                  />
                </label>
              ))}
              {["fav", "interest"].map((k, i) => (
                <label key={k}>
                  <input
                    type="checkbox"
                    checked={!!f[k]}
                    onChange={() => filter(k, f[k] ? "" : "1")}
                  />
                  {i ? "По интересам" : "Избранные вузы"}
                </label>
              ))}
              <button onClick={() => set({ ...p, filters: {} })}>
                Сбросить
              </button>
            </article>
            <div className="row tabs">
              <b>Найдено {found.length}</b>
              {options(
                ["По дате", "По вузу", "По добавлению", "По изменению"],
                f.sort || "По дате",
                (v) => filter("sort", v),
              )}
              {options(
                ["Список", "Таблица", "Карточки"],
                f.view || "Список",
                (v) => filter("view", v),
              )}
              {found.length > 0 && (
                <button onClick={() => calendar(found)}>Скачать ICS</button>
              )}
            </div>
            {list(found, f.view)}
          </>
        )}
        {page === 2 && (
          <>
            <div className="row tabs">
              {uniSelect}
              {options(["Месяц", "Неделя", "День"], mode, range)}
              <button onClick={() => pick(today)}>Сегодня</button>
              <input
                type="date"
                value={day}
                onChange={(e) => e.target.value && pick(e.target.value)}
              />
            </div>
            {cal()}
            <h3>{human(day)}</h3>
            {list(
              visible.filter((e) => e.date <= day && (e.end || e.date) >= day),
            )}
          </>
        )}
        {page === 3 && (
          <>
            <p>
              Автосбор настроен для {reports.length} из {us.length} вузов. В
              календарь попадают только полные даты.
            </p>
            <div className="row">
              {search}
              <label>
                <input
                  type="checkbox"
                  checked={onlyNotices}
                  onChange={() => filterNotices(!onlyNotices)}
                />{" "}
                Только анонсы без точной даты
              </label>
            </div>
          </>
        )}
        {(page === 3 || page === 4) && (
          <>
            <h3>Вузы · {cards.length}</h3>
            <div className="grid">{cards}</div>
            {page === 4 && (
              <>
                <h3>Сохранённые мероприятия</h3>
                {list(all.filter((e) => fav(e.id)))}
              </>
            )}
          </>
        )}
        {page === 5 && (
          <>
            <div className="row tabs">
              {uniSelect}
              <input
                type="date"
                value={when}
                onChange={(e) => since(e.target.value)}
              />
              {options(
                ["Новое", ...Object.values(labels)],
                kind,
                change,
                "Все изменения",
              )}
            </div>
            {log(history)}
          </>
        )}
        {page === 6 && (
          <>
            <article>
              <p>
                Проверка {stamp(db.run)} МСК · {db.seconds} с
              </p>
              <p>
                Последний успех {stamp(db.success)} · Далее по расписанию{" "}
                {stamp(next.toISOString())} МСК
              </p>
              <p>
                Подключено {reports.length} из {us.length} · Успешно {good} ·
                Ошибок и предупреждений {reports.length - good}
              </p>
              <p>
                Найдено {reports.reduce((a, r) => a + r.count, 0)} · Новых{" "}
                {reports.reduce((a, r) => a + r.new, 0)} · Изменено{" "}
                {reports.reduce((a, r) => a + r.changed, 0)}
              </p>
              <a href="https://github.com/nadvas423525/UniRadar/actions/workflows/hourly.yml">
                GitHub Actions ↗
              </a>
            </article>
            {us.map((u) => {
              const r = db.reports[u.id];
              return (
                <article key={u.id}>
                  <b>{u.name}</b> · {r?.status || "Сбор не настроен"}{" "}
                  {r && (
                    <p>
                      Последний успех {stamp(r.last)} · Найдено {r.count}
                    </p>
                  )}
                  {!!r?.notices?.length && (
                    <p>Анонсов без точной даты · {r.notices.length}</p>
                  )}
                  <small className="warn">{u.reason || r?.error}</small>
                </article>
              );
            })}
          </>
        )}
        {page === 7 && (
          <article>
            {(["subjects", "topics"] as const).map((k, i) => (
              <label key={k}>
                {i ? "Интересы через запятую" : "Предметы ЕГЭ"}
                <textarea
                  value={p[k]}
                  onChange={(e) => set({ ...p, [k]: e.target.value })}
                />
              </label>
            ))}
            <p>
              Подсветка по совпадению слов не подтверждает условия поступления.
            </p>
            <label>
              <input
                type="checkbox"
                checked={p.local}
                onChange={() => set({ ...p, local: !p.local })}
              />
              Добавить местное время к московскому
            </label>
            <p>Настройки и избранное хранятся на этом устройстве.</p>
            <button
              className="active"
              onClick={() => download("settings.json", JSON.stringify(p))}
            >
              Экспорт
            </button>{" "}
            Импорт{" "}
            <input
              type="file"
              accept=".json"
              onChange={async (e) => {
                try {
                  const x = JSON.parse(await e.target.files![0].text());
                  set(prefs(x));
                } catch {
                  window.alert("Проверьте файл настроек");
                }
              }}
            />
          </article>
        )}
        {page === 8 && (
          <>
            <button
              className="active"
              onClick={() =>
                set({
                  ...p,
                  read: new Date(now).toISOString().slice(0, 19) + "Z",
                })
              }
            >
              Прочитано
            </button>
            <h3>Скоро</h3>
            {list(week)}
            <h3>Непрочитанные изменения</h3>
            {log(alert)}
          </>
        )}
        {detail && (
          <dialog
            ref={(el) => {
              if (el && !el.open) el.showModal();
            }}
            onCancel={() => show(undefined)}
          >
            <div className="row">
              <strong className="grow">{detail.name}</strong>
              {save(detail.id)}
              <button onClick={() => show(undefined)}>
                <X />
              </button>
            </div>
            <h2>{detail.title}</h2>
            <p>
              {human(detail.date)}{" "}
              {detail.end &&
                detail.end !== detail.date &&
                " — " + human(detail.end)}{" "}
              ·{" "}
              {detail.time
                ? detail.time +
                  (detail.endTime ? " – " + detail.endTime : "") +
                  " МСК"
                : "Время уточняется"}
            </p>
            <p>
              {[detail.status, detail.format, detail.level, detail.address]
                .filter(Boolean)
                .join(" · ")}
            </p>
            <p>{detail.description}</p>
            <p>Статус регистрации уточните у вуза</p>
            {links(detail)}
            <p>
              <button className="active" onClick={() => calendar([detail])}>
                <CalendarPlus /> Добавить в календарь
              </button>
            </p>
            <small>Сверено {stamp(detail.last)} МСК</small>
          </dialog>
        )}
      </main>
    </div>
  );
}
const root = createRoot(document.getElementById("root")!);
async function snapshot(base: string) {
  const [db, us] = await Promise.all(
    ["radar", "universities"].map(async (name) => {
      const r = await fetch(base + name + ".json", {
        cache: "no-cache",
        signal: AbortSignal.timeout(20000),
      });
      if (!r.ok) throw Error();
      return r.json();
    }),
  );
  if (
    !Array.isArray(us) ||
    !Array.isArray(db.history) ||
    !db.reports ||
    !db.events ||
    Object.values(db.events as Radar["events"]).some(
      (e) =>
        !us.some((u) => u.id === e.university) ||
        !/^\d{4}-\d{2}-\d{2}$/.test(e.date),
    ) ||
    db.history.some((h: { id: string }) => !db.events[h.id])
  )
    throw Error();
  const run = Date.parse(db.run);
  if (!Number.isFinite(run) || !Object.keys(db.events).length) throw Error();
  return { db, us, run };
}
let latest = 0;
async function load() {
  const sources = ["./data/"];
  if (
    location.hostname === "nadvas423525.github.io" &&
    location.pathname.startsWith("/UniRadar/")
  ) {
    sources.push(
      "https://raw.githubusercontent.com/nadvas423525/UniRadar/setup-radar/data/",
    );
  }
  await Promise.allSettled(
    sources.map(async (base) => {
      const { db, us, run } = await snapshot(base);
      if (run > latest) {
        latest = run;
        root.render(<App db={db} us={us} />);
      }
    }),
  );
  if (!latest)
    root.render(
      <button onClick={load}>Не удалось загрузить данные. Повторить</button>,
    );
}
load();
setInterval(load, 300000);
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) load();
});
