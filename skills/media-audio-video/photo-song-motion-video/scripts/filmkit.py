"""sheet.py와 render.py가 함께 쓰는 부품: 작은 웹 서버와 크롬 페이지."""
import contextlib
import functools
import http.server
import pathlib
import shutil
import sys
import threading


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


@contextlib.contextmanager
def film_page(project):
    """project/film.html을 열고 (page, info, errors)를 준다. 페이지 오류는 errors에 쌓인다.
    file://로 열면 캔버스가 오염되어 toDataURL이 막히므로 늘 http로 연다."""
    from playwright.sync_api import sync_playwright

    root = pathlib.Path(project).resolve()
    if not (root / "film.html").exists():
        sys.exit(f"film.html이 없습니다: {root}")
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(root)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    errors = []
    chrome = next((p for p in map(shutil.which, ("google-chrome", "chromium", "chromium-browser")) if p), None)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=chrome) if chrome else p.chromium.launch()
        pg = b.new_page(viewport={"width": 400, "height": 300})
        pg.on("pageerror", lambda e: errors.append(str(e)))
        try:
            pg.goto(f"http://127.0.0.1:{srv.server_port}/film.html")
            try:
                info = pg.evaluate("window.ready")
            except Exception as e:
                sys.exit(f"페이지를 준비하지 못했습니다: {e}\n{errors}")
            if not info:
                sys.exit(f"window.ready가 없습니다(스크립트 오류): {errors}")
            yield pg, info, errors
        finally:
            b.close()
            srv.shutdown()
