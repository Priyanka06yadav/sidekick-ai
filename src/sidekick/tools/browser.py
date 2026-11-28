
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor

from langchain.tools import tool
from playwright.sync_api import sync_playwright


# All browser operations will run on this one dedicated thread.
_browser_executor = ThreadPoolExecutor(max_workers=1)

_playwright = None
_browser = None
_page = None


def get_browser_page():
    """Return the existing browser page or launch Chromium."""

    global _playwright, _browser, _page

    if _browser is None or not _browser.is_connected():

        _playwright = sync_playwright().start()

        _browser = _playwright.chromium.launch(
            headless=False
        )

        _page = _browser.new_page()

    return _page


def _open_webpage(url: str) -> str:
    """Internal browser navigation function."""

    try:
        parsed_url = urlparse(url)

        if parsed_url.scheme not in ("http", "https"):
            return "Invalid URL. Only HTTP and HTTPS websites are supported."

        if not parsed_url.hostname:
            return "Invalid URL. Please provide a complete website address."

        if parsed_url.hostname.lower() in (
            "localhost",
            "127.0.0.1",
            "::1",
        ):
            return "Access to local addresses is not allowed."

        page = get_browser_page()

        page.goto(
            url,
            wait_until="domcontentloaded",
            timeout=20000,
        )

        title = page.title()
        content = page.locator("body").inner_text()

        return (
            f"Page title: {title}\n\n"
            f"Website content:\n{content[:12000]}"
        )

    except Exception as error:
        return f"Could not open webpage: {error}"


def _inspect_page() -> str:
    """Internal function to inspect the current webpage."""

    if _page is None or _browser is None or not _browser.is_connected():
        return "No active browser session. Open a webpage first."

    try:
        elements = _page.locator(
            "a, button, input, textarea, select, "
            "[role='button'], [role='link']"
        ).evaluate_all("""
            elements => elements.map((element, index) => ({
                index: index,
                tag: element.tagName.toLowerCase(),
                text: (
                    element.innerText ||
                    element.getAttribute("aria-label") ||
                    element.getAttribute("placeholder") ||
                    element.getAttribute("value") ||
                    ""
                ).trim().slice(0, 150),
                type: element.getAttribute("type"),
                placeholder: element.getAttribute("placeholder"),
                href: element.getAttribute("href"),
                role: element.getAttribute("role"),
                disabled: element.disabled || false
            }))
        """)

        return (
            f"Page title: {_page.title()}\n"
            f"Current URL: {_page.url}\n\n"
            f"Interactive elements:\n{elements[:100]}"
        )

    except Exception as error:
        return f"Could not inspect webpage: {error}"


def _request_human_help(message: str) -> str:
    """Internal function to pause for human browser assistance."""

    if _browser is None or not _browser.is_connected() or _page is None:
        return "No active browser session is available."

    print("\n===== HUMAN ASSISTANCE REQUIRED =====")
    print(message)

    input(
        "\nComplete the requested action in the browser, "
        "then press Enter here to continue..."
    )

    try:
        title = _page.title()
        current_url = _page.url
        content = _page.locator("body").inner_text()

        return (
            "Human assistance completed.\n"
            f"Current page: {title}\n"
            f"Current URL: {current_url}\n\n"
            f"Page content:\n{content[:12000]}"
        )

    except Exception as error:
        return f"Could not inspect the browser after human assistance: {error}"


@tool
def open_webpage(url: str) -> str:
    """Open a webpage and extract its text content."""

    return _browser_executor.submit(
        _open_webpage, url
    ).result()


@tool
def inspect_page() -> str:
    """Inspect the current webpage's links, buttons and input fields."""

    return _browser_executor.submit(
        _inspect_page
    ).result()


@tool
def request_human_help(message: str) -> str:
    """
    Pause Sidekick and ask the user to perform an action
    in the open browser window.

    Use this when login, CAPTCHA, verification, or other
    manual browser interaction is required.
    """

    return _browser_executor.submit(
        _request_human_help, message
    ).result()
