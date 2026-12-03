# Dienasgrāmata (Python + Tkinter + SQLite)

Vienkārša ikdienas dienasgrāmata ar vienu ierakstu dienā.

## Funkcionalitāte

- 1 ieraksts dienā (SQLite tabulā daily_entries, primārā atslēga ir entry_date).
- Startējot programma pārbauda, vai ir šodienas ieraksts.
  - Ja nav — pajautā, vai izveidot.
- Ieraksts atveras atsevišķā logā (nav pastāvīgi atvērts galvenajā logā).
- Ieraksta lauki:
  - Noskaņojums (pogas + krāsas)
  - Ieradumi (pogas/atzīmes + krāsas)
  - 3 jautājumi
  - Sajūtas
  - Piezīme
- Kalendāra sadaļa ar mēneša skatu un filtriem (noskaņojums / ieradums / teksts / tikai ar piezīmi).
- Var dzēst ierakstu izvēlētajam datumam.

## Kā palaist

Prasības: Python 3 (Tkinter parasti ir iekļauts).

`powershell
python .\main.py
`

## Demo idejas

- Startē bez šodienas ieraksta → parādās jautājums par ieraksta izveidi.
- Saglabā šodienas ierakstu → noskaņojuma krāsa parādās kalendārā.
- Kalendāra sadaļā filtrē pēc noskaņojuma/ieraduma/teksta.

## Projekta struktūra

- main.py — starta fails.
- pp\ui.py — Tkinter saskarne (kalendārs + ieraksta logs).
- pp\storage.py — SQLite glabātuve (tabula daily_entries).
- pp\validation.py — ievades validācija.
- pp\models.py — datu modeļi.

## Iestatījumi

Lietotnes iestatījumi tiek saglabāti failā settings.json (piem., tumšais režīms un fonta izmērs).
