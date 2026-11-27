import os
import re
import json
import pytest
from playwright.sync_api import sync_playwright, Page, expect

BASE_URL = "http://127.0.0.1:5000"
SCREENSHOTS_DIR = os.path.join(os.path.dirname(__file__), "screenshots")
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)


@pytest.fixture(scope="session")
def browser_context():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        yield browser
        browser.close()


@pytest.fixture
def page(browser_context):
    context = browser_context.new_context()
    page = context.new_page()

    console_errors = []
    failed_requests = []

    page.on("console", lambda msg: console_errors.append(f"[{msg.type}] {msg.text}") if msg.type == "error" else None)
    page.on("requestfailed", lambda req: failed_requests.append(f"{req.method} {req.url}: {req.failure}"))

    yield page

    if console_errors:
        print("\nConsole Errors encountered during test:", console_errors)
    if failed_requests:
        print("\nFailed Requests encountered during test:", failed_requests)
    context.close()


def test_page_and_editor_typing(page: Page):
    """Scenario A: Verify editor typing, backspace, enter, cursor, and text selection."""
    page.goto(BASE_URL)
    page.wait_for_selector("#variantBadge:not(.badge-loading)")

    textarea = page.locator("#editorTextarea")
    expect(textarea).to_be_visible()
    expect(textarea).to_be_enabled()

    # Click and type code
    textarea.click()
    textarea.press("End")
    textarea.type("    x = 100\n    y = 200")

    val = textarea.input_value()
    assert "x = 100" in val
    assert "y = 200" in val

    # Test Backspace
    textarea.press("Backspace")
    assert textarea.input_value().endswith("20")

    # Test Selection and Delete
    textarea.press("Control+a")
    textarea.type("def custom_test():\n    return True")
    assert textarea.input_value() == "def custom_test():\n    return True"

    page.screenshot(path=os.path.join(SCREENSHOTS_DIR, "scenario_a_typing.png"))


def test_ghost_text_variant_flow(page: Page):
    """Scenario B: Test ghost text rendering, dismiss, accept button, and duplicate prevention."""
    page.route("**/api/variant*", lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body=json.dumps({"variant": "ghost_text"})
    ))

    event_requests = []
    page.on("request", lambda req: event_requests.append(req.post_data_json) if "/api/event" in req.url else None)

    page.goto(BASE_URL)
    page.wait_for_selector("#variantBadge.badge-ghost")

    # 1. Verify ghost text is visibly rendered in the highlight container
    ghost_elem = page.locator("#editorHighlight .ghost-text")
    expect(ghost_elem).to_be_visible()
    ghost_text = ghost_elem.text_content()
    assert "if discount_tier == \"VIP\":" in ghost_text

    page.screenshot(path=os.path.join(SCREENSHOTS_DIR, "scenario_b_ghost_visible.png"))

    # 2. Test Dismiss button (Esc equivalent)
    btn_dismiss = page.locator("#btnDismissGhost")
    expect(btn_dismiss).to_be_visible()
    btn_dismiss.click()

    # Ghost text must disappear and no event must be sent
    expect(ghost_elem).not_to_be_visible()
    assert len(event_requests) == 0

    # Restore suggestion to test acceptance
    btn_restore = page.locator("#btnRestoreGhost")
    expect(btn_restore).to_be_visible()
    btn_restore.click()
    expect(ghost_elem).to_be_visible()

    # 3. Test Accept Suggestion button
    btn_accept = page.locator("#btnAcceptGhost")
    expect(btn_accept).to_be_visible()
    btn_accept.click()

    # Verify suggested code inserted into textarea
    textarea = page.locator("#editorTextarea")
    expect(textarea).to_have_value(re.compile(r'if discount_tier == "VIP":'))

    # Verify event was sent exactly once
    page.wait_for_timeout(500)
    assert len(event_requests) == 1
    assert event_requests[0]["event"] == "ai_suggestion_accepted"

    page.screenshot(path=os.path.join(SCREENSHOTS_DIR, "scenario_b_ghost_accepted.png"))


def test_ghost_text_tab_key_acceptance(page: Page):
    """Scenario B2: Verify Tab key accepts inline ghost text and inserts code."""
    page.route("**/api/variant*", lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body=json.dumps({"variant": "ghost_text"})
    ))

    event_requests = []
    page.on("request", lambda req: event_requests.append(req.post_data_json) if "/api/event" in req.url else None)

    page.goto(BASE_URL)
    page.wait_for_selector("#variantBadge.badge-ghost")

    textarea = page.locator("#editorTextarea")
    textarea.click()
    textarea.press("End")

    # Press Tab to accept
    textarea.press("Tab")

    expect(textarea).to_have_value(re.compile(r'if discount_tier == "VIP":'))
    page.wait_for_timeout(500)
    assert len(event_requests) == 1
    assert event_requests[0]["event"] == "ai_suggestion_accepted"


def test_tab_indentation_when_no_suggestion_available(page: Page):
    """Scenario B3: Verify Tab key inserts 4 spaces when no suggestion is available."""
    page.route("**/api/variant*", lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body=json.dumps({"variant": "ghost_text"})
    ))

    event_requests = []
    page.on("request", lambda req: event_requests.append(req.post_data_json) if "/api/event" in req.url else None)

    page.goto(BASE_URL)
    page.wait_for_selector("#variantBadge.badge-ghost")

    # Dismiss suggestion first
    page.locator("#btnDismissGhost").click()

    textarea = page.locator("#editorTextarea")
    textarea.click()
    textarea.press("End")
    initial_len = len(textarea.input_value())

    # Press Tab
    textarea.press("Tab")
    new_len = len(textarea.input_value())

    assert new_len == initial_len + 4
    assert len(event_requests) == 0


def test_slash_menu_variant_flow(page: Page):
    """Scenario C: Test /ai slash menu opening, arrow navigation, escape, and command selection."""
    page.route("**/api/variant*", lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body=json.dumps({"variant": "slash_menu"})
    ))

    event_requests = []
    page.on("request", lambda req: event_requests.append(req.post_data_json) if "/api/event" in req.url else None)

    page.goto(BASE_URL)
    page.wait_for_selector("#variantBadge.badge-slash")

    menu = page.locator("#slashMenu")
    expect(menu).not_to_be_visible()

    # 1. Type /ai into editor to trigger menu
    textarea = page.locator("#editorTextarea")
    textarea.click()
    textarea.press("End")
    textarea.type("/ai")

    expect(menu).to_be_visible()
    page.screenshot(path=os.path.join(SCREENSHOTS_DIR, "scenario_c_slash_open.png"))

    # 2. Test Escape closes menu without event
    textarea.press("Escape")
    expect(menu).not_to_be_visible()
    assert len(event_requests) == 0

    # 3. Open menu via button
    btn_open = page.locator("#btnOpenSlash")
    expect(btn_open).to_be_visible()
    btn_open.click()
    expect(menu).to_be_visible()

    # 4. Test arrow key navigation
    textarea.press("ArrowDown")
    active_item = page.locator(".slash-item.active")
    assert "Explain Code" in active_item.text_content()

    # 5. Select command via Enter
    textarea.press("Enter")
    expect(menu).not_to_be_visible()

    # Verify thinking state and code insertion
    page.wait_for_timeout(600)
    expect(textarea).to_have_value(re.compile(r"Calculate the discounted price"))

    # Verify acceptance event sent once
    assert len(event_requests) == 1
    assert event_requests[0]["event"] == "ai_suggestion_accepted"

    page.screenshot(path=os.path.join(SCREENSHOTS_DIR, "scenario_c_slash_accepted.png"))


def test_slash_menu_calculate_total_task_completion(page: Page):
    """Regression Test 1: In slash_menu, typing calculate_total inserts total logic and NOT discount logic."""
    page.route("**/api/variant*", lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body=json.dumps({"variant": "slash_menu"})
    ))

    event_requests = []
    page.on("request", lambda req: event_requests.append(req.post_data_json) if "/api/event" in req.url else None)

    page.goto(BASE_URL)
    page.wait_for_selector("#variantBadge.badge-slash")

    textarea = page.locator("#editorTextarea")
    textarea.click()
    textarea.press("Control+a")
    textarea.type("# Task: Calculate the total of all prices above 100\n\ndef calculate_total(prices):\n")

    # Open slash menu
    page.locator("#btnOpenSlash").click()
    menu = page.locator("#slashMenu")
    expect(menu).to_be_visible()

    # Run Complete Function
    page.locator(".slash-item[data-action='complete']").click()
    page.wait_for_timeout(600)

    val = textarea.input_value()
    # MUST contain total logic
    assert "total = 0" in val
    assert "for price in prices:" in val
    assert "if price > 100:" in val
    assert "return total" in val

    # MUST NOT contain discount logic
    assert "discount_tier" not in val
    assert "price * 0.8" not in val

    # Assert exactly 1 event sent
    assert len(event_requests) == 1
    assert event_requests[0]["event"] == "ai_suggestion_accepted"

    page.screenshot(path=os.path.join(SCREENSHOTS_DIR, "scenario_calculate_total_completion.png"))


def test_ghost_text_calculate_total_and_greet_user_tasks(page: Page):
    """Regression Test 2: In ghost_text, task changes update suggestion dynamically."""
    page.route("**/api/variant*", lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body=json.dumps({"variant": "ghost_text"})
    ))

    page.goto(BASE_URL)
    page.wait_for_selector("#variantBadge.badge-ghost")

    textarea = page.locator("#editorTextarea")
    ghost_elem = page.locator("#editorHighlight .ghost-text")

    # 1. Switch to calculate_total
    textarea.click()
    textarea.press("Control+a")
    textarea.type("# Task: Calculate the total\ndef calculate_total(prices):\n")

    # Ghost text must now suggest total logic, NOT discount
    expect(ghost_elem).to_be_visible()
    ghost_text = ghost_elem.text_content()
    assert "for price in prices:" in ghost_text
    assert "discount_tier" not in ghost_text

    # 2. Switch to greet_user
    textarea.press("Control+a")
    textarea.type("def greet_user(name):\n")

    # Ghost text must now suggest greeting logic
    expect(ghost_elem).to_be_visible()
    ghost_text_greet = ghost_elem.text_content()
    assert "Hello, {name}!" in ghost_text_greet
    assert "for price in prices:" not in ghost_text_greet
    assert "discount_tier" not in ghost_text_greet

    # 3. Accept greet_user
    page.locator("#btnAcceptGhost").click()
    expect(textarea).to_have_value(re.compile(r'return f"Hello, {name}!"'))


def test_changing_task_resets_stale_accepted_state(page: Page):
    """Regression Test 3: Changing the task invalidates old accepted state and presents new suggestion."""
    page.route("**/api/variant*", lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body=json.dumps({"variant": "ghost_text"})
    ))

    page.goto(BASE_URL)
    page.wait_for_selector("#variantBadge.badge-ghost")

    # Accept the initial discount task
    page.locator("#btnAcceptGhost").click()
    footer = page.locator("#footerControls")
    expect(footer).to_contain_text("AI suggestion accepted")

    # Change to a new task (calculate_total)
    textarea = page.locator("#editorTextarea")
    textarea.click()
    textarea.press("Control+a")
    textarea.type("def calculate_total(prices):\n")

    # UI must NO LONGER claim accepted; a new suggestion must be active!
    expect(footer).not_to_contain_text("AI suggestion accepted")
    expect(footer).to_contain_text("Suggestion available for calculate_total")
    ghost_elem = page.locator("#editorHighlight .ghost-text")
    expect(ghost_elem).to_be_visible()
    assert "for price in prices:" in ghost_elem.text_content()


def test_new_user_resets_state_and_identity(page: Page):
    """Scenario D: Test that clicking New User generates new UUID and resets state."""
    page.goto(BASE_URL)
    page.wait_for_selector("#variantBadge:not(.badge-loading)")

    initial_uid = page.locator("#uidShort").text_content()

    # Click New User
    btn_new_user = page.locator("#btnNewUser")
    btn_new_user.click()

    page.wait_for_selector("#variantBadge:not(.badge-loading)")
    new_uid = page.locator("#uidShort").text_content()

    assert initial_uid != new_uid
    page.screenshot(path=os.path.join(SCREENSHOTS_DIR, "scenario_d_new_user.png"))
