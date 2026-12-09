#!/usr/bin/env python3
"""Check that a phpBB Docker image serves the installer and its stylesheets.

Examples:
  ./smoke-test.py ./3.3
  ./smoke-test.py --image phpbb-ci:smoke --platform linux/arm64

Requires Python 3 and a local Docker daemon. The test builds an image or uses
an existing local image, then checks the installer welcome page and linked CSS
without running the installer. It removes the test container and any image it
built on exit.
"""

import argparse
import os
import shutil
import signal
import subprocess
import sys
import time
from contextlib import suppress
from html.parser import HTMLParser
from http.client import HTTPException
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
from uuid import uuid4

STARTUP_TIMEOUT = 60
REQUEST_TIMEOUT = 3
REQUEST_ERRORS = (OSError, HTTPException, ValueError)


def docker(*args, check=True, **kwargs):
    return subprocess.run(["docker", *args], check=check, text=True, **kwargs)


def proxy_build_args():
    """Forward set proxy variables without putting values on the command line."""
    args = []
    for name in ("HTTP_PROXY", "HTTPS_PROXY", "FTP_PROXY", "ALL_PROXY", "NO_PROXY"):
        for key in (name, name.lower()):
            if key in os.environ:
                args.extend(("--build-arg", key))
    return args


def url_origin(url):
    parts = urlsplit(url)
    return parts.scheme, parts.netloc


class SameOriginRedirects(HTTPRedirectHandler):
    """Keep smoke-test requests on the container's published address."""

    def __init__(self, url):
        self.origin = url_origin(url)

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if url_origin(newurl) != self.origin:
            raise ValueError(f"redirected outside the installer origin: {newurl}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class StylesheetLinkParser(HTMLParser):
    """Collect stylesheet links and the optional base URL from the HTML."""

    def __init__(self):
        super().__init__()
        self.base = None
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        href = (attrs.get("href") or "").strip()
        if tag == "base" and href and self.base is None:
            self.base = href
        if tag == "link" and "stylesheet" in (attrs.get("rel") or "").lower().split():
            self.hrefs.append(href)


def wait_for_installer(opener, url, container):
    """Wait for the forum root to redirect to a working installer."""
    print(f"Waiting for the phpBB installer at {url}", flush=True)
    # Request English so the welcome text below is a stable check.
    request = Request(url, headers={"Accept-Language": "en"})
    deadline = time.monotonic() + STARTUP_TIMEOUT
    last_error = "no response"
    while time.monotonic() < deadline:
        try:
            with opener.open(request, timeout=REQUEST_TIMEOUT) as response:
                installer_url = response.geturl()
                is_installer_path = urlsplit(installer_url).path.startswith("/install/")
                if response.status != 200 or not is_installer_path:
                    raise ValueError(
                        f"expected HTTP 200 at /install/, got HTTP {response.status} "
                        f"at {installer_url}"
                    )
                page = response.read().decode("utf-8")
                if "Welcome to phpBB3!" not in page:
                    raise ValueError(
                        f"installer welcome text not found at {installer_url}"
                    )
                return installer_url, page
        except REQUEST_ERRORS as error:
            last_error = str(error)

        state = docker(
            "inspect",
            "--format",
            "{{.State.Running}}",
            container,
            stdout=subprocess.PIPE,
        ).stdout.strip()
        if state != "true":
            raise ValueError(
                f"container stopped before the installer was ready: {last_error}"
            )
        time.sleep(1)

    raise ValueError(f"installer did not open within {STARTUP_TIMEOUT}s: {last_error}")


def check_stylesheets(opener, installer_url, page):
    """Resolve and fetch each distinct stylesheet linked by the installer."""
    links = StylesheetLinkParser()
    links.feed(page)
    links.close()
    if not links.hrefs:
        raise ValueError("no stylesheet links found on the installer page")

    base = urljoin(installer_url, links.base or "")
    seen = set()
    failed = False
    for href in links.hrefs:
        url = href
        try:
            if not href:
                raise ValueError("missing href")
            url = urldefrag(urljoin(base, href)).url
            if url in seen:
                continue
            seen.add(url)
            if url_origin(url) != url_origin(installer_url):
                raise ValueError("not a local stylesheet")
            with opener.open(url, timeout=REQUEST_TIMEOUT) as response:
                if response.status != 200:
                    raise ValueError(f"expected HTTP 200, got {response.status}")
                content_type = response.headers.get_content_type()
                if content_type != "text/css":
                    raise ValueError(f"expected text/css, got {content_type}")
                if not response.read().strip():
                    raise ValueError("empty stylesheet")
        except REQUEST_ERRORS as error:
            print(f"FAIL: stylesheet {url or 'link'}: {error}", file=sys.stderr)
            failed = True
        else:
            print(f"PASS: stylesheet {url}", flush=True)
    if failed:
        raise ValueError("one or more installer stylesheets failed to load")


def smoke_test(context, image=None, platform=None):
    suffix = uuid4().hex[:12]
    container = f"phpbb-smoke-{suffix}"
    build_image = image is None
    if build_image:
        image = f"phpbb-smoke:{suffix}"
    platform_args = ("--platform", platform) if platform else ()
    run_attempted = False
    try:
        if build_image:
            docker(
                "build", "--tag", image, *platform_args, *proxy_build_args(), str(context)
            )
        run_attempted = True
        # An omitted host port lets Docker pick a free one on loopback.
        docker(
            "run",
            "--detach",
            "--name",
            container,
            "--env",
            "PHPBB_INSTALL=true",
            "--publish",
            "127.0.0.1::80",
            "--pull",
            "never",
            *platform_args,
            "--",
            image,
            stdout=subprocess.DEVNULL,
        )
        address = docker(
            "port", container, "80/tcp", stdout=subprocess.PIPE
        ).stdout.strip()
        url = f"http://{address}/"
        # The localhost checks must bypass the build proxy.
        opener = build_opener(ProxyHandler({}), SameOriginRedirects(url))
        installer_url, page = wait_for_installer(opener, url, container)
        check_stylesheets(opener, installer_url, page)
        print(f"PASS: phpBB installer and stylesheets loaded at {installer_url}")
        return 0
    except (subprocess.CalledProcessError, OSError, HTTPException, ValueError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        if run_attempted:
            with suppress(OSError):
                docker(
                    "logs", "--tail", "50", container, check=False, stdout=sys.stderr
                )
        return 1
    finally:
        cleanup = []
        if run_attempted:
            cleanup.append(("rm", "-fv", container))
        if build_image:
            cleanup.append(("image", "rm", image))
        for args in cleanup:
            with suppress(OSError):
                docker(
                    *args,
                    check=False,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument(
        "build_dir", nargs="?", type=Path, help="directory with a Dockerfile (e.g. ./3.3)"
    )
    source.add_argument("--image", help="existing local Docker image to test")
    parser.add_argument("--platform", help="Docker platform (e.g. linux/arm64)")
    args = parser.parse_args()
    context = None
    if args.build_dir is not None:
        context = args.build_dir.resolve()
        if not (context / "Dockerfile").is_file():
            parser.error(f"no Dockerfile in {args.build_dir}")
    if not shutil.which("docker"):
        parser.error("docker is required")
    return smoke_test(context, args.image, args.platform)


def terminate(signum, _frame):
    # Exit through the finally block so SIGTERM also cleans up Docker resources.
    raise SystemExit(128 + signum)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, terminate)
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
