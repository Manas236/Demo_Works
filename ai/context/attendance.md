# Area: Attendance and labour cost

Each **marking** is one worker, one day, one site: present or absent, plus any
overtime (OT) hours. A worker is paid a **day rate**: a present day earns one
day's wage, an absent day earns nothing. Overtime is paid per the company's OT
rule; overtime on an absent day is not paid.

- **Labour cost** = wages + overtime of present days, by project.
- A marking can be booked to a project; markings with no project show as
  "(no project)".
- Some very old markings were made under a monthly-salary model and cannot be
  costed. The tool leaves them out and says how many.

## Tools
- `labour_cost(project, month)`: wages and present days by project.
  month is YYYY-MM, e.g. 2026-11.
- `attendance_summary(month, project)`: per worker present days, absent days,
  OT hours and wages.

## Words people use
attendance, hajri, haziri, labour, mazdoor, majdoor, kaamgar, workers, wages,
salary, overtime, OT, present, absent, manpower, muster.

## Watch out
- Wages are sensitive. Only roles allowed to see wages get these tools.
- If the user names a month in words ("November"), use the current year unless
  they say otherwise, and pass it as YYYY-MM.
