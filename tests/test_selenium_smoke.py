"""Selenium smoke tests for the mock auth service.

Same three checks as the Cypress spec, driven through a real Chrome
browser via WebDriver: the docs page loads, /health responds, and the
login -> /me flow works from page context.

Skips cleanly where no Chrome is installed (e.g. the GitLab pytest job's
python image); runs on GitHub Actions runners and on a Mac with Chrome.
"""

import shutil
from pathlib import Path

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

CHROME_CANDIDATES = [
    "google-chrome",
    "google-chrome-stable",
    "chromium",
    "chromium-browser",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
]


def _chrome_available() -> bool:
    return any(shutil.which(name) or Path(name).exists() for name in CHROME_CANDIDATES)


@pytest.fixture(scope="module")
def driver():
    if not _chrome_available():
        pytest.skip("Chrome not installed; Selenium smoke tests need a browser")
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    drv = webdriver.Chrome(options=options)
    yield drv
    drv.quit()


def test_docs_page_loads(driver, base_url):
    driver.get(f"{base_url}/docs")
    assert "Mock Auth Service" in driver.title
    assert driver.find_elements(By.ID, "swagger-ui")


def test_health_endpoint(driver, base_url):
    driver.get(f"{base_url}/health")
    body = driver.find_element(By.TAG_NAME, "body").text
    assert '"ok"' in body


def test_login_then_me_from_page_context(driver, base_url):
    # Load a same-origin page first so fetch() calls are not cross-origin.
    driver.get(f"{base_url}/docs")
    email = driver.execute_async_script(
        """
        const done = arguments[arguments.length - 1];
        (async () => {
          await fetch('/reset', {method: 'POST'});
          const login = await fetch('/login', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({email: 'alice@example.com', password: 'Passw0rd!'}),
          });
          const {access_token} = await login.json();
          const me = await fetch('/me', {
            headers: {Authorization: 'Bearer ' + access_token},
          });
          const body = await me.json();
          done(body.email);
        })().catch(e => done('ERROR: ' + e));
        """
    )
    assert email == "alice@example.com"
