# What is not here

Each of these was left out on purpose. Here is why, and what to do instead.

| You are looking for | Why it is not here | What to do |
|---|---|---|
| **Format strings**, `%Y-%m-%d` | A mistake in one is found when it runs, if at all. | The functions of [Formats](formats.md) for the standard ones, and a `Layout` for your own. The compiler checks its parts. |
| **Leap seconds** | The machine's clock does not count them, and a list of them goes out of date in months. | Nothing, for almost everybody. Between two points in time the library is short by the leap seconds in between, 27 of them from 1972 to now. Time things with an `Instant`, which no leap second touches. |
| **The machine's own zone files** | A program's answers would depend on the machine, and it would have to read files that could be wrong. | The tables in the library. To get newer ones, build with a newer version of it. |
| **Other calendars**, such as Hebrew, Islamic or Japanese | Each is a library of its own. | A day number is the bridge: `date_to_days` and `days_to_date`. |
| **The change from the Julian calendar** | It came on a different day in each country, between 1582 and the 1920s. | Dates before it are in the Gregorian calendar here, counted back. An old document's date may differ by days. |
| **Names in other languages** | There is no list of them that everybody agrees on. | Write the numbers with the library and take the names from your own list. |
| **ISO 8601 without seconds or separators**, `2026-09-03T14:05`, `20260903` | Each is one more format, and a layout reads them. | A `Layout`. |
| **"3 hours ago"** | It is language, and every product rounds it in its own way. | `timestamp_since`, and your own words. |
| **Business days and holidays** | They differ by country and by year. | `weekday` and `date_add`, with your own list. |
| **Intervals and repeating events** | They may come later, if programs ask for them. | Two dates and a comparison. For a series, `period_times` from its first date: see [Dates and spans](dates.md). |
| **A text with its zone in it**, `…+01:00[Europe/London]` | Not written yet. | Keep two texts, the RFC 3339 one and the zone's name. |
| **A list of the zones, or their next clock change** | Not written yet. | `zone_offset_at` answers for any moment you ask about. |
| **Setting the machine's clock** | It is the administrator's business. | The system's own tools. |
| **Anything but Linux on x86-64** | The five `host_` functions are written for it. | Nothing yet. Only those five would have to be written again. |
