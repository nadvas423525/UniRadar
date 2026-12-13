export type EventItem = {
  id: string;
  name: string;
  university: string;
  title: string;
  date: string;
  time: string;
  end: string;
  endTime: string;
  address: string;
  description: string;
  format: string;
  faculty: string;
  category: string;
  programs: string;
  level: string;
  registration: string;
  url: string;
  stream: string;
  status: string;
  first: string;
  last: string;
  changed: string;
};
export type University = {
  id: string;
  name: string;
  full: string;
  site: string;
  admission: string;
  reason?: string;
  source: string;
};
export type Radar = {
  events: Record<string, EventItem>;
  history: { id: string; at: string; diff: Record<string, string[]> }[];
  reports: Record<
    string,
    {
      notices?: { title: string; unconfirmed: string; url: string }[];
      count: number;
      new: number;
      changed: number;
      last: string;
      error: string;
      status: string;
    }
  >;
  archive: string[];
  success: string;
  run: string;
  seconds: number;
};
export const iso = (d: Date) => d.toISOString().slice(0, 10);
export const add = (day: string, n: number) =>
  iso(new Date(Date.parse(day) + n * 86400000));
export const human = (day: string) =>
  new Date(day + "T12:00Z").toLocaleDateString("ru", {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });
export const stamp = (at: string) =>
  at
    ? new Date(at).toLocaleString("ru", {
        timeZone: "Europe/Moscow",
        dateStyle: "short",
        timeStyle: "short",
      })
    : "Нет данных";
export const local = (e: EventItem) =>
  new Date(e.date + "T" + e.time + ":00+03:00").toLocaleString("ru", {
    dateStyle: "short",
    timeStyle: "short",
  });
export function download(
  name: string,
  data: string,
  type = "application/json",
) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([data], { type }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
export function calendar(events: EventItem[]) {
  const clean = (s: string) =>
    s.replace(/\\/g, "\\\\").replace(/\r?\n/g, "\\n").replace(/[,;]/g, "\\$&");
  const utc = (date: string, time: string) =>
    new Date(date + "T" + time + ":00+03:00")
      .toISOString()
      .replace(/[-:]|\.000/g, "");
  const lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//UniRadar//RU"];
  for (const e of events) {
    lines.push(
      "BEGIN:VEVENT",
      "UID:" + e.id + "@uniradar",
      "DTSTAMP:" + new Date().toISOString().replace(/[-:]|\.\d{3}/g, ""),
      "SUMMARY:" + clean(e.name + " · " + e.title),
      e.time
        ? "DTSTART:" + utc(e.date, e.time)
        : "DTSTART;VALUE=DATE:" + e.date.replaceAll("-", ""),
    );
    if (!e.time)
      lines.push(
        "DTEND;VALUE=DATE:" + add(e.end || e.date, 1).replaceAll("-", ""),
      );
    else if (e.endTime) lines.push("DTEND:" + utc(e.end || e.date, e.endTime));
    if (e.address) lines.push("LOCATION:" + clean(e.address));
    lines.push("URL:" + e.url, "END:VEVENT");
  }
  download(
    "UniRadar.ics",
    [...lines, "END:VCALENDAR", ""].join("\r\n"),
    "text/calendar",
  );
}
