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
    """1. Verify editor typing, backspace, enter, cursor, and text selection."""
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


def test_ghost_text_variant_flow_and_screenshots(page: Page):
    """2. Test automatic ghost text suggestion, dismissal, restore, acceptance, and capture screenshots."""
    page.route("**/api/variant*", lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body=json.dumps({"variant": "ghost_text"})
    ))

    event_requests = []
    page.on("request", lambda req: event_requests.append(req.post_data_json) if "/api/event" in req.url else None)

    page.goto(BASE_URL)
    page.wait_for_selector("#variantBadge.badge-ghost")

    # 1. Capture initial state
    page.screenshot(path=os.path.join(SCREENSHOTS_DIR, "initial_state.png"))

    # 2. Verify ghost suggestion card is rendered distinctly
    ghost_elem = page.locator("#editorHighlight .ghost-text")
    expect(ghost_elem).to_be_visible()
    ghost_text = ghost_elem.text_content()
    assert "if discount_tier == \"VIP\":" in ghost_text

    # Verify suggestion does not affect textarea's actual value before acceptance
    textarea = page.locator("#editorTextarea")
    assert "if discount_tier" not in textarea.input_value()

    # Capture suggestion state
    page.screenshot(path=os.path.join(SCREENSHOTS_DIR, "suggestion_state.png"))

    # 3. Test Dismiss button (Esc equivalent)
    btn_dismiss = page.locator("#btnDismissGhost")
    expect(btn_dismiss).to_be_visible()
    btn_dismiss.click()

    # Ghost text must disappear completely and no event must be sent
    expect(ghost_elem).not_to_be_visible()
    assert len(event_requests) == 0

    # Capture dismissed state
    page.screenshot(path=os.path.join(SCREENSHOTS_DIR, "dismissed_state.png"))

    # 4. Restore suggestion to test acceptance
    btn_restore = page.locator("#btnRestoreGhost")
    expect(btn_restore).to_be_visible()
    btn_restore.click()
    expect(ghost_elem).to_be_visible()

    # 5. Test Accept Suggestion button
    btn_accept = page.locator("#btnAcceptGhost")
    expect(btn_accept).to_be_visible()
    btn_accept.click()

    # Verify suggested code inserted into textarea
    expect(textarea).to_have_value(re.compile(r'if discount_tier == "VIP":'))

    # Verify event was sent exactly once
    page.wait_for_timeout(500)
    assert len(event_requests) == 1
    assert event_requests[0]["event"] == "ai_suggestion_accepted"

    # Capture accepted state
    page.screenshot(path=os.path.join(SCREENSHOTS_DIR, "accepted_state.png"))


def test_ghost_text_tab_key_acceptance(page: Page):
    """3. Verify Tab key accepts inline ghost text and inserts code."""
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


def test_ghost_text_escape_key_dismissal(page: Page):
    """4. Verify Escape key dismisses suggestion completely without sending event."""
    page.route("**/api/variant*", lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body=json.dumps({"variant": "ghost_text"})
    ))

    event_requests = []
    page.on("request", lambda req: event_requests.append(req.post_data_json) if "/api/event" in req.url else None)

    page.goto(BASE_URL)
    page.wait_for_selector("#variantBadge.badge-ghost")

    ghost_elem = page.locator("#editorHighlight .ghost-text")
    expect(ghost_elem).to_be_visible()

    textarea = page.locator("#editorTextarea")
    textarea.click()
    textarea.press("Escape")

    expect(ghost_elem).not_to_be_visible()
    assert len(event_requests) == 0


def test_typing_without_accepting_does_not_send_event(page: Page):
    """5. Verify manual typing without accepting never triggers acceptance event or stale accepted state."""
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
    textarea.type("    # Writing custom comments\n    return 0\n")

    page.wait_for_timeout(400)
    # Event must NOT be sent
    assert len(event_requests) == 0
    # Must NOT claim accepted
    footer = page.locator("#footerControls")
    expect(footer).not_to_contain_text("AI suggestion accepted")


def test_tab_indentation_when_no_suggestion_available(page: Page):
    """6. Verify Tab key inserts 4 spaces when no suggestion is available."""
    page.route("**/api/variant*", lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body=json.dumps({"variant": "ghost_text"})
    ))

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


def test_slash_menu_variant_flow_and_screenshot(page: Page):
    """7. Test /ai slash menu opening, arrow navigation, escape, command selection, and screenshot."""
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
    assert "Explain" in active_item.text_content()

    # 5. Select command via Enter
    textarea.press("Enter")
    expect(menu).not_to_be_visible()

    # Verify thinking state and code insertion
    page.wait_for_timeout(600)
    expect(textarea).to_have_value(re.compile(r"Calculate the discounted price"))

    # Verify acceptance event sent once
    assert len(event_requests) == 1
    assert event_requests[0]["event"] == "ai_suggestion_accepted"

    # Capture slash-menu response screenshot
    page.screenshot(path=os.path.join(SCREENSHOTS_DIR, "slash_menu_response.png"))


def test_slash_menu_popup_lifecycle(page: Page):
    """7b. Regression test: Verify popup lifecycle on type /ai, delete trigger, retype, navigate, and escape."""
    page.route("**/api/variant*", lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body=json.dumps({"variant": "slash_menu"})
    ))

    page.goto(BASE_URL)
    page.wait_for_selector("#variantBadge.badge-slash")

    menu = page.locator("#slashMenu")
    textarea = page.locator("#editorTextarea")
    textarea.click()
    textarea.press("End")

    # 1. Type /ai -> popup opens
    expect(menu).not_to_be_visible()
    textarea.type("/ai")
    expect(menu).to_be_visible()

    # 2. Delete /ai -> popup closes
    textarea.press("Backspace")  # removes 'i' -> ends with '/a'
    expect(menu).not_to_be_visible()

    textarea.press("Backspace")  # removes '/'
    expect(menu).not_to_be_visible()

    # 3. Type /ai again -> popup reopens
    textarea.type("/ai")
    expect(menu).to_be_visible()

    # 4. Navigate commands -> popup remains open
    textarea.press("ArrowDown")
    expect(menu).to_be_visible()
    active_item = page.locator(".slash-item.active")
    assert "Explain" in active_item.text_content()

    textarea.press("ArrowDown")
    expect(menu).to_be_visible()
    active_item = page.locator(".slash-item.active")
    assert "Tests" in active_item.text_content()

    textarea.press("ArrowUp")
    expect(menu).to_be_visible()
    active_item = page.locator(".slash-item.active")
    assert "Explain" in active_item.text_content()

    # 5. Press Escape -> popup closes
    textarea.press("Escape")
    expect(menu).not_to_be_visible()


def test_all_five_tasks_slash_menu_completions(page: Page):
    """8. Test all 5 tasks in slash menu: calculate_discount, calculate_total, validate_email, greet_user, multiply."""
    page.route("**/api/variant*", lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body=json.dumps({"variant": "slash_menu"})
    ))

    page.goto(BASE_URL)
    page.wait_for_selector("#variantBadge.badge-slash")

    tasks_to_test = [
        {
            "name": "calculate_total",
            "code": "# Task: Calculate total\ndef calculate_total(prices):\n",
            "expected_contains": ["total = 0", "for price in prices:", "if price > 100:", "return total"],
            "must_not_contain": ["discount_tier", "price * 0.8"]
        },
        {
            "name": "validate_email",
            "code": "# Task: Validate email\ndef validate_email(email):\n",
            "expected_contains": ['"@" in email', "return True", "return False"],
            "must_not_contain": ["discount_tier", "calculate_total"]
        },
        {
            "name": "greet_user",
            "code": "# Task: Greet user\ndef greet_user(name):\n",
            "expected_contains": ['return f"Hello, {name}!"'],
            "must_not_contain": ["discount_tier", "calculate_total"]
        },
        {
            "name": "multiply",
            "code": "# Task: Multiply\ndef multiply(a, b):\n",
            "expected_contains": ["return a * b"],
            "must_not_contain": ["discount_tier", "calculate_total"]
        },
        {
            "name": "calculate_discount",
            "code": "# Task: Discount\ndef calculate_discount(price, discount_tier):\n",
            "expected_contains": ['if discount_tier == "VIP":', "return price * 0.8"],
            "must_not_contain": ["for price in prices:", "validate_email"]
        }
    ]

    textarea = page.locator("#editorTextarea")
    btn_open = page.locator("#btnOpenSlash")

    for task in tasks_to_test:
        textarea.click()
        textarea.press("Control+a")
        textarea.type(task["code"])

        # Open slash menu
        btn_open.click()
        menu = page.locator("#slashMenu")
        expect(menu).to_be_visible()

        # Complete Function
        page.locator(".slash-item[data-action='complete']").click()
        page.wait_for_timeout(500)

        val = textarea.input_value()
        for exp in task["expected_contains"]:
            assert exp in val, f"Expected '{exp}' in completion for task {task['name']}"
        for n_exp in task["must_not_contain"]:
            assert n_exp not in val, f"Did NOT expect '{n_exp}' in completion for task {task['name']}"


def test_task_selector_and_ghost_text_completions(page: Page):
    """9. Test switching tasks via dropdown in ghost_text variant dynamically updates suggestions."""
    page.route("**/api/variant*", lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body=json.dumps({"variant": "ghost_text"})
    ))

    page.goto(BASE_URL)
    page.wait_for_selector("#variantBadge.badge-ghost")

    ghost_elem = page.locator("#editorHighlight .ghost-text")
    selector = page.locator("#taskSelector")

    # Switch to validate_email
    selector.select_option("validate_email")
    expect(ghost_elem).to_be_visible()
    assert '"@" in email' in ghost_elem.text_content()
    assert "discount_tier" not in ghost_elem.text_content()

    # Switch to multiply
    selector.select_option("multiply")
    expect(ghost_elem).to_be_visible()
    assert "return a * b" in ghost_elem.text_content()
    assert "discount_tier" not in ghost_elem.text_content()

    # Accept multiply
    page.locator("#btnAcceptGhost").click()
    textarea = page.locator("#editorTextarea")
    expect(textarea).to_have_value(re.compile(r"return a \* b"))


def test_no_stale_acceptance_after_reload(page: Page):
    """10. Verify that refreshing the page does not display stale 'AI suggestion accepted'."""
    page.route("**/api/variant*", lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body=json.dumps({"variant": "ghost_text"})
    ))

    page.goto(BASE_URL)
    page.wait_for_selector("#variantBadge.badge-ghost")

    # Accept the suggestion
    page.locator("#btnAcceptGhost").click()
    expect(page.locator("#footerControls")).to_contain_text("AI suggestion accepted")

    # Reload page
    page.reload()
    page.wait_for_selector("#variantBadge.badge-ghost")

    # On reload, it must NOT show accepted! It must be fresh with suggestion available
    expect(page.locator("#footerControls")).not_to_contain_text("AI suggestion accepted")
    expect(page.locator("#editorHighlight .ghost-text")).to_be_visible()


def test_new_user_resets_state_and_identity(page: Page):
    """11. Test that clicking New User generates new UUID and resets all state cleanly."""
    page.goto(BASE_URL)
    page.wait_for_selector("#variantBadge:not(.badge-loading)")

    initial_uid = page.locator("#uidShort").text_content()

    # Click New User
    btn_new_user = page.locator("#btnNewUser")
    btn_new_user.click()

    page.wait_for_selector("#variantBadge:not(.badge-loading)")
    new_uid = page.locator("#uidShort").text_content()

    assert initial_uid != new_uid
    expect(page.locator("#footerControls")).not_to_contain_text("AI suggestion accepted")


def test_suggestion_lifecycle_on_clearing_and_deleting(page: Page):
    """Bug 1 Regression Tests:
    - Clear the editor while suggestion is visible -> panel hidden, stale suggestion invalidated.
    - Delete the triggering function -> suggestion hidden.
    - Select all and replace the code -> suggestion hidden.
    - Switch the selected task while a suggestion is visible -> suggestion updates.
    - Press Tab after suggestion invalidated -> indents 4 spaces, no acceptance, no event.
    - Restore a dismissed suggestion only when its original context is still valid.
    """
    page.route("**/api/variant*", lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body=json.dumps({"variant": "ghost_text"})
    ))

    event_requests = []
    page.on("request", lambda req: event_requests.append(req.post_data_json) if "/api/event" in req.url else None)

    page.goto(BASE_URL)
    page.wait_for_selector("#variantBadge.badge-ghost")

    ghost_elem = page.locator("#editorHighlight .ghost-text")
    textarea = page.locator("#editorTextarea")
    footer = page.locator("#footerControls")

    # 1. Suggestion visible on initial load
    expect(ghost_elem).to_be_visible()

    # 2. Clear editor completely
    textarea.click()
    textarea.press("Control+a")
    textarea.press("Backspace")
    assert textarea.input_value() == ""

    # Suggestion must be hidden
    expect(ghost_elem).not_to_be_visible()
    expect(footer).not_to_contain_text("Suggestion available")

    # 3. Press Tab while invalidated -> indents 4 spaces, does not accept or emit event
    textarea.press("Tab")
    assert textarea.input_value() == "    "
    assert len(event_requests) == 0

    # 4. Select all and replace with code without triggering function
    textarea.press("Control+a")
    textarea.type("x = 42\ny = 100\n")
    expect(ghost_elem).not_to_be_visible()
    assert len(event_requests) == 0

    # 5. Type triggering function -> suggestion appears
    textarea.press("Control+a")
    textarea.type("# Discount task\ndef calculate_discount(price, discount_tier):\n")
    expect(ghost_elem).to_be_visible()

    # 6. Delete only the triggering function line
    textarea.press("Control+a")
    textarea.type("# Discount task comment only\n")
    expect(ghost_elem).not_to_be_visible()

    # 7. Switch selected task via dropdown while typing
    selector = page.locator("#taskSelector")
    selector.select_option("calculate_total")
    expect(ghost_elem).to_be_visible()
    assert "for price in prices:" in ghost_elem.text_content()

    # 8. Test restore dismissed suggestion only when context is valid
    btn_dismiss = page.locator("#btnDismissGhost")
    btn_dismiss.click()
    expect(ghost_elem).not_to_be_visible()
    btn_restore = page.locator("#btnRestoreGhost")
    expect(btn_restore).to_be_visible()

    # Clear editor -> context is now invalid! Restore button must disappear
    textarea.press("Control+a")
    textarea.press("Backspace")
    expect(btn_restore).not_to_be_visible()
    expect(ghost_elem).not_to_be_visible()
    assert len(event_requests) == 0


def test_unsupported_task_handling_and_calculate_average(page: Page):
    """Bug 2 Regression Tests:
    - User types unsupported task: def calculate_average(numbers):
    - Must NOT generate fake 'pass' completion.
    - Must show honest message: 'This task isn't supported in the demo yet. Select a supported task to try its AI completion.'
    - Must NOT show acceptance action.
    - Must NOT emit ai_suggestion_accepted metric.
    - Must show task mismatch notice between calculate_average and selected task.
    - Must not modify editor content.
    """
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
    ghost_elem = page.locator("#editorHighlight .ghost-text")
    footer = page.locator("#footerControls")
    mismatch_notice = page.locator("#taskMismatchNotice")

    # Enter unsupported function
    unsupported_code = "def calculate_average(numbers):\n"
    textarea.click()
    textarea.press("Control+a")
    textarea.type(unsupported_code)

    # 1. Ghost text panel must NOT show placeholder completion with pass
    expect(ghost_elem).not_to_be_visible()
    assert "pass" not in textarea.input_value()

    # 2. Honest message displayed in footer
    expected_msg = "This task isn't supported in the demo yet. Select a supported task to try its AI completion."
    expect(footer).to_contain_text(expected_msg)

    # 3. Acceptance button must NOT be present
    expect(page.locator("#btnAcceptGhost")).not_to_be_visible()

    # 4. Pressing Tab must indent without inserting or accepting
    textarea.press("Tab")
    assert textarea.input_value() == unsupported_code + "    "
    assert "pass" not in textarea.input_value()
    page.wait_for_timeout(300)
    assert len(event_requests) == 0

    # 5. Mismatch notice must be visible
    expect(mismatch_notice).to_be_visible()
    assert "calculate_average" in mismatch_notice.text_content()

    # 6. Switching to a supported task restores normal completions
    page.locator("#taskSelector").select_option("greet_user")
    expect(mismatch_notice).not_to_be_visible()
    expect(ghost_elem).to_be_visible()
    assert "Hello, {name}!" in ghost_elem.text_content()

    # Accept supported task -> exactly 1 event
    page.locator("#btnAcceptGhost").click()
    page.wait_for_timeout(400)
    assert len(event_requests) == 1
    assert event_requests[0]["event"] == "ai_suggestion_accepted"


def test_unsupported_task_in_slash_menu_variant(page: Page):
    """Bug 2 Slash Menu Variant:
    - User types def calculate_average(numbers): in slash_menu variant.
    - Triggering /ai must NOT insert 'pass' or fake completion.
    - Must show message and not emit event.
    """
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
    footer = page.locator("#footerControls")

    textarea.click()
    textarea.press("Control+a")
    textarea.type("def calculate_average(numbers):\n")

    expected_msg = "This task isn't supported in the demo yet. Select a supported task to try its AI completion."
    expect(footer).to_contain_text(expected_msg)

    # Open slash menu
    page.locator("#btnOpenSlash").click()
    menu = page.locator("#slashMenu")
    expect(menu).to_be_visible()

    # Click complete
    page.locator(".slash-item[data-action='complete']").click()
    page.wait_for_timeout(400)

    # Editor content must NOT contain 'pass'
    assert "pass" not in textarea.input_value()
    # Event must NOT be sent
    assert len(event_requests) == 0

