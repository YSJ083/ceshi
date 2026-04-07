from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from playwright.sync_api import Locator, Page


@dataclass(frozen=True)
class ErrorProbe:
    css: str
    description: str


DEFAULT_ERROR_PROBES: tuple[ErrorProbe, ...] = (
    ErrorProbe("[role='alert']", "ARIA alert"),
    ErrorProbe(".el-message", "ElementUI message"),
    ErrorProbe(".el-form-item__error", "ElementUI form error"),
    ErrorProbe(".ant-message", "Ant message"),
    ErrorProbe(".ant-form-item-explain-error", "Ant form error"),
    ErrorProbe(".toast, .Toastify__toast", "Toast"),
    ErrorProbe(".error, .errors, .form-error", "Generic error"),
)


def any_visible(locator: Locator, timeout_ms: int = 2000) -> bool:
    try:
        locator.first.wait_for(state="visible", timeout=timeout_ms)
        return True
    except Exception:
        return False


def assert_has_any_error(
    page: Page,
    keywords: Iterable[str] | None = None,
    *,
    probes: Iterable[ErrorProbe] = DEFAULT_ERROR_PROBES,
    timeout_ms: int = 5000,
) -> None:
    """
    Assert page shows *some* error/validation feedback.
    Optionally require one of keywords to appear in the visible error text.
    """
    keyword_list = [k for k in (keywords or []) if k]
    candidates: list[Locator] = [page.locator(p.css) for p in probes]
    combined = page.locator(", ".join(p.css for p in probes))
    visible = page.locator(", ".join(f"{p.css}:visible" for p in probes))

    # 1) Wait for *any* visible feedback.
    has_feedback = False
    try:
        visible.first.wait_for(state="visible", timeout=timeout_ms)
        has_feedback = True
    except Exception:
        for loc in candidates:
            if any_visible(loc, timeout_ms=timeout_ms):
                has_feedback = True
                break

    if not has_feedback:
        raise AssertionError("No visible error/toast/validation feedback found.")

    # 2) If keywords provided, assert at least one keyword appears (OR semantics).
    if keyword_list:
        texts = []
        try:
            texts = visible.all_inner_texts()
        except Exception:
            try:
                texts = combined.all_inner_texts()
            except Exception:
                texts = []
        joined = "\n".join(t for t in texts if t)
        if not any(k in joined for k in keyword_list):
            raise AssertionError(f"Error feedback found, but none matched keywords={keyword_list}. Actual={joined!r}")
