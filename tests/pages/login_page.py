from __future__ import annotations

from dataclasses import dataclass

from playwright.sync_api import Locator, Page


@dataclass(frozen=True)
class LoginLocators:
    # Tabs
    tab_account_password_text: str = "账号密码登录"
    tab_phone_otp_text: str = "手机验证码登录"

    # Common
    login_button_name: str = "登录"
    register_link_text: str = "立即注册"
    forgot_password_link_text: str = "忘记密码"

    remember_me_text: str = "记住登录名"

    # Placeholders (from screenshot)
    placeholder_username: str = "请输入手机号/身份证号/用户名"
    placeholder_password: str = "请输入您的密码"
    placeholder_captcha: str = "请输入验证码"


class LoginPage:
    def __init__(self, page: Page, base_url: str, login_path: str = "/login") -> None:
        self.page = page
        self.base_url = base_url.rstrip("/")
        self.login_path = login_path if login_path else "/login"
        self.loc = LoginLocators()

    @property
    def url(self) -> str:
        return self.base_url + "/" + self.login_path.lstrip("/")

    def goto(self) -> None:
        self.page.goto(self.url, wait_until="domcontentloaded")

    # --- Tabs ---
    def tab_account_password(self) -> Locator:
        return self.page.get_by_text(self.loc.tab_account_password_text, exact=True)

    def tab_phone_otp(self) -> Locator:
        return self.page.get_by_text(self.loc.tab_phone_otp_text, exact=True)

    def switch_to_account_password(self) -> None:
        self.tab_account_password().click()

    def switch_to_phone_otp(self) -> None:
        self.tab_phone_otp().click()

    # --- Fields (account/password) ---
    def username_input(self) -> Locator:
        return self.page.get_by_placeholder(self.loc.placeholder_username)

    def password_input(self) -> Locator:
        return self.page.get_by_placeholder(self.loc.placeholder_password)

    def captcha_input(self) -> Locator:
        # There can be multiple "请输入验证码" inputs (e.g. captcha + SMS OTP).
        # Always target the visible one for the current tab.
        return self.page.locator(f"input[placeholder='{self.loc.placeholder_captcha}']:visible").first

    def password_toggle(self) -> Locator:
        # common patterns: an "eye" icon button near password input
        return self.page.locator(
            "input[placeholder='%s'] ~ * button, input[placeholder='%s'] + * button"
            % (self.loc.placeholder_password, self.loc.placeholder_password)
        ).first

    def captcha_image(self) -> Locator:
        # Try typical captcha renderers (img/canvas) near the captcha input row
        row = self.captcha_input().locator("xpath=ancestor::*[self::div or self::label][1]")
        return row.locator("img,canvas,svg").last

    # --- Actions ---
    def login_button(self) -> Locator:
        # There may be multiple "登录" buttons across tabs; always choose the visible one.
        return self.page.locator("button:visible", has_text=self.loc.login_button_name).first

    def remember_me(self) -> Locator:
        # Prefer label-based click target if it exists
        return self.page.get_by_text(self.loc.remember_me_text, exact=True)

    def register_link(self) -> Locator:
        return self.page.get_by_text(self.loc.register_link_text, exact=True)

    def forgot_password_link(self) -> Locator:
        return self.page.get_by_text(self.loc.forgot_password_link_text, exact=True)

    def submit_account_password(self, username: str, password: str, captcha: str) -> None:
        self.switch_to_account_password()
        self.username_input().fill(username)
        self.password_input().fill(password)
        self.captcha_input().fill(captcha)
        self.login_button().click()
