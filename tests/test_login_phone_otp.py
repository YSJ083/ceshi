import pytest
from playwright.sync_api import expect

from tests.pages.login_page import LoginPage
from tests.utils.ui import assert_has_any_error


@pytest.mark.e2e
def test_switch_to_phone_otp_tab(page, app_config):
    login = LoginPage(page, base_url=app_config.base_url, login_path=app_config.login_path)
    login.goto()
    login.switch_to_phone_otp()

    # UI is implementation-specific; at least verify the tab is reachable and login button still exists.
    expect(login.login_button()).to_be_visible()


@pytest.mark.e2e
def test_phone_otp_empty_submit_shows_error(page, app_config):
    login = LoginPage(page, base_url=app_config.base_url, login_path=app_config.login_path)
    login.goto()
    login.switch_to_phone_otp()
    login.login_button().click()
    assert_has_any_error(page, keywords=("手机", "验证码", "请输入", "必填"))


@pytest.mark.e2e
def test_phone_otp_invalid_phone_format_shows_error(page, app_config):
    login = LoginPage(page, base_url=app_config.base_url, login_path=app_config.login_path)
    login.goto()
    login.switch_to_phone_otp()

    # Try to locate the phone input by common patterns; adjust if your app differs.
    phone_input = page.locator("input[type='tel'], input[placeholder*='手机'], input[placeholder*='手机号']").first
    expect(phone_input).to_be_visible()
    phone_input.fill("12345")

    login.login_button().click()
    assert_has_any_error(page, keywords=("手机", "格式", "正确", "请输入"))

