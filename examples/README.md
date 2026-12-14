# Example data

Fictional sample data for testing how the alarm app reads a person's
profile, calendar and notes. All names, numbers and places are made up.

| Folder    | Person       | What it covers                                        |
|-----------|--------------|-------------------------------------------------------|
| `jordan/` | Jordan Rivera | Night owl, 9-to-5 office job, transit commute, early flight on Thu |
| `priya/`  | Priya Nair    | Early riser, rotating nurse shifts, school runs, night shifts |

Each folder has:
- `profile.yaml`: sleep habits, wake defaults, commute, alarm preferences
- `calendar.txt`: one week of events in plain text
- `notes.txt`: free-form notes with reminders and to-dos

The two people use different date and time formats on purpose
(ISO dates and ranges vs. UK-style "14 Dec"), so a parser has to cope with both.
