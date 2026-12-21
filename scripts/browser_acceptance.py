import shutil
import subprocess
import sys
from playwright.sync_api import expect, sync_playwright


def exercise(page, placeholder):
    for host in ("Collections", "Reviews"):
        page.get_by_role("link", name=host).click()
        if host == "Reviews":
            expect(page.locator("[ng-version]")).to_have_attribute("ng-version", "21.0.6")
        page.get_by_role("button", name="Find a book").click()
        if placeholder:
            search = page.get_by_role("textbox", name="Search books")
            expect(search).to_have_attribute("placeholder", placeholder)
            search.fill("moon")
            page.get_by_role("button", name="The Moon Archive").click()
            expect(search).to_have_count(0)
            expect(page.locator("main strong")).to_have_text("The Moon Archive")
        else:
            expect(page.get_by_text("Book Finder is unavailable. Please try again.")).to_be_visible()
        print(host, placeholder or "handled failed import", flush=True)
    page.get_by_role("link", name="Catalog").click()
    expect(page.locator("tbody")).to_contain_text("The Moon Archive")


with sync_playwright() as pw:
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    browser = pw.chromium.launch(executable_path=chrome)
    page = browser.new_page()
    errors, urls = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda request: urls.append(request.url))
    page.goto("http://127.0.0.1:38090/")
    exercise(page, "Search by book title")
    for action, version, label in [("deploy", sys.argv[1], "Find a library book"),
                                   ("rollback", "1.0.1", "Search by book title")]:
        subprocess.run(["make", action, "PROJECT=frontend-book-finder", "VERSION=" + version], check=True)
        exercise(page, label)
    for name in ("shell", "collections", "reviews"):
        assert sum(f"/artifacts/{name}/" in u and u.endswith(".js") for u in urls) == 1
    page.route("**/artifacts/book-finder/**", lambda route: route.abort())
    page.reload()
    exercise(page, None)
    assert not errors, errors
    browser.close()
