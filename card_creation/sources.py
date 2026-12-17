"""Timed sources and opt-in retrieval. Remote payloads are never executed."""
from datetime import datetime, timezone
import hashlib
import http.client
from importlib.metadata import version
import json
import math
import re
import shutil
from time import monotonic
from urllib.parse import urldefrag, urljoin, urlsplit

TYPES = {"text/plain": ".txt", "text/html": ".html", "application/pdf": ".pdf"}
LIMIT = 8 * 1024 * 1024
VIDEO_ID = r"[a-zA-Z0-9_-]{11}"
LANGUAGE = r"[a-zA-Z]{2,8}(?:-[a-zA-Z0-9]+)*"


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def timed_sections(segments):
    if not isinstance(segments, list) or not segments:
        raise ValueError("expected a nonempty transcript segment array")
    result = []
    previous = 0
    for i, item in enumerate(segments, 1):
        if not isinstance(item, dict) or not ({"text", "start", "duration"} <= item.keys()
                                             <= {"text", "start", "duration", "speaker"}):
            raise ValueError(f"invalid segment fields at cue {i}")
        for key in ("text", "speaker"):
            if key in item and (not isinstance(item[key], str) or not item[key].strip()
                                or re.search(r"[\x00\ud800-\udfff]", item[key])):
                raise ValueError(f"invalid {key} at cue {i}")
        start, duration = item["start"], item["duration"]
        if (any(type(n) not in (int, float) or not 0 <= n < math.inf for n in (start, duration))
                or not duration or start < previous):
            raise ValueError(f"invalid or out-of-order timing at cue {i}")
        previous = start
        result.append(dict(ref=f"cue:{i}", **item))
    return result


def milliseconds(stamp):
    parts = re.split("[:,.]", stamp)
    h, m, s, ms = map(int, (["0"] if len(parts) == 3 else []) + parts)
    return ((h * 60 + m) * 60 + s) * 1000 + ms


def subtitles(text, vtt):
    blocks = re.split(r"\n[ \t]*\n(?:[ \t]*\n)*", text.strip("\n"))
    if vtt:
        header = blocks.pop(0)
        if not re.fullmatch(r"WEBVTT(?:[ \t][^\n]*)?(?:\n[^\n]+)*", header) or "-->" in header:
            raise ValueError("invalid WebVTT header")
    clock = r"(?:[0-9]{2,9}:)?[0-5][0-9]:[0-5][0-9]\.[0-9]{3}" if vtt else (
        r"[0-9]{2,9}:[0-5][0-9]:[0-5][0-9],[0-9]{3}")
    settings = r"(?:[ \t]+(?:align|line|position|size|vertical|region):\S+)*" if vtt else ""
    segments = []
    for block in blocks:
        lines = block.split("\n")
        if vtt and re.match(r"^(?:NOTE(?:[ \t]|$)|STYLE$|REGION$)", lines[0]):
            if "-->" in block:
                raise ValueError("invalid WebVTT metadata")
            continue
        if not vtt:
            if not re.fullmatch("[0-9]+", lines.pop(0).strip()):
                raise ValueError("expected numeric SRT cue identifier")
        elif "-->" not in lines[0]:
            lines.pop(0)
        timing = re.fullmatch(fr"({clock})[ \t]+-->[ \t]+({clock}){settings}",
                              lines.pop(0).strip() if lines else "")
        payload = "\n".join(lines)
        if not timing or "-->" in payload:
            raise ValueError("invalid subtitle cue or missing separator")
        start, end = map(milliseconds, timing.groups())
        item = dict(start=start / 1000, duration=(end - start) / 1000, text=payload)
        if vtt and re.search(r"<v[ .>]", payload):
            voice = re.fullmatch(r"<v(?:\.\S+)?[ \t]+([^<>\n]+)>(.*?)(?:</v>)?", payload, re.S)
            if not voice or re.search(r"</?v[ .>]", voice[2]):
                raise ValueError("expected a single voice per WebVTT cue")
            item.update(speaker=voice[1].strip(), text=voice[2])
        segments.append(item)
    return timed_sections(segments)


def url_parts(url):
    try:
        parsed = urlsplit(url)
        if (parsed.scheme in ("http", "https") and parsed.hostname and parsed.username is None
                and url.isascii() and not re.search(r"[\s\\\x00-\x1f\x7f]", url)
                and parsed.port != 0):
            return parsed
    except ValueError:
        pass
    raise ValueError("expected an ASCII HTTP(S) URL without credentials")


def read_article(reply, deadline):
    if reply.status != 200:
        raise ValueError(f"article unavailable (HTTP {reply.status})")
    content_type = reply.getheader("Content-Type", "").lower()
    mime = content_type.split(";")[0].strip()
    charset = re.search(r"""charset\s*=\s*["']?([^\s;"']+)""", content_type)
    if charset and charset[1] not in ("utf-8", "utf8", "us-ascii"):
        raise ValueError("article requires UTF-8 text")
    if mime not in TYPES or reply.getheader("Content-Encoding", "identity").lower() != "identity":
        raise ValueError("unsupported article type or encoding")
    length = reply.getheader("Content-Length")
    if length is not None and (not re.fullmatch("[0-9]{1,10}", length) or int(length) > LIMIT):
        raise ValueError("invalid or excessive download size (8 MiB limit)")
    data = bytearray()
    while len(data) <= LIMIT:
        part = reply.read1(min(65536, LIMIT + 1 - len(data)))
        if monotonic() > deadline:
            raise TimeoutError
        if not part:
            break
        data.extend(part)
    if len(data) > LIMIT:
        raise ValueError("article exceeds 8 MiB limit")
    if not data or (length is not None and int(length) != len(data)):
        raise ValueError("empty or incomplete article download")
    if (mime == "application/pdf") != data.startswith(b"%PDF-"):
        raise ValueError("PDF signature and article type disagree")
    return mime, bytes(data)


def article(url):
    url_parts(url)
    requested = current = urldefrag(url).url
    deadline = monotonic() + 30
    for _ in range(6):
        parts = url_parts(current)
        client = http.client.HTTPSConnection if parts.scheme == "https" else http.client.HTTPConnection
        conn = client(parts.hostname, parts.port, timeout=8)
        try:
            target = (parts.path or "/") + ("?" + parts.query if parts.query else "")
            conn.request("GET", target, headers={"Accept": ", ".join(TYPES)})
            reply = conn.getresponse()
            if reply.status in (301, 302, 303, 307, 308):
                location = reply.getheader("Location")
                if not location or monotonic() > deadline:
                    raise ValueError("missing or timed out article redirect")
                try:
                    dest = urldefrag(urljoin(current, location)).url
                except ValueError:
                    raise ValueError("malformed article redirect") from None
                if parts.scheme == "https" and url_parts(dest).scheme != "https":
                    raise ValueError("unsafe article redirect")
                current = dest
                continue
            mime, data = read_article(reply, deadline)
            return "article" + TYPES[mime], data, dict(
                kind="article", requested_url=requested, final_url=current, content_type=mime)
        except TimeoutError:
            raise ValueError("article download timed out") from None
        except (http.client.HTTPException, OSError, UnicodeError, OverflowError):
            raise ValueError("article download failed or unavailable") from None
        finally:
            conn.close()
    raise ValueError("too many article redirects")


def check_article(data, mime, sections):
    if mime == "application/pdf":
        return
    raw = data.decode("utf-8-sig")
    visible = " ".join(" ".join(s["text"] for s in sections).casefold().split())
    if mime == "text/plain" and re.search(r"<(?:!doctype html|html|body|script)\b", raw, re.I):
        raise ValueError("HTML returned as plain text")
    if (re.search(r"enable (?:javascript|cookies)|just a moment|checking your browser|"
                  r"(?:javascript|authentication|cookies) (?:is |are )?required|"
                  r"verify (?:that )?you are human|access denied|captcha|"
                  r"(?:sign in|log in|login|subscribe) (?:to|or|required)|"
                  r"^(?:please )?(?:sign in|log in|login)\b", visible)
            or re.search(r"<(?:title|h1)\b[^<>]*>\s*(?:sign in|log in|login)\b", raw, re.I)
            or re.search(r"""<input\b[^<>]*type\s*=\s*["']?password|/cdn-cgi/challenge""", raw, re.I)):
        raise ValueError("possible login or challenge page, supply authorized local text")


def video_client():
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
        from requests import Session
        if not callable(YouTubeTranscriptApi.fetch):
            raise ImportError

        class TimedSession(Session):
            def request(self, *args, **kwargs):
                kwargs.setdefault("timeout", 10)
                return super().request(*args, **kwargs)

        session = TimedSession()
        session.trust_env = False
        return YouTubeTranscriptApi(http_client=session)
    except (ImportError, AttributeError, TypeError):
        raise ValueError("video unavailable, install youtube-transcript-api 1.x or use a supplied transcript") from None


def status():
    try:
        video_client()
        video = dict(available=True, version=version("youtube-transcript-api"))
    except (ValueError, ImportError):
        video = dict(available=False, requires="youtube-transcript-api 1.x")
    return dict(video=video, pdf=dict(available=bool(shutil.which("pdftotext"))),
                url="stdlib http.client", supplied=["srt", "vtt", "json"], network_checked=False)


def video(video_id, language):
    if not re.fullmatch(VIDEO_ID, video_id) or not re.fullmatch(LANGUAGE, language):
        raise ValueError("expected an 11-character YouTube video ID and language code")
    client = video_client()
    try:
        track = client.fetch(video_id, languages=[language])
        if track.video_id != video_id or track.language_code != language:
            raise ValueError
        items = [dict(start=s.start, duration=s.duration, text=s.text) for s in track.snippets]
        timed_sections(items)
        return "youtube.json", canonical(items), dict(
            kind="youtube", video_id=video_id, language_code=language, is_generated=track.is_generated)
    except Exception as exc:
        # Provider errors can contain entire responses and signed URLs.
        reason = {"TranscriptsDisabled": "captions disabled", "NoTranscriptFound": "try another language",
                  "VideoUnavailable": "private or unavailable", "VideoUnplayable": "private or restricted"}
        detail = reason.get(type(exc).__name__, "check access and retry")
        raise ValueError(f"video transcript unavailable ({detail}), or use a supplied transcript") from None


def remote_key(source, fingerprint, provenance):
    """Keep identical bytes from distinct origins separate. A repeat fetch retains the first date."""
    if (not isinstance(provenance, dict) or not isinstance(fingerprint, str)
            or not re.fullmatch("[a-f0-9]{64}", fingerprint)):
        raise ValueError("invalid remote provenance")
    p = provenance.copy()
    stamp = p.pop("fetched_at", None)
    if not isinstance(stamp, str) or datetime.fromisoformat(stamp).tzinfo != timezone.utc:
        raise ValueError("invalid fetch time")
    if p.get("kind") == "article":
        if (p.keys() != {"kind", "requested_url", "final_url", "content_type"}
                or not isinstance(p["content_type"], str) or p["content_type"] not in TYPES
                or source != "article" + TYPES[p["content_type"]]
                or not all(isinstance(p[k], str) and url_parts(p[k]) for k in ("requested_url", "final_url"))):
            raise ValueError("invalid article provenance")
    elif (p.keys() != {"kind", "video_id", "language_code", "is_generated"}
          or p["kind"] != "youtube" or source != "youtube.json" or type(p["is_generated"]) is not bool
          or not isinstance(p["video_id"], str) or not re.fullmatch(VIDEO_ID, p["video_id"])
          or not isinstance(p["language_code"], str) or not re.fullmatch(LANGUAGE, p["language_code"])):
        raise ValueError("invalid video provenance")
    return hashlib.sha256(canonical([p, fingerprint])).hexdigest()
