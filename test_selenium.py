"""Visit Streamlit and check the dashboard. Only a confirmed sleep page can be clicked."""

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
SLEEP_NOTICE = "this app has gone to sleep due to inactivity"
WAKE_LABEL = "Yes, get this app back up!"
MAX_ATTEMPTS = 3


def new_browser():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1440,1000")
    return webdriver.Chrome(options=options)


def visible_button(driver, label):
    buttons = driver.find_elements(By.XPATH, f"//button[normalize-space(.)='{label}']")
    return next((button for button in buttons if button.is_displayed()), None)


def wait_for_dashboard(driver, timeout=120):
    """Read the dashboard, or request a wake-up once on a confirmed Cloud sleep page."""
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
        controls = [visible_button(browser, label) for label in DASHBOARD_LABELS]
        if any(controls):
            return all(controls)
        if wake_requested or browser.find_elements(By.CSS_SELECTOR, '[data-testid="stApp"]'):
            return False

        # Fail closed on sign-in, loading and unknown pages. Only Streamlit's
        # exact wake button together with its visible inactivity notice qualifies.
        wake = visible_button(browser, WAKE_LABEL)
        if wake is not None and wake.is_enabled():
            text = browser.find_element(By.TAG_NAME, "body").text
            if SLEEP_NOTICE in " ".join(text.casefold().split()):
                wake.click()
                wake_requested = True
                print("Requested wake-up. Waiting for the dashboard.", flush=True)
        return False

    WebDriverWait(
        driver, timeout, poll_frequency=1,
        ignored_exceptions=(NoSuchFrameException, StaleElementReferenceException),
    ).until(check)


def visit():
    with new_browser() as driver:
        driver.set_page_load_timeout(35)
        driver.get(APP_URL)
        wait_for_dashboard(driver)


def main():
    for attempt in range(1, MAX_ATTEMPTS + 1):
        print(f"Dashboard check {attempt}/{MAX_ATTEMPTS}", flush=True)
        try:
            visit()
        except WebDriverException as exc:
            # The repository is public. Keep page contents and redirect URLs out of logs.
            reason = "page or dashboard timed out" if isinstance(exc, TimeoutException) else type(exc).__name__
            print(f"Check failed: {reason}", file=sys.stderr, flush=True)
            if attempt < MAX_ATTEMPTS:
                time.sleep(5 * attempt)
        else:
            print("Dashboard verified: Active Opportunities rendered.")
            return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
