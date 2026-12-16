"""Use local HTML in headless Chrome. Tests never contact the trading website."""

import unittest
from contextlib import redirect_stderr, redirect_stdout
from html import escape
from io import StringIO
from unittest.mock import call, patch
from urllib.parse import quote

from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.remote.webelement import WebElement

import test_selenium as app


DASHBOARD = "<button><p> Check for Updates </p></button><button>View Trade Signals</button>"
LOGIN = ('<div data-testid="stApp"><h3>Sign in to your dashboard</h3>'
         '<button><p>Sign in with Google</p></button></div>')
NOTICE = "<p>This app has gone to sleep due to inactivity.</p>"
WAKE = "<button>Yes, get this app back up!</button>"


def frame(content):
    return f'<iframe title="streamlitApp" srcdoc="{escape(content)}"></iframe>'


class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.driver = app.new_browser()
        cls.addClassCleanup(cls.driver.quit)

    def load(self, html):
        self.driver.get("data:text/html;charset=utf-8," + quote(html))

    def test_exposed_dashboard_is_read_only_and_does_not_pass(self):
        with (patch.object(WebElement, "click", side_effect=AssertionError("Clicked while awake")),
              patch.object(WebElement, "send_keys", side_effect=AssertionError("Typed while awake")),
              patch.object(WebElement, "submit", side_effect=AssertionError("Submitted while awake"))):
            for page in (DASHBOARD, NOTICE + WAKE + frame(DASHBOARD),
                         frame(DASHBOARD + NOTICE + WAKE), frame(LOGIN + DASHBOARD)):
                self.load(page)
                with self.assertRaises(TimeoutException):
                    app.wait_for_app(self.driver, timeout=0)

    def test_login_page_is_read_only_even_if_wake_controls_are_present(self):
        with (patch.object(WebElement, "click", side_effect=AssertionError("Clicked while awake")),
              patch.object(WebElement, "send_keys", side_effect=AssertionError("Typed while awake")),
              patch.object(WebElement, "submit", side_effect=AssertionError("Submitted while awake"))):
            for html in (LOGIN, frame(LOGIN), NOTICE + WAKE + frame(LOGIN),
                         frame(LOGIN + NOTICE + WAKE)):
                self.load(html)
                self.assertTrue(app.wait_for_app(self.driver, timeout=3))

    def test_wake_then_wait_for_frame_without_touching_its_controls(self):
        self.load(f"""
            {NOTICE}
            <button onclick="window.wrongClick=true">Sign in</button>
            <button onclick="window.wakes=(window.wakes||0)+1;
                setTimeout(() => document.body.append(document.querySelector('template')
                    .content.cloneNode(true)), 100)">
                Yes, get this app back up!
            </button>
            <template>{frame('<body onclick="document.title=1">' + LOGIN)}</template>
        """)
        app.wait_for_app(self.driver, timeout=5)
        self.assertEqual(self.driver.execute_script("return document.title"), "")
        self.driver.switch_to.default_content()
        self.assertTrue(self.driver.execute_script("return window.wakes === 1 && !window.wrongClick"))

    def test_incomplete_or_unrelated_pages_never_pass_or_get_clicked(self):
        for name, html in {
            "title only": "<title>J&K Asset Management PTY LTD · Streamlit</title>",
            "sign-in": "<button>Sign in</button>",
            "Google only": "<button>Sign in with Google</button>" + NOTICE + WAKE,
            "host sign-in": LOGIN.replace('data-testid="stApp"', ''),
            "wrong heading": LOGIN.replace("your dashboard", "another app"),
            "missing button": LOGIN.replace("Sign in with Google", "Other"),
            "disabled sign-in": LOGIN.replace("<button>", "<button disabled>"),
            "hidden heading": LOGIN.replace("<h3>", "<h3 hidden>"),
            "unrelated button": '<button>Sign in with Google</button>' + LOGIN.replace("<button>", "<button hidden>"),
            "error during login": frame(LOGIN.replace("</div>", '<div data-testid="stAlert">Error</div></div>')),
            "exception": frame(LOGIN + '<div data-testid="stException"></div>'),
            "unavailable": '<div data-testid="stApp"><h3>Sign-in unavailable</h3></div>',
            "access denied": '<div data-testid="stApp"><h3>Access denied</h3><button>Sign out</button></div>',
            "wake button alone": WAKE,
            "hidden sleep notice": f"<div hidden>{NOTICE}</div>" + WAKE,
            "wrong button": NOTICE + "<button>Wake up</button>",
            "partial dashboard": "<button>Check for Updates</button>" + NOTICE + WAKE,
            "loading app": frame('<div data-testid="stApp"></div>' + NOTICE + WAKE),
            "hidden dashboard": f"<div hidden>{DASHBOARD}</div>",
            "error": frame('<div data-testid="stException"></div>' + DASHBOARD),
            "unrelated frame": f'<iframe title="status" srcdoc="{escape(DASHBOARD)}"></iframe>',
        }.items():
            with self.subTest(page=name), patch.object(WebElement, "click") as click:
                self.load(html)
                with self.assertRaises(TimeoutException):
                    app.wait_for_app(self.driver, timeout=0)
                click.assert_not_called()


class RetryTests(unittest.TestCase):
    def run_check(self):
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            return app.main()

    @patch("test_selenium.time.sleep")
    @patch("test_selenium.visit", side_effect=[WebDriverException(), None])
    def test_recovers_after_driver_failure(self, visit, sleep):
        self.assertEqual(self.run_check(), 0)
        self.assertEqual(visit.call_count, 2)
        sleep.assert_called_once_with(5)

    @patch("test_selenium.time.sleep")
    @patch("test_selenium.visit", side_effect=TimeoutException())
    def test_exits_unsuccessfully_after_three_attempts(self, visit, sleep):
        self.assertEqual(self.run_check(), 1)
        self.assertEqual(visit.call_count, 3)
        self.assertEqual(sleep.call_args_list, [call(5), call(10)])


if __name__ == "__main__":
    unittest.main()
