# The Ops Room – Critical Services Continuity Challenge

A Streamlit app for the 45-minute tabletop workshop *When systems fail, how does security continue?*
Teams observe a disrupted node, simulate the cascade over 12 hours, assess risk, decide on up to three
actions and score continuity. English and Arabic, switchable in the sidebar.

All data is fictional and simulated, for training only. Decisions stay with the people in the room.

## Project layout

```
ops_room_streamlit/
├── app.py                  # Streamlit interface
├── requirements.txt
├── .streamlit/config.toml  # dark ops-room theme
├── ops_room/
│   ├── model.py            # network, scenarios, actions, health and scoring (pure Python)
│   ├── board.py            # SVG dependency board
│   └── i18n.py             # English and Arabic text
└── tests/test_model.py     # checks the figures used in the facilitator guide
```

## Run on your computer

Needs Python 3.9 or later.

```bash
cd ops_room_streamlit
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS / Linux:  source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

The app opens at http://localhost:8501. Optional check: `python tests/test_model.py`.

## Host it and get a public link (Streamlit Community Cloud, free)

1. Create a new GitHub repository (for example `ops-room`) and upload the **contents** of this folder,
   so `app.py` sits at the top of the repository. Include the `.streamlit` folder.
2. Go to https://share.streamlit.io and sign in with GitHub.
3. Click **Create app** → **Deploy a public app from GitHub**.
4. Choose the repository, branch `main`, and main file path `app.py`. Pick a custom subdomain if you like.
5. Click **Deploy**. After a minute or two you get a link such as `https://ops-room.streamlit.app`.

Updates: push changes to GitHub and the app redeploys automatically.
A free app sleeps after a period without visitors; open it once before the session to wake it.

## Running the workshop

| Stage | Minutes | What the facilitator does |
| --- | --- | --- |
| 01 Observe | 10 | Pick the scenario in the sidebar, start the timer, read the indicator table; record each team's choice of disrupted node |
| 02 Simulate | 10 | Move the time slider from T+0 to T+12 and watch the cascade |
| 03 Assess | 10 | Discuss the risk table at T+6 and its main drivers |
| 04 Decide | 10 | Tick each team's actions (three at most); compare continuity with and without action |
| 05 Continue | 5 | Add each team's score to the scoreboard and draw out lessons |

The sidebar has a **Facilitator view** with the origin, first services to degrade and the best plans.
Do not show it on the projector.

The scoreboard lives in the browser session of whoever runs the app; it resets if the page is reloaded.

## Scenarios

| Scenario | Origin | Continuity without action | Best three-action plan |
| --- | --- | --- | --- |
| GNSS timing degraded | GNSS timing | 57 | Terrestrial timing + manual dispatch + public statement = 87 |
| Ground station cyber incident | Ground station | 85 | Isolate the station + any two = 99 |
| Compound 2035 | GNSS + data centre + disinformation | 59 | Terrestrial timing + manual dispatch + public statement = 78 |

---

## بالعربية (ملخص)

تطبيق Streamlit لورشة «حين تتعطّل الأنظمة، كيف يستمر الأمن؟». يمكن التبديل بين العربية والإنجليزية من الشريط الجانبي.
جميع البيانات افتراضية لأغراض التدريب فقط.

**التشغيل محليًا:** أنشئي بيئة بايثون، ثم نفّذي
`python -m pip install -r requirements.txt` ثم `python -m streamlit run app.py`.

**الاستضافة والحصول على رابط:** ارفعي محتويات المجلد إلى مستودع GitHub بحيث يكون `app.py` في أعلى المستودع،
ثم ادخلي إلى share.streamlit.io واختاري المستودع والملف الرئيسي `app.py` واضغطي Deploy.
