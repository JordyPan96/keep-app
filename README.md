# keep-app

[![Dashboard check](https://github.com/JordyPan96/keep-app/actions/workflows/selenium.yml/badge.svg?branch=main)](https://github.com/JordyPan96/keep-app/actions/workflows/selenium.yml)

Headless Chrome visits the Streamlit dashboard at minute 17 of every even UTC hour
(`17 */2 * * *`). Pushes to `main` and manual runs also check the live app.
Pull requests run the local tests only.

An awake dashboard is read-only. Selenium waits for two visible controls on the
Active Opportunities page without clicking, typing or submitting anything.
The only permitted click is Streamlit's exact wake-up button when the visible
inactivity notice is present and no dashboard or running app is detected.
The check never signs in. It fails after three attempts if the dashboard
doesn't render, including when it encounters a sign-in page.

## Run locally

Use Python 3.13 and Chrome. Selenium Manager can supply the matching driver.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python test_selenium.py
```

Only the last command visits the live site. The tests use local HTML.

## Monitoring

A successful live run confirms the dashboard rendered, not the health of
background services. [GitHub can delay or drop scheduled runs](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule).
For an independent six-hour alert, check the latest successful live run on
`main` in [Actions](https://github.com/JordyPan96/keep-app/actions/workflows/selenium.yml).
Exclude pull requests, which do not visit the app.
