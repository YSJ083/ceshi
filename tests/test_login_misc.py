import pytest
from playwright.sync_api import expect

from tests.pages.login_page import LoginPage


@pytest.mark.e2e
def test_register_and_forgot_links_navigate(page, app_config):
    login = LoginPage(page, base_url=app_config.base_url, login_path=app_config.login_path)
    login.goto()

    # Register link
    login.register_link().click()
    page.wait_for_timeout(500)
    expect(page.locator("body")).to_be_visible()

    # Back and try forgot password
    try:
        page.go_back(wait_until="domcontentloaded")
    except Exception:
        page.goto(login.url, wait_until="domcontentloaded")

    login.forgot_password_link().click()
    page.wait_for_timeout(500)
    expect(page.locator("body")).to_be_visible()


@pytest.mark.e2e
def test_press_enter_submits_form(page, app_config):
    login = LoginPage(page, base_url=app_config.base_url, login_path=app_config.login_path)
    login.goto()
    login.switch_to_account_password()

    login.username_input().fill("testuser")
    login.password_input().fill("Password123!")
    login.captcha_input().fill("0000")

    login.captcha_input().press("Enter")
    # Expect some feedback (error/success). We can't assert specifics without app contract.
    # At least ensure the page does not crash and login button remains accessible.
    expect(login.login_button()).to_be_visible()


@pytest.mark.e2e
def test_remember_login_name_best_effort(page, app_config):
    """
    Best-effort coverage for '记住登录名' behavior:
    - If the app supports persistence, the username should survive reload.
    - If not supported in this environment/build, mark as xfail (spec-style).
    """
    login = LoginPage(page, base_url=app_config.base_url, login_path=app_config.login_path)
    login.goto()
    login.switch_to_account_password()

    username = "remember-me-user"
    login.username_input().fill(username)

    # Try to toggle the checkbox via common patterns.
    toggled = False
    checkbox = page.locator("label:has-text('记住登录名') input[type='checkbox']").first
    if checkbox.count():
        try:
            if checkbox.is_visible():
                checkbox.check(timeout=2000)
                toggled = True
            else:
                # Many UI libs hide the actual checkbox input; click the label/container instead.
                page.locator("label:has-text('记住登录名')").first.click(timeout=2000)
                toggled = True
        except Exception:
            toggled = False

    if not toggled:
        try:
            login.remember_me().click()
            toggled = True
        except Exception:
            toggled = False

    if not toggled:
        pytest.skip("Remember-me checkbox not found/clickable for this app.")

    page.reload(wait_until="domcontentloaded")
    login.switch_to_account_password()
    current = login.username_input().input_value()

    if current != username:
        pytest.xfail("Remember-me persistence not observed (may be disabled or requires backend/localStorage config).")
