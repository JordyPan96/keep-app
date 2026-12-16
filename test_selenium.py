"""Check the public Streamlit entry point without signing in or interacting with the app."""

import sys
import time

from selenium import webdriver
from selenium.common.exceptions import (
    NoSuchFrameException,
    StaleElementReferenceException,
    TimeoutException,
    WebDriverException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

APP_URL = "https://jordy-zone.streamlit.app"
APP_FRAME = f'iframe[title="streamlitApp"], iframe[src^="{APP_URL}/~/"]'
DASHBOARD_LABELS = ("Check for Updates", "View Trade Signals")
SIGN_IN_LABEL = "Sign in with Google"
SIGN_IN_HEADING = "Sign in to your dashboard"
SLEEP_NOTICE = "this app has gone to sleep due to inactivity"
WAKE_LABEL = "Yes, get this app back up!"
MAX_ATTEMPTS = 3


def new_browser():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1440,1000")
    return webdriver.Chrome(options=options)


def visible_button(driver, label):
    buttons = driver.find_elements(By.XPATH, f".//button[normalize-space(.)='{label}']")
    return next((button for button in buttons if button.is_displayed()), None)


def wait_for_app(driver, timeout=120):
    """Verify the signed-out page. The dashboard must stay private on a fresh visit."""
    wake_requested = False

    def check(browser):
        nonlocal wake_requested
        browser.switch_to.default_content()
        # Inspect only the app frame, never a status widget or other embedded content.
        frames = browser.find_elements(By.CSS_SELECTOR, APP_FRAME)
        if frames:
            browser.switch_to.frame(frames[0])

        # A rendered app, including a partial or broken one, is always read-only.
        if browser.find_elements(By.CSS_SELECTOR, '[data-testid="stException"]'):
            return False
        # A fresh browser must never see protected controls, even if the login
        # card is also present. Do not treat an accidentally public app as healthy.
        if any(visible_button(browser, label) for label in DASHBOARD_LABELS):
            return False

        login = visible_button(browser, SIGN_IN_LABEL)
        apps = browser.find_elements(By.CSS_SELECTOR, '[data-testid="stApp"]')
        if login is not None or apps:
            # A generic Google sign-in button on a hosting or provider page is insufficient.
            if login is None or not login.is_enabled():
                return False
            for app in apps:
                if not app.is_displayed() or visible_button(app, SIGN_IN_LABEL) != login:
                    continue
                if any(e.is_displayed() for e in app.find_elements(By.CSS_SELECTOR, '[data-testid="stAlert"]')):
                    return False
                if any(h.is_displayed() and h.text.strip() == SIGN_IN_HEADING
                       for h in app.find_elements(By.TAG_NAME, "h3")):
                    return True
            return False
        if wake_requested:
            return False

        # Ignore loading and unrelated pages. Only Streamlit's
        # exact wake button together with its visible inactivity notice qualifies.
        wake = visible_button(browser, WAKE_LABEL)
        if wake is not None and wake.is_enabled():
            text = browser.find_element(By.TAG_NAME, "body").text
            if SLEEP_NOTICE in " ".join(text.casefold().split()):
                wake.click()
                wake_requested = True
                print("Requested wake-up. Waiting for the app.", flush=True)
        return False

    return WebDriverWait(
        driver, timeout, poll_frequency=1,
        ignored_exceptions=(NoSuchFrameException, StaleElementReferenceException),
    ).until(check)


def visit():
    with new_browser() as driver:
        driver.set_page_load_timeout(35)
        driver.get(APP_URL)
        return wait_for_app(driver)


def main():
    for attempt in range(1, MAX_ATTEMPTS + 1):
        print(f"Streamlit check {attempt}/{MAX_ATTEMPTS}", flush=True)
        try:
            visit()
        except WebDriverException as exc:
            # The repository is public. Keep page contents and redirect URLs out of logs.
            reason = "entry page timed out" if isinstance(exc, TimeoutException) else type(exc).__name__
            print(f"Check failed: {reason}", file=sys.stderr, flush=True)
            if attempt < MAX_ATTEMPTS:
                time.sleep(5 * attempt)
        else:
            print("Streamlit sign-in page verified. No login attempted.")
            return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
