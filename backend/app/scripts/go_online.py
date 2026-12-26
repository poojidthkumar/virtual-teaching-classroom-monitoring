"""Put LearnX online from this computer, only for the people you name.

Run from the backend folder:
    python -m app.scripts.go_online guide@example.com priya@example.com

It starts the server with the online safety settings and opens a Cloudflare Quick
Tunnel to it. Visitors enter their email and a one-time PIN. Ctrl+C ends both, and
the address stops working. .env is not changed.

Needs cloudflared 2026.9.3 or newer:  winget install Cloudflare.cloudflared
"""
import argparse
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from pydantic import EmailStr, TypeAdapter

MIN_CLOUDFLARED = (2026, 9, 3)      # the first version with --allowed-mail
START_SECONDS = 40


def find_cloudflared() -> str | None:
    """The program. Right after its installation it is not in PATH yet, so its usual folders are searched too."""
    found = shutil.which("cloudflared")
    if found:
        return found
    places = [("LOCALAPPDATA", "Microsoft/WinGet/Links"), ("ProgramFiles", "cloudflared"), ("ProgramFiles(x86)", "cloudflared"),
              ("ProgramFiles", "WinGet/Links")]
    for variable, folder in places:
        if os.environ.get(variable):
            program = Path(os.environ[variable], folder, "cloudflared.exe")
            if program.is_file():
                return str(program)
    return None


def check_emails(emails: list[str]) -> list[str]:
    """Whole addresses only: a pattern such as *@gmail.com would let everybody in."""
    checked = [TypeAdapter(EmailStr).validate_python(email).lower() for email in emails]
    for email in checked:
        # "*" is a legal letter in an email address, but cloudflared reads it as "everybody"
        if not re.fullmatch(r"[a-z0-9._%+-]+@[a-z0-9.-]+", email):
            raise ValueError(f"Not a whole email address: {email}")
    return checked


def version_of(text: str) -> tuple[int, ...]:
    found = re.search(r"(\d{4})\.(\d+)\.(\d+)", text)
    return tuple(int(part) for part in found.groups()) if found else (0, 0, 0)


def safe_environment(environ: dict[str, str]) -> dict[str, str]:
    """Online settings for this run. The key is new each time, so old logins end."""
    return {**environ, "APP_ENV": "production", "DEBUG": "false", "ALLOW_REGISTRATION": "false",
            "SECRET_KEY": secrets.token_urlsafe(32)}


def tunnel_command(program: str, port: int, emails: list[str]) -> list[str]:
    command = [program, "tunnel", "--url", f"http://localhost:{port}"]
    for email in emails:
        command += ["--allowed-mail", email]
    return command


def port_in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        return probe.connect_ex(("127.0.0.1", port)) == 0


def wait_until_ready(port: int, server: subprocess.Popen) -> bool:
    end = time.monotonic() + START_SECONDS
    while time.monotonic() < end and server.poll() is None:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2) as answer:
                return answer.status == 200
        except (urllib.error.URLError, OSError):
            time.sleep(0.5)
    return False


def stop(process: subprocess.Popen | None) -> None:
    if process is None or process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("emails", nargs="+", help="people who may open the site")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(arguments)
    try:
        emails = check_emails(args.emails)
    except ValueError:            # also pydantic's ValidationError
        print("Error: write whole email addresses, for example guide@gmail.com")
        return 1
    program = find_cloudflared()
    if program is None:
        print("Error: cloudflared is not installed. Run: winget install Cloudflare.cloudflared\n"
              "Then close this terminal and open a new one.")
        return 1
    version = subprocess.run([program, "--version"], capture_output=True, text=True, check=False).stdout
    if version_of(version) < MIN_CLOUDFLARED:
        print("Error: this cloudflared is too old for the email lock. Run: winget upgrade Cloudflare.cloudflared")
        return 1
    if port_in_use(args.port):
        print(f"Error: port {args.port} is in use. Stop the other server with Ctrl+C first.")
        return 1

    server = tunnel = None
    try:
        server = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(args.port)],
            env=safe_environment(dict(os.environ)))
        if not wait_until_ready(args.port, server):
            print("Error: the server did not start. Read the message above.")
            return 1
        print("\nOnly these people can open the site: " + ", ".join(emails))
        print("Share the https://....trycloudflare.com address shown below. Ctrl+C ends it.\n", flush=True)
        tunnel = subprocess.Popen(tunnel_command(program, args.port, emails))
        while server.poll() is None and tunnel.poll() is None:
            time.sleep(0.5)
        print("The server or the tunnel stopped, so the site is offline.")
        return 1
    except KeyboardInterrupt:
        print("\nThe site is offline.")
        return 0
    finally:
        stop(tunnel)               # first the public address, then the server
        stop(server)


if __name__ == "__main__":
    sys.exit(main())
