"""Normal collection and media sync via the stateless loopback Anki MCP server."""
import http.client
import json
import re
import time

if __package__:
    from .anki_publish import Failure, require, unique_object
else:
    from anki_publish import Failure, require, unique_object


DEFAULT_PORT = 3141
MAX_POLLS = 60
TIMEOUT = 5
LIMIT = 256 * 1024
INVALID = "sync_invalid_response"
OUTCOMES = ("NO_CHANGES", "NORMAL_SYNC")


def decode(data):
    try:
        return json.loads(data, object_pairs_hook=unique_object)
    except (ValueError, RecursionError, Failure):
        raise Failure(INVALID) from None


def response_body(response):
    mime = response.headers.get_content_type()
    if mime == "application/json":
        data = response.read(LIMIT + 1)
        require(len(data) <= LIMIT, INVALID)
        return decode(data)
    require(mime == "text/event-stream", INVALID)
    # Read a complete event without waiting for the server to close the stream.
    remaining = LIMIT
    lines = []
    while remaining:
        line = response.readline(remaining)
        require(line.endswith(b"\n"), INVALID)
        remaining -= len(line)
        line = line.rstrip(b"\r\n")
        if line.startswith(b"data:"):
            lines.append(line[5:].removeprefix(b" "))
        elif not line and lines:
            message = decode(b"\n".join(lines))
            if isinstance(message, dict) and "method" in message and "id" not in message:
                lines.clear()  # MCP notification
                continue
            return message
    raise Failure(INVALID)


def provider_error(value):
    # Classify locally. Never copy provider messages, URLs or credentials to the journal.
    detail = json.dumps(value).lower()
    if "not_found" in detail or "not found" in detail or "expired" in detail:
        return "sync_job_not_found"
    if any(word in detail for word in ("auth", "login", "log in", "credential")):
        return "sync_auth_error"
    if "cancel" in detail:
        return "sync_cancelled"
    if "conflict" in detail or "full_sync" in detail:
        return "sync_conflict"
    return "sync_error"


class SyncClient:
    """Initialize once per invocation. Only an empty start or a job-ID poll is allowed."""

    def __init__(self, port=DEFAULT_PORT):
        require(1 <= port <= 65535, "invalid_sync_port")
        self.port = port
        self.sequence = 0
        self.version = None
        init = self.post("initialize", dict(protocolVersion="2025-06-18", capabilities={},
                         clientInfo=dict(name="anki-pattern", version="0.3.0")))
        version = init.get("protocolVersion")
        require(version in ("2025-03-26", "2025-06-18", "2025-11-25"), INVALID)
        self.version = version
        self.post("notifications/initialized", {}, notification=True)

    def post(self, method, params, notification=False):
        payload = dict(jsonrpc="2.0", method=method, params=params)
        if not notification:
            self.sequence += 1
            payload["id"] = self.sequence
        headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if self.version:
            headers["MCP-Protocol-Version"] = self.version
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=TIMEOUT)
        try:
            conn.request("POST", "/", json.dumps(payload), headers)
            with conn.getresponse() as response:
                require(response.status not in (401, 403), "sync_auth_error")
                if notification:
                    require(response.status in (200, 202, 204), "sync_http_error")
                    return
                require(response.status == 200, "sync_http_error")
                reply = response_body(response)
        except TimeoutError:
            raise Failure("sync_timeout") from None
        except (OSError, http.client.HTTPException):
            raise Failure("sync_transport_error") from None
        finally:
            conn.close()
        require(isinstance(reply, dict) and reply.get("jsonrpc") == "2.0"
                and type(reply.get("id")) is int and reply["id"] == self.sequence, INVALID)
        if "error" in reply:
            raise Failure(provider_error(reply["error"]))
        result = reply.get("result")
        require(isinstance(result, dict), INVALID)
        return result

    def sync(self, job_id):
        args = {} if job_id is None else {"job_id": job_id}
        result = self.post("tools/call", dict(name="sync", arguments=args))
        if result.get("isError") is True:
            raise Failure(provider_error(result))
        require(result.get("isError", False) is False, INVALID)
        if "structuredContent" in result:
            snapshot = result["structuredContent"]
        else:
            content = result.get("content")
            require(isinstance(content, list) and len(content) == 1 and isinstance(content[0], dict)
                    and content[0].get("type") == "text" and isinstance(content[0].get("text"), str),
                    INVALID)
            snapshot = decode(content[0]["text"])
        require(isinstance(snapshot, dict), INVALID)
        return snapshot


def valid_id(value):
    return isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9_-]{1,128}", value)


def pending():
    return dict(requested=False, job_id=None, status=None, phase=None, error=None,
                result=None, confirmed=False)


def confirmed(sync):
    return (sync["confirmed"] is True and sync["requested"] is True and valid_id(sync["job_id"])
            and sync["status"] == "success" and sync["phase"] == "done" and sync["error"] is None
            and isinstance(sync["result"], dict) and sync["result"].get("outcome") in OUTCOMES
            and sync["result"].get("media_error", False) is None)


def observe(sync, snapshot):
    job = snapshot.get("job_id")
    require(valid_id(job) and sync["job_id"] in (None, job), INVALID)
    sync["job_id"] = job
    status = snapshot.get("status")
    require(status in ("running", "success", "error", "conflict", "cancelled"), INVALID)
    sync.update(status=status, phase=None, error=None, result=None)
    require(status != "conflict" and snapshot.get("required") is None
            and not snapshot.get("legal_directions"), "sync_conflict")
    require(status != "cancelled", "sync_cancelled")
    if status == "error" or snapshot.get("error") is not None:
        raise Failure(provider_error(snapshot.get("error")))
    if status == "running":
        return
    result = snapshot.get("result")
    require(snapshot.get("phase") == "done" and "error" in snapshot
            and "required" in snapshot and snapshot.get("legal_directions") == []
            and isinstance(result, dict) and result.get("outcome") in OUTCOMES
            and "media_error" in result, "sync_unconfirmed")
    sync["phase"] = "done"
    sync["result"] = dict(outcome=result["outcome"], media_error=None)
    if result["media_error"] is not None or snapshot.get("media_error") is not None:
        sync["result"]["media_error"] = "sync_media_error"
        raise Failure("sync_media_error")


def finalize(sync, port, check_profile, persist):
    """Journal intent before dispatch. Once requested, even a lost reply forbids another start."""
    if sync["requested"]:
        require(valid_id(sync["job_id"]), "sync_start_uncertain")
    client = SyncClient(port)
    check_profile()
    if not sync["requested"]:
        sync["requested"] = True
        persist("sync_requested")
        observe(sync, client.sync(None))
        persist("sync_started")
    for attempt in range(MAX_POLLS):
        if attempt:
            time.sleep(1)
        observe(sync, client.sync(sync["job_id"]))
        if sync["status"] == "success":
            check_profile()
            sync["confirmed"] = True
            return
    raise Failure("sync_timeout")
