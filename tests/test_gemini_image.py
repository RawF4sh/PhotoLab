"""The Gemini image client, verified with a fake transport: no network, no real key."""

import base64
import io
import json
import pathlib
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

from autoedit.decide import gemini, gemini_image
from autoedit.decide.gemini_image import Count, GeminiImage

KEY = "test-session-key-9f3a"
PROMPT = "  Make the sky   deeper\n\tand keep the skin natural  "


def _pic(size=(300, 200), fmt="JPEG"):
    out = io.BytesIO()
    Image.new("RGB", size, (120, 145, 170)).save(out, format=fmt)
    return out.getvalue()


def _answer(picture=None, mime="image/jpeg", usage=None, **extra):
    block = {"type": "image", "mime_type": mime, "data": base64.b64encode(picture or _pic((64, 64))).decode()}
    body = {"status": "completed", "steps": [{"type": "model_output", "content": [block]}],
            "usage": usage if usage is not None else {"total_tokens": 12, "total_input_tokens": 5, "bogus": 1, "total_output_tokens": -1}}
    body.update(extra)
    return json.dumps(body).encode()


class Fake:
    def __init__(self, answer=None, error=None):
        self.answer = _answer() if answer is None else answer
        self.error, self.calls = error, []

    def __call__(self, body, key):
        self.calls.append((body, key))
        if self.error:
            raise self.error
        return self.answer


def _never(body, key):
    raise AssertionError("the transport must not be called")


def _edit(client, **kw):
    args = {"image": _pic(), "prompt": PROMPT, "api_key": KEY, "allow_generate": True}
    args.update(kw)
    return client.edit(**args)


def _refused(reason, **kw):
    client = GeminiImage(Count(), _never)
    try:
        _edit(client, **kw)
    except gemini.Unavailable as exc:
        assert exc.reason == reason, exc.reason
        assert client.count.status()["calls"] == 0
        return str(exc)
    raise AssertionError("not refused")


def test_payload_is_the_bundles():
    fake = Fake()
    result = _edit(GeminiImage(Count(), fake))
    (body, key), = fake.calls
    payload = json.loads(body)
    assert key == KEY
    assert payload["model"] == "gemini-nano-banana-3" and payload["store"] is False
    assert payload["service_tier"] == "standard"
    text, image = payload["input"]
    assert text == {"type": "text", "text": PROMPT}            # byte for byte
    assert image["type"] == "image" and image["mime_type"] == "image/jpeg"
    assert base64.b64decode(image["data"]) == _pic()
    assert payload["response_format"] == {"type": "image", "mime_type": "image/jpeg", "background": "opaque",
                                          "aspect_ratio": "3:2", "image_size": "2K"}
    assert result["status"] == "ok" and result["aspect_ratio"] == "3:2" and result["image_size"] == "2K"
    assert result["model"] == gemini_image.MODEL
    assert Image.open(io.BytesIO(result["image"])).format == "JPEG"
    assert result["usage"] == {"total_tokens": 12, "total_input_tokens": 5}
    assert result["count"] == {"calls": 1, "remaining_calls": 9, "max_calls": 10}


def test_nearest_aspect_ratio():
    for size, want in (((200, 300), "2:3"), ((300, 200), "3:2"), ((100, 100), "1:1"), ((1600, 900), "16:9")):
        fake = Fake()
        _edit(GeminiImage(Count(), fake), image=_pic(size))
        assert json.loads(fake.calls[0][0])["response_format"]["aspect_ratio"] == want


def test_constants_are_the_bundles():
    assert gemini_image.ENDPOINT == "https://generativelanguage.googleapis.com/v1beta/interactions"
    assert gemini_image.API_REVISION == "2026-05-20" and gemini_image.IMAGE_SIZE == "2K"
    assert gemini_image.MAX_RESPONSE == 48 * 1024 * 1024 and "21:9" in gemini_image.RATIOS


def test_png_answer_is_accepted():
    result = _edit(GeminiImage(Count(), Fake(_answer(_pic((64, 64), "PNG"), "image/png"))))
    assert Image.open(io.BytesIO(result["image"])).format == "PNG"


def test_consent_is_required():
    assert "2560" in _refused("consent", allow_generate=False)
    _refused("consent", allow_generate="yes")
    _refused("consent", allow_generate=1)


def test_bad_keys_never_reach_the_transport():
    for key in (None, "", 5, "a b", "tab\tkey", "ключ", "x" * 513, "key\n", "key\x7f"):
        _refused("missing_key", api_key=key)


def test_bad_images_never_reach_the_transport():
    big = _pic((2561, 100))
    for image in (None, "text", b"", b"not a picture", _pic((50, 50), "PNG"), big, b"\xff\xd8" + b"0" * (16 * 1024 * 1024)):
        _refused("invalid_image", image=image)
    _edit(GeminiImage(Count(), Fake()), image=_pic((2560, 100)))   # the limit itself is fine


def test_bad_prompts_never_reach_the_transport():
    for prompt in (None, 5, b"x", "", "  \n", "x" * 12001):
        _refused("invalid_prompt", prompt=prompt)
    _edit(GeminiImage(Count(), Fake()), prompt="x" * 12000)


def test_the_eleventh_call_is_refused():
    fake = Fake()
    client = GeminiImage(Count(), fake)
    for _ in range(10):
        _edit(client)
    try:
        _edit(client)
        raise AssertionError("not refused")
    except gemini.Unavailable as exc:
        assert exc.reason == "budget" and KEY not in str(exc)
    assert len(fake.calls) == 10
    assert client.count.status() == {"calls": 10, "remaining_calls": 0, "max_calls": 10}


def test_a_failed_call_still_counts_and_is_not_repeated():
    fake = Fake(error=OSError("boom " + KEY))
    client = GeminiImage(Count(2), fake)
    try:
        _edit(client)
    except gemini.Unavailable:
        pass
    assert len(fake.calls) == 1 and client.count.status()["calls"] == 1


def test_count_is_thread_safe():
    count = Count(10)

    def one(_):
        try:
            count.reserve()
            return 1
        except gemini.Unavailable:
            return 0
    with ThreadPoolExecutor(16) as pool:
        assert sum(pool.map(one, range(64))) == 10


def test_the_key_and_prompt_are_in_no_error():
    secret_prompt = "SECRET-PROMPT-text"
    errors = {
        "oserror": OSError(KEY + secret_prompt), "timeout": TimeoutError(KEY),
        "runtime": RuntimeError(KEY + secret_prompt), "unavailable": gemini.Unavailable("provider", "fixed"),
    }
    answers = {"not json": b"{" + KEY.encode(), "not a dict": b"[1]", "incomplete": json.dumps({"status": "failed", "note": KEY}).encode(),
               "no image": json.dumps({"status": "completed", "steps": [], "note": KEY}).encode(),
               "oversized": b"x" * (gemini_image.MAX_RESPONSE + 1), "text": "str answer"}
    cases = [Fake(error=e) for e in errors.values()] + [Fake(answer=a) for a in answers.values()]
    for fake in cases:
        client = GeminiImage(Count(), fake)
        try:
            _edit(client, prompt=secret_prompt)
        except gemini.Unavailable as exc:
            for text in (str(exc), repr(exc), repr(exc.args), exc.reason):
                assert KEY not in text and secret_prompt not in text and "boom" not in text
            assert exc.__cause__ is None
        else:
            raise AssertionError("not refused")
    for text in (repr(client), repr(client.count), repr(client.transport.__class__)):
        assert KEY not in text
    for fn in (_refused,):
        for message in (fn("consent", allow_generate=False), fn("missing_key", api_key="a b" + KEY),
                        fn("invalid_image", image=b"junk"), fn("invalid_prompt", prompt="")):
            assert KEY not in message


def test_an_answer_that_is_not_a_picture():
    for answer in (b"{}", _answer(b"not an image"), _answer(_pic((64, 64), "PNG"), "image/jpeg"),
                   _answer(_pic((64, 64), "WEBP"), "image/webp"), _answer(_pic((8, 8))),
                   _answer(mime="text/plain"), _answer(status="running")):
        client = GeminiImage(Count(), Fake(answer))
        try:
            _edit(client)
            raise AssertionError("accepted")
        except gemini.Unavailable as exc:
            assert exc.reason == "provider"
        assert client.count.status()["calls"] == 1
    two = json.loads(_answer())
    two["steps"][0]["content"].append(two["steps"][0]["content"][0])
    try:
        _edit(GeminiImage(Count(), Fake(json.dumps(two).encode())))
        raise AssertionError("accepted")
    except gemini.Unavailable as exc:
        assert exc.reason == "provider"


def test_an_answer_over_the_size_cap():
    client = GeminiImage(Count(), Fake(b" " * (gemini_image.MAX_RESPONSE + 1)))
    try:
        _edit(client)
        raise AssertionError("accepted")
    except gemini.Unavailable as exc:
        assert exc.reason == "provider"


def test_the_real_transport_follows_no_redirect_and_sends_the_key_only_as_its_header():
    # A server on this computer stands in for Google: nothing leaves the machine.
    import http.server
    import threading
    seen = []

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            seen.append((self.path, {k.lower(): v for k, v in self.headers.items()}, body))
            if self.path == "/moved":
                self.send_response(302)      # the one urllib would follow by itself, as a GET
                self.send_header("Location", f"http://127.0.0.1:{self.server.server_port}/elsewhere")
                self.end_headers()
                return
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"ok": true}')

        do_GET = do_POST

        def log_message(self, *a):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    key, saved = "test-key-in-header-only", gemini_image.ENDPOINT
    try:
        gemini_image.ENDPOINT = f"http://127.0.0.1:{server.server_port}/v1"
        assert gemini_image._transport(b'{"a": 1}', key) == b'{"ok": true}'
        path, headers, body = seen[0]
        assert headers["x-goog-api-key"] == key and key not in path and key.encode() not in body
        assert [k for k, v in headers.items() if key in v] == ["x-goog-api-key"]
        gemini_image.ENDPOINT = f"http://127.0.0.1:{server.server_port}/moved"
        try:
            gemini_image._transport(b"{}", key)
            raise AssertionError("a redirect must be an error")
        except gemini.Unavailable as error:
            assert error.reason == "provider" and key not in str(error)
        assert [p for p, _h, _b in seen] == ["/v1", "/moved"], "the redirect target was never asked"
    finally:
        gemini_image.ENDPOINT = saved
        server.shutdown()
        server.server_close()


def test_the_source_never_reads_the_environment():
    source = pathlib.Path(gemini_image.__file__).read_text(encoding="utf-8")
    assert "environ" not in source and "getenv" not in source
