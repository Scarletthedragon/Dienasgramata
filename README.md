# Daily Journal (Python + Tkinter + SQLite)

Vienkārša ikdienas dienasgrāmata ar 1 ierakstu dienā.

## Funkcionalitāte

- 1 ieraksts dienā (SQLite tabulā `daily_entries`, primārā atslēga ir `entry_date`).
- Startējot programma pārbauda, vai ir šodienas ieraksts.
  - Ja nav — pajautā, vai izveidot.
- Ieraksts atveras atsevišķā logā (nav pastāvīgi atvērts galvenajā lapā).
- Lauki:
  - Mood (pogas + krāsas)
  - Habits (checkbox + krāsas)
  - 3 jautājumi
  - Feelings
  - Note
- Calendar sadaļa ar mēneša kalendāru un filtriem (mood/habit/text/note).

- Var dzēst ierakstu (Delete entry) izvēlētajam datumam.

## Kā palaist

Prasības: Python 3 (Tkinter parasti ir iekļauts).

```powershell
python .\main.py
```

## Demo idejas

- Startē bez šodienas ieraksta → parādās jautājums "Create one now?".
- Saglabā šodienas ierakstu → mood krāsa parādās kalendārā.
- Calendar tab → filtrē pēc mood/habit/teksta.

## Projekta struktūra

- `main.py` — starta fails.
- `app\ui.py` — Tkinter UI (Calendar + entry popup).
- `app\storage.py` — SQLite glabātuve (tabula `daily_entries`).
- `app\validation.py` — validācija.
- `app\models.py` — datu modeļi.

## Settings

App iestatījumi tiek saglabāti failā settings.json (piem., Dark mode un fonta izmērs).

