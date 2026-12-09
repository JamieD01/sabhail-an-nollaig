# Sàbhail an Nollaig! 🎄

Advent-calendar door checker and live leaderboard for the S1 Body Systems
(Siostaman na Bodhaige) Christmas escape room.

## The three pages

| Address | Who | What |
|---|---|---|
| `/` | Each team, on its own device | Type a team name, open doors, enter the final word |
| `/?view=board` | Projector | Leaderboard: rank, baubles lit (no letters shown), coal, points |
| `/?view=tidsear` | Teacher | Answers, each team's solved stations, reset buttons (PIN) |

## Scoring

- Correct door: **+10** and the letter appears
- Wrong door: a lump of coal, **−2**, and a 20-second freeze for that team
- First team to open the lock with the final word: **+10**

## Before the lesson

1. Open `/?view=tidsear`, enter the PIN and press **New game** to clear old teams.
2. Put `/?view=board` on the projector.
3. Give teams the plain app address (a QR code works well).

The teacher PIN is `2512`. To change it on Streamlit Community Cloud, add
`pin = "1234"` under **App settings → Secrets**.

The answers are in `app.py` (`DOORS` and `WORDS`), so keep this repo private if
pupils might look for it. Scores live in the app's memory: they survive page
refreshes but are lost if the app restarts or goes to sleep.

## Run it

```
pip install -r requirements.txt
streamlit run app.py
```

Tests: `pip install pytest && pytest -q`

## Deploy

On [share.streamlit.io](https://share.streamlit.io): **Create app** → pick this
repo, branch `main`, file `app.py`.
