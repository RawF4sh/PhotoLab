"""One Gemini image edit per call, from a copy of up to 2560 pixels. No retry, no SDK.

The request contract (endpoint, revision, model, payload, status messages, how the picture is
taken out of the answer) is the owner's PhotoLab client, unchanged. The differences are that the
key arrives only as an argument (nothing here reads any setting or file for it), that every
failure is a `gemini.Unavailable` with a fixed message, and that a session count is reserved
before the request. Neither the key, the prompt nor the provider's answer ever enters a message.
"""

from __future__ import annotations

import base64
import binascii
import io
import json
import math
import socket
import threading
import urllib.error
import urllib.request

from PIL import Image

from .gemini import Unavailable

ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/interactions"
API_REVISION = "2026-05-20"
MODEL = "gemini-nano-banana-3"
IMAGE_SIZE = "2K"
MAX_RESPONSE = 48 * 1024 * 1024
RATIOS = ("1:1", "3:2", "2:3", "3:4", "4:3", "4:5", "5:4", "9:16", "16:9", "21:9",
          "1:4", "4:1", "1:8", "8:1")
TIMEOUT = 240
MAX_SIDE = 2560
MAX_IMAGE_BYTES = 16 * 1024 * 1024
MAX_PROMPT = 12000
_USAGE = ("total_input_tokens", "total_output_tokens", "total_thought_tokens", "total_tokens")
_STATUS = {
    400: "Gemini rejected the request. Check the image and prompt",
    401: "Gemini API key invalid",
    403: "Gemini access denied. Check the API key, billing and model access",
    404: "Gemini model or API unavailable",
    429: "Gemini quota exhausted. Check billing and project limits",
    503: "Gemini is temporarily unavailable. Please try again later",
}
_NOT_RETRIED = ". The request was not retried. Your local edit is unchanged."


class Count:
    """An in-memory app-session cap on image requests, reserved before the transport is called.

    A failed request keeps its reservation: a timeout does not prove the provider did no work.
    """

    def __init__(self, max_calls=10):
        if type(max_calls) is not int or max_calls < 1:
            raise ValueError("max_calls must be a positive integer")
        self.max_calls, self.calls = max_calls, 0
        self._lock = threading.Lock()

    def reserve(self):
        with self._lock:
            if self.calls >= self.max_calls:
                raise Unavailable("budget", "This app session has reached its limit of Gemini picture requests. Your local edit is unchanged.")
            self.calls += 1

    def status(self):
        with self._lock:
            return {"calls": self.calls, "remaining_calls": self.max_calls - self.calls,
                    "max_calls": self.max_calls}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    # Never forward the key to a redirect target, even on provider errors.
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _transport(body, key):
    """One HTTPS POST to Google; returns the raw answer. The provider's error text is dropped."""
    request = urllib.request.Request(
        ENDPOINT, data=body, method="POST",
        headers={"Content-Type": "application/json", "Api-Revision": API_REVISION, "x-goog-api-key": key})
    try:
        with urllib.request.build_opener(_NoRedirect()).open(request, timeout=TIMEOUT) as response:
            raw = response.read(MAX_RESPONSE + 1)
    except urllib.error.HTTPError as exc:
        raise Unavailable("provider", _STATUS.get(exc.code, f"Gemini returned HTTP {int(exc.code)}") + _NOT_RETRIED) from None
    except (TimeoutError, socket.timeout, urllib.error.URLError, OSError):
        raise Unavailable("timeout", "The connection to Gemini was interrupted or timed out. The request may have been processed"
                          + _NOT_RETRIED) from None
    if len(raw) > MAX_RESPONSE:
        raise Unavailable("invalid_response", "The Gemini response exceeded the size limit. Your local edit is unchanged.")
    return raw


def _ratio(width, height):
    return min(RATIOS, key=lambda r: abs(math.log((int(r.split(":")[0]) / int(r.split(":")[1])) / (width / height))))


def _picture(response):
    """The one final image in a completed answer, as bytes; a ValueError for anything else."""
    if not isinstance(response, dict) or response.get("status") != "completed":
        raise ValueError("not completed")
    steps = response.get("steps")
    if not isinstance(steps, list):
        raise ValueError("no steps")
    images = []
    # ThoughtStep.summary can contain draft images. Accept only final output.
    for step in steps:
        if isinstance(step, dict) and step.get("type") == "model_output" and isinstance(step.get("content"), list):
            images.extend(b for b in step["content"]
                          if isinstance(b, dict) and b.get("type") == "image" and not b.get("thought"))
    if len(images) != 1:
        raise ValueError("not exactly one image")
    block = images[0]
    formats = {"image/png": "PNG", "image/jpeg": "JPEG"}
    if block.get("mime_type") not in formats or not isinstance(block.get("data"), str):
        raise ValueError("unsupported format")
    try:
        raw = base64.b64decode(block["data"], validate=True)
        with Image.open(io.BytesIO(raw)) as image:
            if (image.format != formats[block["mime_type"]] or min(image.size) < 32
                    or image.width * image.height > 40_000_000 or getattr(image, "n_frames", 1) != 1):
                raise ValueError("bad picture")
            image.verify()
    except (OSError, binascii.Error, Image.DecompressionBombError):
        raise ValueError("corrupt picture") from None
    return raw


def _check_image(image):
    if not isinstance(image, bytes) or not image or len(image) > MAX_IMAGE_BYTES:
        raise Unavailable("invalid_image", "The picture to send must be a JPEG of at most 16 MiB. Nothing was sent.")
    try:
        with Image.open(io.BytesIO(image)) as opened:
            ok = opened.format == "JPEG" and 1 <= min(opened.size) and max(opened.size) <= MAX_SIDE
            size = opened.size
    except (OSError, Image.DecompressionBombError):
        ok = False
    if not ok:
        raise Unavailable("invalid_image", "The picture to send must be a JPEG of at most 2560 pixels on its longest side. Nothing was sent.")
    return size


class GeminiImage:
    def __init__(self, count=None, transport=None):
        self.count = count if count is not None else Count()
        self.transport = transport if transport is not None else _transport

    def edit(self, *, image, prompt, api_key, allow_generate=False):
        if allow_generate is not True:
            raise Unavailable("consent", "Allow this request to send a copy of your photo (up to 2560 pixels) and your prompt to Google first. Nothing was sent.")
        if not isinstance(api_key, str) or not api_key:
            raise Unavailable("missing_key", "Add a Gemini API key for this session.")
        if len(api_key) > 512 or any(not 33 <= ord(c) <= 126 for c in api_key):
            raise Unavailable("missing_key", "The Gemini API key has an invalid format.")
        width, height = _check_image(image)
        if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > MAX_PROMPT:
            raise Unavailable("invalid_prompt", "Enter a prompt of 1 to 12,000 characters. Nothing was sent.")
        aspect = _ratio(width, height)
        payload = {"model": MODEL, "store": False, "service_tier": "standard",
                   "input": [{"type": "text", "text": prompt},
                             {"type": "image", "mime_type": "image/jpeg",
                              "data": base64.b64encode(image).decode("ascii")}],
                   "response_format": {"type": "image", "mime_type": "image/jpeg", "background": "opaque",
                                       "aspect_ratio": aspect, "image_size": IMAGE_SIZE}}
        body = json.dumps(payload).encode("utf-8")
        self.count.reserve()
        try:
            raw = self.transport(body, api_key)
            if not isinstance(raw, bytes) or len(raw) > MAX_RESPONSE:
                raise ValueError("oversized response")
            response = json.loads(raw)
            picture = _picture(response)
        except Unavailable:
            raise
        except (TimeoutError, OSError):
            raise Unavailable("timeout", "Gemini did not respond. The request may have been processed" + _NOT_RETRIED) from None
        except Exception:
            raise Unavailable("provider", "Gemini did not return a usable picture" + _NOT_RETRIED) from None
        usage = response.get("usage")
        usage = {k: usage[k] for k in _USAGE
                 if isinstance(usage, dict) and type(usage.get(k)) is int and usage[k] >= 0}
        return {"status": "ok", "image": picture, "model": MODEL, "image_size": IMAGE_SIZE,
                "aspect_ratio": aspect, "usage": usage, "count": self.count.status()}
