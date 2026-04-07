import os
import re
from dataclasses import dataclass

import pytest
from playwright.sync_api import Browser, BrowserContext, Page, Playwright, sync_playwright


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--base-url",
        action="store",
        default=os.getenv("LOGIN_BASE_URL", "").strip(),
        help="Base URL of the web app under test (or set env LOGIN_BASE_URL).",
    )
    parser.addoption(
        "--login-path",
        action="store",
        default=os.getenv("LOGIN_PATH", "/login").strip() or "/login",
        help="Login page path (default: /login).",
    )
    parser.addoption(
        "--headless",
        action="store_true",
        default=os.getenv("HEADLESS", "1").strip() not in {"0", "false", "False"},
        help="Run browser in headless mode (default: true).",
    )
    parser.addoption(
        "--login-api-pattern",
        action="store",
        default=(
            os.getenv("LOGIN_API_PATTERN", "").strip()
            or os.getenv("LOGIN_API_URL", "").strip()
            or "**/common/idaas/v1/sso/user/login"
        ),
        help=(
            "Playwright route pattern for login API (glob/url). "
            "Can also set env LOGIN_API_PATTERN or LOGIN_API_URL."
        ),
    )


@dataclass(frozen=True)
class AppConfig:
    base_url: str
    login_path: str

    @property
    def login_url(self) -> str:
        return self.base_url.rstrip("/") + "/" + self.login_path.lstrip("/")


@pytest.fixture(scope="session")
def app_config(pytestconfig: pytest.Config) -> AppConfig:
    base_url = (pytestconfig.getoption("--base-url") or "").strip()
    if not base_url:
        pytest.skip("Missing base url. Provide --base-url or set env LOGIN_BASE_URL.")
    return AppConfig(
        base_url=base_url,
        login_path=(pytestconfig.getoption("--login-path") or "/login").strip() or "/login",
    )


@pytest.fixture(scope="session")
def login_api_pattern(pytestconfig: pytest.Config) -> str:
    return (pytestconfig.getoption("--login-api-pattern") or "").strip()


@pytest.fixture(scope="session")
def playwright() -> Playwright:
    with sync_playwright() as p:
        yield p


def _safe_filename(name: str) -> str:
    name = name.strip() or "test"
    return re.sub(r"[^a-zA-Z0-9._-]+", "_", name)[:160]


def _allure_attach_bytes(name: str, data: bytes, *, mime: str) -> None:
    try:
        import allure  # type: ignore

        allure.attach(data, name=name, attachment_type=allure.attachment_type(mime))
    except Exception:
        return


def _allure_attach_text(name: str, text: str, *, mime: str = "text/plain") -> None:
    try:
        import allure  # type: ignore

        allure.attach(text, name=name, attachment_type=allure.attachment_type(mime))
    except Exception:
        return


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo):
    """
    Expose test outcome to fixtures via `request.node.rep_call` etc.
    """
    outcome = yield
    rep = outcome.get_result()
    setattr(item, "rep_" + rep.when, rep)


@pytest.fixture()
def browser(playwright: Playwright, pytestconfig: pytest.Config) -> Browser:
    headless = bool(pytestconfig.getoption("--headless"))
    preferred_channel = (os.getenv("PLAYWRIGHT_BROWSER_CHANNEL", "") or "").strip()

    def _try_launch(**kwargs):
        return playwright.chromium.launch(headless=headless, **kwargs)

    try:
        if preferred_channel:
            browser = _try_launch(channel=preferred_channel)
        else:
            browser = _try_launch()
    except Exception:
        # If Playwright-managed browsers are not installed, fall back to system browsers.
        # Windows typically has Edge available.
        for channel in [c for c in (preferred_channel, "msedge", "chrome") if c]:
            try:
                browser = _try_launch(channel=channel)
                break
            except Exception:
                browser = None
        if not browser:
            raise
    yield browser
    try:
        browser.close()
    except Exception:
        pass


@pytest.fixture()
def context(browser: Browser, request: pytest.FixtureRequest) -> BrowserContext:
    context = browser.new_context(locale="zh-CN")
    context.tracing.start(screenshots=True, snapshots=True, sources=True)
    yield context
    failed = bool(getattr(request.node, "rep_call", None) and request.node.rep_call.failed)
    if failed:
        trace_dir = os.path.join("reports", "traces")
        os.makedirs(trace_dir, exist_ok=True)
        trace_path = os.path.join(trace_dir, _safe_filename(request.node.nodeid) + ".zip")
        try:
            context.tracing.stop(path=trace_path)
        except Exception:
            pass
        else:
            try:
                with open(trace_path, "rb") as f:
                    _allure_attach_bytes("playwright-trace.zip", f.read(), mime="application/zip")
            except Exception:
                pass
    else:
        try:
            context.tracing.stop()
        except Exception:
            pass
    try:
        context.close()
    except Exception:
        pass


@pytest.fixture()
def page(context: BrowserContext, request: pytest.FixtureRequest) -> Page:
    page = context.new_page()
    yield page

    # Attach debugging artifacts when test fails (Allure optional).
    failed = bool(getattr(request.node, "rep_call", None) and request.node.rep_call.failed)
    if failed:
        try:
            _allure_attach_text("url.txt", page.url)
        except Exception:
            pass
        try:
            _allure_attach_text("page.html", page.content(), mime="text/html")
        except Exception:
            pass
        try:
            png = page.screenshot(full_page=True)
            _allure_attach_bytes("screenshot.png", png, mime="image/png")
        except Exception:
            pass

    try:
        page.close()
    except Exception:
        pass
