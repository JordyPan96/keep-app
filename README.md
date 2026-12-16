# keep-app

[![Dashboard check](https://github.com/JordyPan96/keep-app/actions/workflows/selenium.yml/badge.svg?branch=main)](https://github.com/JordyPan96/keep-app/actions/workflows/selenium.yml)

Headless Chrome visits the Streamlit dashboard at minute 17 of every even UTC hour
(`17 */2 * * *`). Pushes to `main` and manual runs also check the live app.
Pull requests run the local tests only.

The public entry page is read-only. The check looks for the app's sign-in
heading and an enabled Google sign-in button inside Streamlit. During rollout,
the existing Active Opportunities controls are also recognised. The browser
never signs in, types, or clicks an app control. It has no Google credentials.
Only the exact Streamlit Cloud wake-up button with a visible inactivity
notice on a sleeping page can be clicked. Loading, unrelated, broken or
incomplete pages time out after three attempts.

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

A successful live run confirms that the public page rendered. Check background
services separately. [GitHub can delay or drop scheduled runs](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule).
For an independent six-hour alert, check the latest successful live run on
`main` in [Actions](https://github.com/JordyPan96/keep-app/actions/workflows/selenium.yml).
Exclude pull requests, which do not visit the app.
