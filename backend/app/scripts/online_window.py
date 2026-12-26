"""A window that starts LearnX without a terminal: on this laptop, or online for named people.

Opened with a double click on "LearnX Start.bat" in the main folder. The protection online is
the same as in go_online.py: named emails with a one-time PIN, and closed registration.
"""
import json
import os
import queue
import re
import subprocess
import sys
import threading
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import messagebox, ttk

from pydantic import ValidationError
from sqlalchemy import select

import app.models  # noqa: F401  (registers the models on Base.metadata)
from app.core.roles import ROLE_ADMIN
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models.user import User
from app.scripts import go_online
from app.scripts.create_admin import create_admin_user
from app.scripts.manage_user import check_password

BACKEND = Path(__file__).resolve().parents[2]
SAVED = Path.home() / ".learnx-online.json"             # emails of the last time, outside the project
SERVER_LOG = BACKEND / "logs" / "online-window.log"
PORT = 8000
LOCAL = f"http://127.0.0.1:{PORT}/"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
INSTALL = ["winget", "install", "--id", "Cloudflare.cloudflared", "-e", "--accept-source-agreements", "--accept-package-agreements"]
UPGRADE = ["winget", "upgrade", *INSTALL[2:]]
FONT = "Segoe UI"


def split_emails(text: str) -> list[str]:
    return list(dict.fromkeys(part for part in re.split(r"[\s,;]+", text) if part))


def public_address(line: str) -> str | None:
    """The address of the site in a line of cloudflared. api.trycloudflare.com is not a site."""
    found = re.search(r"https://(?!api\.)[a-z0-9-]+\.trycloudflare\.com", line)
    return found.group() if found else None


def load_emails() -> str:
    try:
        return "\n".join(str(email) for email in json.loads(SAVED.read_text(encoding="utf-8"))["emails"])
    except (OSError, ValueError, KeyError, TypeError):
        return ""


def python_program() -> str:
    """python.exe also when this window runs in pythonw.exe."""
    program = Path(sys.executable)
    plain = program.with_name("python.exe")
    return str(plain) if program.name.lower() == "pythonw.exe" and plain.is_file() else str(program)


class Runner:
    """Starts and stops the server and the tunnel. tell(kind, text) reports: status, address, error, stopped."""

    def __init__(self, tell):
        self.tell = tell
        self.server: subprocess.Popen | None = None
        self.tunnel: subprocess.Popen | None = None
        self.stopping = threading.Event()

    def run(self, emails: list[str] | None) -> None:
        """emails: online for these people. None: only on this laptop."""
        try:
            self._run(emails)
        except Exception as exc:                 # a window has no terminal that would show it
            self.tell("error", f"It did not start: {exc}")
        finally:
            go_online.stop(self.tunnel)
            go_online.stop(self.server)
            self.server = self.tunnel = None
            self.tell("stopped", "")

    def _run(self, emails: list[str] | None) -> None:
        program = self._cloudflared() if emails else None
        if emails and not program:
            return
        if go_online.port_in_use(PORT):
            self.tell("error", "Another LearnX server is running. Close its window or its terminal in VS Code first.")
            return
        self.tell("status", "Starting the server...")
        environment = go_online.safe_environment(dict(os.environ)) if emails else dict(os.environ)
        SERVER_LOG.parent.mkdir(parents=True, exist_ok=True)
        with SERVER_LOG.open("w", encoding="utf-8") as log:
            self.server = subprocess.Popen(
                [python_program(), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(PORT)],
                cwd=BACKEND, env=environment, stdin=subprocess.DEVNULL, stdout=log, stderr=log, creationflags=NO_WINDOW)
        if not go_online.wait_until_ready(PORT, self.server):
            if not self.stopping.is_set():
                self.tell("error", f"The server did not start. The reason is in {SERVER_LOG}")
            return
        if self.stopping.is_set():
            return
        if emails:
            self.tell("status", "Getting the link from Cloudflare...")
            self.tunnel = subprocess.Popen(
                go_online.tunnel_command(program, PORT, emails), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
            last, address = "", None
            for line in self.tunnel.stdout:
                last = line.strip() or last
                if address is None and (address := public_address(line)):
                    self.tell("address", address)
            if not self.stopping.is_set():
                self.tell("error", f"The link stopped working. Check the internet and start again.\n{last[:300]}")
        else:
            self.tell("address", LOCAL)
            self.server.wait()
            if not self.stopping.is_set():
                self.tell("error", f"The server stopped. The reason is in {SERVER_LOG}")

    def _cloudflared(self) -> str | None:
        """cloudflared in a version with the email lock. Installs or updates it when needed."""
        for command in (None, INSTALL, UPGRADE):
            if command:
                self.tell("status", "Installing Cloudflare Tunnel. This is needed once; say Yes if Windows asks...")
                try:
                    subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                   timeout=600, check=False, creationflags=NO_WINDOW)
                except (OSError, subprocess.TimeoutExpired):
                    break
            program = go_online.find_cloudflared()
            if program:
                version = subprocess.run([program, "--version"], capture_output=True, text=True, check=False, creationflags=NO_WINDOW).stdout
                if go_online.version_of(version) >= go_online.MIN_CLOUDFLARED:
                    return program
        self.tell("error", "Cloudflare Tunnel could not be installed. Install it from\n"
                           "https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/downloads/\nand start again.")
        return None

    def stop(self) -> None:
        self.stopping.set()
        go_online.stop(self.tunnel)          # first the public address, then the server
        go_online.stop(self.server)


class Window:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.messages: queue.Queue = queue.Queue()
        self.runner: Runner | None = None
        self.closing = False
        root.title("LearnX")
        root.configure(bg="#ffffff")
        root.minsize(560, 520)
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", background="#ffffff", foreground="#0f172a", font=(FONT, 11))
        style.configure("Title.TLabel", font=(FONT, 20, "bold"), foreground="#4f46e5")
        style.configure("Note.TLabel", font=(FONT, 10), foreground="#475569")
        style.configure("TButton", padding=(14, 9), font=(FONT, 11, "bold"), background="#e0e7ff", foreground="#3730a3", borderwidth=0)
        style.configure("Go.TButton", background="#4f46e5", foreground="#ffffff")
        style.map("Go.TButton", background=[("disabled", "#c7d2fe"), ("active", "#4338ca")], foreground=[("disabled", "#ffffff")])
        style.map("TButton", foreground=[("disabled", "#94a3b8")])

        box = ttk.Frame(root, padding=24)
        box.pack(fill="both", expand=True)
        ttk.Label(box, text="LearnX", style="Title.TLabel").pack(anchor="w")
        ttk.Label(box, text="Emails of the people who may open the site, one in each line:").pack(anchor="w", pady=(14, 4))
        self.emails = tk.Text(box, width=54, height=6, font=(FONT, 11), relief="solid", borderwidth=1, padx=8, pady=6)
        self.emails.insert("1.0", load_emails())
        self.emails.pack(fill="both", expand=True)
        ttk.Label(box, text="Each person gets a one-time PIN by email. Others cannot open the site.", style="Note.TLabel").pack(anchor="w", pady=(4, 12))

        row = ttk.Frame(box)
        row.pack(fill="x")
        self.online = ttk.Button(row, text="Go online", style="Go.TButton", command=self.start_online)
        self.local = ttk.Button(row, text="Only this laptop", command=lambda: self.start(None))
        self.end = ttk.Button(row, text="Stop", command=self.stop, state="disabled")
        for button in (self.online, self.local, self.end):
            button.pack(side="left", padx=(0, 10))

        self.status = ttk.Label(box, text="Offline", wraplength=500, justify="left")
        self.status.pack(anchor="w", pady=(16, 6))
        link = ttk.Frame(box)
        link.pack(fill="x")
        self.address = tk.StringVar()
        ttk.Entry(link, textvariable=self.address, state="readonly", font=(FONT, 11)).pack(side="left", fill="x", expand=True)
        self.copy = ttk.Button(link, text="Copy", command=self.copy_address, state="disabled")
        self.copy.pack(side="left", padx=(8, 0))
        self.open = ttk.Button(link, text="Open", command=lambda: webbrowser.open(self.address.get()), state="disabled")
        self.open.pack(side="left", padx=(8, 0))
        ttk.Button(box, text="New administrator account", command=self.admin_form).pack(anchor="w", pady=(18, 0))
        ttk.Label(box, text="Other accounts and passwords: sign in as administrator and open Admin Console, Users.", style="Note.TLabel").pack(anchor="w", pady=(6, 0))

        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(100, self.read_messages)

    def start_online(self) -> None:
        try:
            emails = go_online.check_emails(split_emails(self.emails.get("1.0", "end")))
        except ValueError:                       # also pydantic's ValidationError
            messagebox.showwarning("LearnX", "Write whole email addresses, for example guide@gmail.com")
            return
        if not emails:
            messagebox.showwarning("LearnX", "Write at least one email address.")
            return
        try:
            SAVED.write_text(json.dumps({"emails": emails}), encoding="utf-8")
        except OSError:
            pass                                 # they are only remembered for convenience
        self.start(emails)

    def start(self, emails: list[str] | None) -> None:
        self.online_mode = bool(emails)
        self.show_running(True)
        self.status["text"] = "Starting..."
        self.runner = Runner(lambda kind, text: self.messages.put((kind, text)))
        threading.Thread(target=self.runner.run, args=(emails,), daemon=True).start()

    def stop(self) -> None:
        self.end["state"] = "disabled"
        self.status["text"] = "Stopping..."
        if self.runner:
            threading.Thread(target=self.runner.stop, daemon=True).start()

    def show_running(self, running: bool) -> None:
        for button in (self.online, self.local):
            button["state"] = "disabled" if running else "normal"
        self.end["state"] = "normal" if running else "disabled"
        self.emails["state"] = "disabled" if running else "normal"
        if not running:
            self.address.set("")
            self.copy["state"] = self.open["state"] = "disabled"

    def read_messages(self) -> None:
        while not self.messages.empty():
            kind, text = self.messages.get()
            if kind == "status":
                self.status["text"] = text
            elif kind == "address":
                self.address.set(text)
                self.copy["state"] = self.open["state"] = "normal"
                self.status["text"] = ("Online. Send this link to the people above. It works while this window is open and the laptop is awake."
                                       if self.online_mode else "Running on this laptop.")
                if not self.online_mode:
                    webbrowser.open(text)
            elif kind == "error":
                self.problem = text
                self.status["text"] = text
            elif kind == "stopped":
                self.show_running(False)
                self.runner = None
                if self.closing:
                    self.root.destroy()
                    return
                self.status["text"] = f"Offline. {getattr(self, 'problem', '')}".strip()
                self.problem = ""
        self.root.after(100, self.read_messages)

    def copy_address(self) -> None:
        self.root.clipboard_clear()
        self.root.clipboard_append(self.address.get())
        self.copy["text"] = "Copied"
        self.root.after(1500, lambda: self.copy.configure(text="Copy"))

    def close(self) -> None:
        if self.runner is None:
            self.root.destroy()
            return
        if self.closing or messagebox.askyesno("LearnX", "This ends the site. Close LearnX?"):
            self.closing = True
            self.stop()

    def admin_form(self) -> None:
        form = tk.Toplevel(self.root, bg="#ffffff", padx=22, pady=18)
        form.title("New administrator account")
        form.transient(self.root)
        fields = {}
        for name, hidden in (("Name", ""), ("Email", ""), ("Password", "•"), ("Password again", "•")):
            ttk.Label(form, text=name).pack(anchor="w", pady=(6, 2))
            fields[name] = ttk.Entry(form, width=38, show=hidden, font=(FONT, 11))
            fields[name].pack(fill="x")
        ttk.Label(form, text="At least 10 characters. Do not start with learnx, admin or password.", style="Note.TLabel").pack(anchor="w", pady=(4, 0))
        problem = ttk.Label(form, text="", foreground="#b91c1c", wraplength=340)
        problem.pack(anchor="w", pady=6)

        def save() -> None:
            values = {name: field.get() for name, field in fields.items()}
            try:
                if values["Password"] != values["Password again"]:
                    raise ValueError("The passwords are not the same")
                check_password(values["Password"])
                Base.metadata.create_all(bind=engine)
                with SessionLocal() as db:
                    create_admin_user(db, values["Name"], values["Email"], values["Password"])
            except ValidationError:
                problem["text"] = "Write a whole email address"
            except ValueError as exc:
                problem["text"] = str(exc)
            else:
                form.destroy()
                messagebox.showinfo("LearnX", f"Administrator created: {values['Email'].strip()}")
        ttk.Button(form, text="Create", style="Go.TButton", command=save).pack(anchor="w")
        fields["Name"].focus()


def has_admin() -> bool:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        return db.scalar(select(User.id).where(User.role == ROLE_ADMIN).limit(1)) is not None


def main() -> None:
    os.chdir(BACKEND)
    root = tk.Tk()
    window = Window(root)
    if not has_admin():
        window.status["text"] = "There is no administrator yet. Create one below to manage the accounts."
    root.mainloop()


if __name__ == "__main__":
    main()
