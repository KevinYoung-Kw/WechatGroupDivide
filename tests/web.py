"""Optional offline browser regression. Run npm run preview, then python tests/web.py.
Requires Python Playwright, Pillow and Chromium. No external requests are allowed.
"""

import base64
import io
import os
import shutil
from zipfile import ZipFile

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

URL = os.getenv("TEST_URL", "http://localhost:8050/")
ROWS = [[1, 1], [1, 2], [2, 2], [2, 3], [3, 3], [1, 3, 3], [2, 3, 3], [3, 3, 3]]


def upload(page, width, height):
    # Independent horizontal and vertical gradients make the source position measurable.
    im = Image.new("RGBA", (width, height))
    draw = ImageDraw.Draw(im)
    for y in range(60):
        for x in range(60):
            draw.rectangle(
                (x * width // 60, y * height // 60, (x + 1) * width // 60, (y + 1) * height // 60),
                (4 * x, 4 * y, 160, 128 if 20 <= x < 40 else 255),
            )
    buf = io.BytesIO()
    im.save(buf, "PNG")
    page.set_input_files(
        "#imageUpload", dict(name="grid.png", mimeType="image/png", buffer=buf.getvalue())
    )
    page.wait_for_selector("#confirmCrop")


def generate(page, n):
    page.click("#confirmCrop")
    page.click("#divideBtn")
    page.wait_for_function(
        "n => document.querySelectorAll('.result-image img').length === n", arg=n
    )
    images = page.locator(".result-image img")
    assert images.evaluate_all("imgs => imgs.map(i => i.alt)") == [f"切片 {i+1}" for i in range(n)]
    return [
        base64.b64decode(src.split(",")[1])
        for src in images.evaluate_all("imgs => imgs.map(i => i.src)")
    ]


def check_zip(page, data):
    with page.expect_download() as download:
        page.click("#downloadAll")
    with ZipFile(download.value.path()) as archive:
        assert len(archive.namelist()) == len(data)
        for i, content in enumerate(data, 1):
            ext = {"PNG": "png", "JPEG": "jpg"}[Image.open(io.BytesIO(content)).format]
            assert archive.read(f"slice_{i}.{ext}") == content


def exercise(browser, mobile):
    page = browser.new_page(
        viewport=dict(width=mobile or 1080, height=820),
        **(dict(is_mobile=True, has_touch=True, user_agent="Android Mobile") if mobile else {}),
    )
    page.set_default_timeout(8000)
    page.route(
        "**/*",
        lambda r: (
            r.continue_()
            if r.request.url.startswith(URL) and "/images/" not in r.request.url
            else r.abort()
        ),
    )
    page.goto(URL)
    for n, rows in enumerate(ROWS[1:], 3):
        page.select_option("#members", str(n))
        upload(page, 1001, 1001)
        data = generate(page, n)
        side = 300 if mobile else 500
        i = 0
        for row, count in enumerate(rows):
            for col in range(count):
                im = Image.open(io.BytesIO(data[i])).convert("RGBA")
                assert im.size == (side, side)
                x = 0.5 + 0.8 * (col - (count - 1) / 2) / max(rows)
                y = 0.5 + (0.8 if n not in (5, 6) else 0.8 * 2 / 3) * (
                    (row + 0.5) / len(rows) - 0.5
                )
                r, g, _, a = im.getpixel((side // 2, side // 2))
                assert abs(r - x * 240) < 8 and abs(g - y * 240) < 8, (n, i, r, g, x, y)
                assert a == (128 if 1 / 3 < x < 2 / 3 else 255), (n, i, a)
                i += 1
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        if not mobile:
            check_zip(page, data)
            with page.expect_download() as single:
                page.locator(".result-image").first.click()
            assert single.value.path().read_bytes() == data[0]
        if os.getenv("SHOTS") and n == 9:
            page.wait_for_timeout(3300)
            page.locator("#resultContainer").screenshot(
                path=f"{os.environ['SHOTS']}/{mobile or 'desktop'}.png"
            )
        print("PASS", mobile or "desktop", n)
        page.click("#resetBtn")
    if not mobile:
        page.set_viewport_size(dict(width=320, height=760))
        check_edges(page)
    page.close()


def check_edges(p):
    p.select_option("#members", "9")
    for w, h in [(1, 1), (907, 301), (301, 907), (6001, 4501)]:
        upload(p, w, h)
        p.click("#resetCrop")
        p.locator("#cropperBox").scroll_into_view_if_needed()
        box = p.locator("#cropperBox").bounding_box()
        p.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        p.mouse.down()
        p.mouse.move(0, 0, steps=4)
        p.mouse.up()
        box = p.locator("#cropperBox").bounding_box()
        img = p.locator("#previewImage").bounding_box()
        assert abs(box["x"] - img["x"]) < 1 and abs(box["y"] - img["y"]) < 1, (box, img)
        data = generate(p, 9)
        assert all(Image.open(io.BytesIO(d)).size == (500, 500) for d in data)
        check_zip(p, data)
        print(
            "PASS edge",
            w,
            h,
            p.eval_on_selector("#previewImage", "i=>[i.naturalWidth,i.naturalHeight]"),
        )
        if w != 6001:
            p.click("#resetBtn")
        else:
            assert p.eval_on_selector("#previewImage", "i => i.naturalWidth") == 3000
    p.set_input_files(
        "#imageUpload", dict(name="broken.png", mimeType="image/png", buffer=b"invalid")
    )
    p.get_by_text("无法读取图片，请重新选择").wait_for()
    check_zip(p, data)
    p.evaluate("""() => {
        const original = HTMLCanvasElement.prototype.toDataURL;
        let count = 0;
        HTMLCanvasElement.prototype.toDataURL = function(...args) {
            if (++count === 3) {
                HTMLCanvasElement.prototype.toDataURL = original;
                return 'data:,';
            }
            return original.apply(this,args);
        };
    }""")
    p.click("#divideBtn")
    p.get_by_text("生成切片失败，请重试").wait_for()
    assert p.is_enabled("#divideBtn")
    check_zip(p, data)
    p.select_option("#members", "4")
    p.click("#divideBtn")
    p.wait_for_function("document.querySelectorAll('.result-image img').length === 4")
    print("PASS failure/retry")

    p.evaluate("""() => {
        const original = URL.createObjectURL;
        URL.createObjectURL = () => {
            URL.createObjectURL = original;
            throw new Error("simulated download failure");
        };
    }""")
    p.click("#downloadAll")
    p.get_by_text("下载切片失败，请重试").wait_for()
    with p.expect_download() as retry:
        p.click("#downloadAll")
    with ZipFile(retry.value.path()) as archive:
        assert len(archive.namelist()) == 4 and archive.testzip() is None
    print("PASS download retry")


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=shutil.which("chromium"))
        for width in (0, 320, 390):
            exercise(browser, width)
        browser.close()
