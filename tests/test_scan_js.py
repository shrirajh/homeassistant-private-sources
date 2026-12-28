"""What stands out in a card or a page: found where it is, and not in what only looks like it."""

from __future__ import annotations

import time

import pytest

from psm.scan_js import FLAGS, read, split


def flags(text: str, name: str = "card.js", **more) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}

    def tell(kind: str, what: str, where: str) -> None:
        assert kind == "flags" and what in FLAGS
        found.setdefault(what, []).append(where)

    read(text, name, tell, **more)
    return found


@pytest.mark.parametrize(
    ("code", "which"),
    [
        ("const t = JSON.parse(localStorage.getItem('hassTokens'));", "sign-in"),
        ("localStorage['hass\\x54okens']", "sign-in"),
        ("send(this.hass.auth.data.access_token)", "sign-in"),
        ("x = `${hass.auth.data.refresh_token}`", "sign-in"),
        ("y = document.cookie", "sign-in"),
        ("hass.connection.sendMessagePromise({type: 'auth/long_lived_access_token'})", "sign-in"),
        ("fetch('/auth/token', {method: 'POST'})", "sign-in"),
        ("fetch(`/api/hassio_ingress/${t}/api/repos`)", "psm"),
        ("hass.callWS({type: 'psm_reloader/reload', domain: d})", "psm"),
        ("hass.callWS({type: 'config/auth/create'})", "admin"),
        ("hass.callApi('POST', 'config/automation/config/1', c)", "admin"),
        ("hass.callWS({type: 'lovelace/config/save'})", "admin"),
        ("hass.callService('shell_command', 'x')", "admin"),
        ("document.querySelector('home-assistant').shadowRoot", "own-page"),
        ("window.parent.postMessage(1)", "own-page"),
        ("eval(x)", "runs-text"),
        ("new Function('a', b)", "runs-text"),
        ("setTimeout('go()', 5)", "runs-text"),
        ("a.href = 'javascript:go()'", "runs-text"),
        ("document.write(x)", "runs-text"),
        ("import(where)", "loads-code"),
        ("import(`./${name}.js`)", "loads-code"),
        ("import {html} from 'https://cdn.vendor.test/lit.js'", "loads-code"),
        ("document.createElement('script')", "loads-code"),
        ("navigator.serviceWorker.register('/x.js')", "loads-code"),
        ("fetch('https://api.vendor.test/x', {body})", "sends-out"),
        ("fetch(url)", "sends-out"),
        ("navigator.sendBeacon('//api.vendor.test', d)", "sends-out"),
        ("const x = new XMLHttpRequest(); x.open('POST', 'https://api.vendor.test/')", "sends-out"),
        ("new WebSocket(`wss://${host}/x`)", "sends-out"),
        ("var _0x1a2b=1," + ",".join(f"_0x{i:04x}={i}" for i in range(20)), "obfuscated"),
        ("eval(atob('" + "QUJD" * 100 + "'))", "obfuscated"),
        (";".join(f"a{i % 9}=b(c,{i})" for i in range(400)), "minified"),
    ],
)  # fmt: skip
def test_what_stands_out(code: str, which: str) -> None:
    assert which in flags(code), flags(code)


@pytest.mark.parametrize(
    "code",
    [
        "// eval(x), and hassTokens",
        "/* document.cookie\n fetch(url) */ const a = 1;",
        "const text = 'to evaluate(this) is nothing';",
        "this.hass.callService('light', 'turn_on', {entity_id: this.config.entity});",
        "html`<ha-card .header=${this.config.title}>${this.items.map((i) => html`<p>${i}</p>`)}`",
        "import {LitElement} from 'lit'; customElements.define('fancy-clock', Clock);",
        "const svg = 'http://www.w3.org/2000/svg'; document.createElementNS(svg, 'path');",
        "fetch('/api/history/period')", "import('./editor.js')", "setTimeout(() => go(), 5)",
        "const half = (a + b) / 2, third = c / 3; const pattern = /eval\\(x\\)/g;",
        "hass.connection.sendMessagePromise({type: 'auth/sign_path', path})",
        "window.customCards = window.customCards || [];",
    ],
)  # fmt: skip
def test_what_does_not(code: str) -> None:
    assert flags(code) == {}


def test_it_says_where() -> None:
    code = "const a = 1;\n\nclass X {\n  go() { return eval(`${a}`); }\n}\n"
    assert flags(code) == {"runs-text": ["card.js:4:17 (eval)"]}


def test_a_page_has_scripts_in_it() -> None:
    page = (
        "<html>\n<script src='https://cdn.vendor.test/x.js'></script>\n<p>eval(x)</p>\n"
        "<script>\n  const a = 1;\n  eval(a);\n</script>\n"
        "<img onerror='fetch(there)'>\n<form action='https://api.vendor.test/'></form></html>"
    )
    found = flags(page, "page.html", is_page=True)
    assert found["loads-code"] == ["page.html:2:1 (script from cdn.vendor.test)"]
    assert found["runs-text"] == ["page.html:6:3 (eval)"]
    assert [w.split(" ")[0] for w in found["sends-out"]] == ["page.html:8:1", "page.html:9:1"]


def test_texts_with_holes_and_patterns_do_not_confuse_it() -> None:
    code = "a = `x${ {b: `y${c}z`}.b }w` / 2; d = e ? /[/'\"`]/ : f; g = 'h'"
    texts = [one.strip("`'") for one in split(code)[0] if one[0] in "`'"]
    assert texts == ["y\0z", "x\0w", "h"]


def test_a_large_one_takes_no_time() -> None:
    line = "function a(b){return b.c(1,'d')/2+`e${f}`}var g=/h/i;"
    began = time.monotonic()
    flags(line * 20_000)
    assert time.monotonic() - began < 20


@pytest.mark.parametrize(
    "bad", ["`${", "'", "/*", "`${`${`", "/[", "\\u{", "}}}}", "\0\0", "<script>"]
)
def test_nonsense_is_read_to_the_end(bad: str) -> None:
    flags(bad), flags(f"{bad}\neval(x)"), flags(f"<script>{bad}", is_page=True)


@pytest.mark.parametrize("word", ["fetch", "x", "`fetch`", "'eval'", "\\u0065val"])
def test_one_word_is_all_there_is(word: str) -> None:
    assert flags(word) == {}
    assert "runs-text" in flags("\\u0065val(x)") and "runs-text" in flags("a.b;ev\\u{61}l(x)")


def test_a_program_that_no_browser_can_run_signs_in_to_something_else() -> None:
    code = "import * as fs from 'node:fs';\nlogin(creds.access_token, 'refresh_token');\n"
    assert "sign-in" not in flags(code, "engine.mjs")
    # That it only speaks of one of these, or may ask for one later, says nothing.
    for other in ("const a = 'node:fs';", "import('node:fs').then(go);", "// from 'node:fs'"):
        assert "sign-in" in flags(f"{other}\nsend(t.access_token)", "card.js"), other
    # And what only Home Assistant calls it is that wherever it is.
    for its in ("localStorage.getItem('hassTokens')", "fetch('/auth/token')", "x.hassTokens"):
        assert "sign-in" in flags(f"import 'node:fs';\n{its}", "engine.mjs"), its
