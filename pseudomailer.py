#!/usr/bin/env python3
"""
Pseudo Mailer v3.0
Universal Email Sender — friendly for everyone
Windows · macOS · Linux
"""

# ── stdlib ──────────────────────────────────────────────────────
import smtplib, json, os, sys, ssl, re, argparse, socket, getpass, threading
from email.mime.multipart import MIMEMultipart
from email.mime.text      import MIMEText
from email.mime.base      import MIMEBase
from email                import encoders
from email.utils          import formataddr, formatdate
from pathlib              import Path
from datetime             import datetime

# ── rich ────────────────────────────────────────────────────────
from rich.console   import Console
from rich.panel     import Panel
from rich.table     import Table
from rich.prompt    import Prompt, Confirm
from rich.rule      import Rule
from rich.padding   import Padding
from rich.align     import Align
from rich.progress  import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich           import box

# ── sendgrid (optional) ─────────────────────────────────────────
try:
    import sendgrid, base64 as _b64
    from sendgrid.helpers.mail import (
        Mail, To, From, Subject, PlainTextContent, HtmlContent,
        Attachment, FileContent, FileName, Disposition,
        Personalization, Cc, Bcc, ReplyTo
    )
    SG_OK = True
except ImportError:
    SG_OK = False

console = Console(highlight=False)

# ══════════════════════════════════════════════════════════════
#  SESSION LIMITS
# ══════════════════════════════════════════════════════════════
SESSION_MAX   = 100
BATCH_MAX     = 5
_session_sent = 0
_session_log  = []

def _remaining():
    return SESSION_MAX - _session_sent

# ══════════════════════════════════════════════════════════════
#  FRIENDLY UI HELPERS
# ══════════════════════════════════════════════════════════════

def clr():
    os.system("cls" if os.name == "nt" else "clear")

def banner():
    clr()
    console.print()
    console.print(Panel.fit(
        "[bold white] 📧  PSEUDO MAILER [/bold white]\n"
        "[dim]Your easy email sending tool[/dim]",
        border_style="bright_cyan",
        padding=(1, 6),
    ))
    console.print(Align.center(
        "[dim]Sends to any email provider  ·  Up to "
        + str(BATCH_MAX) + " recipients per send  ·  "
        + str(SESSION_MAX) + " emails per session[/dim]"
    ))
    console.print()

def section_title(icon, title, subtitle=""):
    console.print()
    console.print(Rule(style="bright_cyan dim"))
    console.print()
    line = "  " + icon + "  [bold bright_cyan]" + title + "[/bold bright_cyan]"
    if subtitle:
        line += "  [dim]— " + subtitle + "[/dim]"
    console.print(line)
    console.print()

def tip(msg):
    console.print("  [dim bright_cyan]💡 Tip:[/dim bright_cyan] [dim]" + msg + "[/dim]")
    console.print()

def success_msg(msg):
    console.print()
    console.print(Panel(
        "  ✅  [bold green]" + msg + "[/bold green]",
        border_style="green", padding=(0, 2)
    ))

def error_msg(title, details="", fix=""):
    body = "  ❌  [bold red]" + title + "[/bold red]"
    if details:
        body += "\n\n  [white]" + details + "[/white]"
    if fix:
        body += "\n\n  [bold yellow]What to do:[/bold yellow] [dim]" + fix + "[/dim]"
    console.print()
    console.print(Panel(body, border_style="red", padding=(0, 2)))
    console.print()

def warning_msg(title, details=""):
    body = "  ⚠️   [bold yellow]" + title + "[/bold yellow]"
    if details:
        body += "\n\n  [dim]" + details + "[/dim]"
    console.print()
    console.print(Panel(body, border_style="yellow", padding=(0, 2)))
    console.print()

def info_box(title, lines_list):
    body = "[bold bright_cyan]" + title + "[/bold bright_cyan]\n\n"
    for ln in lines_list:
        body += "  " + ln + "\n"
    console.print(Panel(body.rstrip(), border_style="bright_cyan dim", padding=(0, 2)))

def progress_bar():
    used      = _session_sent
    remaining = _remaining()
    filled    = int(used / SESSION_MAX * 20)
    empty     = 20 - filled
    color     = "green" if remaining > 20 else "yellow" if remaining > 5 else "red"
    bar = (
        "[" + color + "]" + "█" * filled + "[/" + color + "]"
        "[dim]" + "░" * empty + "[/dim]"
    )
    return (
        "  📊  Emails sent: [bold]" + str(used) + "[/bold] / " + str(SESSION_MAX)
        + "    " + bar
        + "    [bold " + color + "]" + str(remaining) + " remaining[/bold " + color + "]"
    )

def ask(label, default="", hint="", required=True):
    parts = "  [bold cyan]➤[/bold cyan] [bold]" + label + "[/bold]"
    if hint:
        parts += " [dim](" + hint + ")[/dim]"
    if default:
        parts += " [dim][leave blank for: " + default + "][/dim]"
    while True:
        val = Prompt.ask(parts, default=default, console=console).strip()
        if required and not val:
            console.print("  [yellow]Please enter a value to continue.[/yellow]")
            continue
        return val

def ask_password(label):
    console.print("  [bold cyan]➤[/bold cyan] [bold]" + label + "[/bold] [dim](hidden as you type)[/dim]")
    while True:
        val = getpass.getpass("    ")
        if val.strip():
            return val
        console.print("  [yellow]Password cannot be empty.[/yellow]")

def pick(label, options, default="1"):
    console.print()
    console.print("  [bold]" + label + "[/bold]")
    console.print()
    for i, (_, opt_label) in enumerate(options, 1):
        console.print(
            "    [bold bright_cyan]" + str(i) + "[/bold bright_cyan]"
            + "  " + opt_label
        )
    console.print()
    valid = [str(i) for i in range(1, len(options) + 1)]
    while True:
        choice = Prompt.ask(
            "  [bold cyan]➤[/bold cyan] [bold]Enter a number[/bold]",
            default=default, console=console
        ).strip()
        if choice in valid:
            return options[int(choice) - 1][0]
        console.print(
            "  [yellow]Please enter a number between 1 and "
            + str(len(options)) + ".[/yellow]"
        )

def confirm(question, default=True):
    yn = (
        "[bold green]Y[/bold green][dim]/n[/dim]"
        if default else
        "[dim]y/[/dim][bold red]N[/bold red]"
    )
    return Confirm.ask(
        "  [bold cyan]➤[/bold cyan] [bold]" + question + "[/bold] [" + yn + "]",
        default=default, console=console
    )

def show_summary(rows):
    t = Table(box=box.ROUNDED, show_header=False, padding=(0, 2),
              border_style="bright_cyan dim")
    t.add_column("Field", style="bold dim",  min_width=18)
    t.add_column("Value", style="white",     min_width=44)
    for k, v in rows:
        if v:
            t.add_row(k, v)
    console.print(Padding(t, (0, 2)))

# ══════════════════════════════════════════════════════════════
#  CONFIG  (~/.pseudomailer.json)
# ══════════════════════════════════════════════════════════════
CFG_PATH = Path.home() / ".pseudomailer.json"

def load_cfg():
    if CFG_PATH.exists():
        try:
            with open(CFG_PATH) as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def save_cfg(cfg):
    with open(CFG_PATH, "w") as f:
        json.dump(cfg, f, indent=2)

def get_profile(name):
    return load_cfg().get("profiles", {}).get(name)

def save_profile(name, data):
    cfg = load_cfg()
    cfg.setdefault("profiles", {})[name] = data
    save_cfg(cfg)
    success_msg("Settings saved as profile: " + name)

def list_profiles():
    profiles = load_cfg().get("profiles", {})
    if not profiles:
        return False
    console.print()
    t = Table(
        title="[bold bright_cyan]Your Saved Profiles[/bold bright_cyan]",
        box=box.ROUNDED, border_style="bright_cyan dim",
        header_style="bold dim"
    )
    t.add_column("Profile Name", style="bold white")
    t.add_column("Mode")
    t.add_column("From Address")
    t.add_column("Server")
    for n, p in profiles.items():
        t.add_row(
            n,
            "SMTP" if p.get("mode") == "smtp" else "SendGrid",
            p.get("from_email", ""),
            p.get("host", "") or "SendGrid API"
        )
    console.print(Padding(t, (0, 2)))
    return True

# ══════════════════════════════════════════════════════════════
#  UNIVERSAL SMTP ENGINE  (auto-fallback, auto-cert-fix)
# ══════════════════════════════════════════════════════════════
_STRATEGIES = [
    (587,  "starttls"),
    (465,  "ssl"),
    (587,  "ssl"),
    (465,  "starttls"),
    (2525, "starttls"),
    (25,   "starttls"),
    (25,   "plain"),
]

def _ssl_ctx(verify=True):
    ctx = ssl.create_default_context()
    if not verify:
        ctx.check_hostname = False
        ctx.verify_mode    = ssl.CERT_NONE
    return ctx

def _port_open(host, port, timeout=3):
    try:
        socket.create_connection((host, port), timeout=timeout).close()
        return True
    except Exception:
        return False

def _smtp_connect(host, port, mode, ctx, timeout=20):
    if mode == "ssl":
        srv = smtplib.SMTP_SSL(host, port, context=ctx, timeout=timeout)
    else:
        srv = smtplib.SMTP(host, port, timeout=timeout)
        srv.ehlo()
        if mode == "starttls":
            srv.starttls(context=ctx)
            srv.ehlo()
    return srv

def send_smtp(host, port, username, password, from_email, from_name,
              to, cc, bcc, subject, text_body, html_body, attachments,
              use_tls=True, use_ssl=False, reply_to="", timeout=20,
              _progress_cb=None):

    msg = MIMEMultipart("alternative") if html_body else MIMEMultipart()
    msg["From"]    = formataddr((from_name, from_email)) if from_name else from_email
    msg["To"]      = ", ".join(to)
    msg["Subject"] = subject
    msg["Date"]    = formatdate(localtime=True)
    if cc:       msg["Cc"]       = ", ".join(cc)
    if bcc:      msg["Bcc"]      = ", ".join(bcc)
    if reply_to: msg["Reply-To"] = reply_to
    if text_body: msg.attach(MIMEText(text_body, "plain", "utf-8"))
    if html_body: msg.attach(MIMEText(html_body, "html",  "utf-8"))
    for ps in attachments:
        fp = Path(ps)
        if not fp.exists():
            continue
        with open(fp, "rb") as f:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(f.read())
        encoders.encode_base64(part)
        part.add_header(
            "Content-Disposition",
            "attachment; filename=\"" + fp.name + "\""
        )
        msg.attach(part)

    raw      = msg.as_string()
    all_rcpt = to + cc + bcc

    user_mode = "ssl" if use_ssl else ("starttls" if use_tls else "plain")
    seen, strats = set(), []
    for combo in [(port, user_mode)] + list(_STRATEGIES):
        if combo not in seen:
            seen.add(combo)
            strats.append(combo)

    total   = len(strats) * 2
    attempt = 0

    for (try_port, mode) in strats:
        if not _port_open(host, try_port, timeout=3):
            attempt += 2
            continue
        for verify in (True, False):
            attempt += 1
            if mode == "plain" and not verify:
                continue
            ctx   = _ssl_ctx(verify)
            label = mode.upper() + ("" if verify else " no-verify")
            if _progress_cb:
                _progress_cb(attempt, total, try_port, label)
            try:
                srv = _smtp_connect(host, try_port, mode, ctx, timeout)
                try:
                    srv.login(username, password)
                    srv.sendmail(from_email, all_rcpt, raw)
                    return True, try_port, label
                finally:
                    try:
                        srv.quit()
                    except Exception:
                        pass
            except smtplib.SMTPAuthenticationError:
                return False, 0, "AUTH_FAILED"
            except (ssl.SSLError, ssl.CertificateError):
                continue
            except smtplib.SMTPException:
                continue
            except OSError:
                break

    return False, 0, "ALL_FAILED"

def send_sendgrid(api_key, from_email, from_name, to, cc, bcc,
                  subject, text_body, html_body, attachments, reply_to=""):
    if not SG_OK:
        error_msg(
            "SendGrid package not installed",
            "Run this in your terminal and try again:",
            "pip install sendgrid"
        )
        return False
    try:
        sg   = sendgrid.SendGridAPIClient(api_key=api_key)
        mail = Mail()
        mail.from_email = From(from_email, from_name or from_email)
        mail.subject    = Subject(subject)
        p = mail.add_personalization(Personalization())
        for a in to:  p.add_to(To(a))
        for a in cc:  p.add_cc(Cc(a))
        for a in bcc: p.add_bcc(Bcc(a))
        if text_body: mail.add_content(PlainTextContent(text_body))
        if html_body: mail.add_content(HtmlContent(html_body))
        if reply_to:  mail.reply_to = ReplyTo(reply_to)
        for ps in attachments:
            fp = Path(ps)
            if not fp.exists():
                continue
            with open(fp, "rb") as f:
                enc = _b64.b64encode(f.read()).decode()
            a = Attachment()
            a.file_content = FileContent(enc)
            a.file_name    = FileName(fp.name)
            a.disposition  = Disposition("attachment")
            mail.add_attachment(a)
        r = sg.send(mail)
        return r.status_code in (200, 202)
    except Exception as e:
        error_msg("SendGrid error", str(e))
        return False

# ══════════════════════════════════════════════════════════════
#  HELPERS
# ══════════════════════════════════════════════════════════════
def parse_addrs(raw):
    return [a.strip() for a in re.split(r"[,;]+", raw) if a.strip()]

def valid_email(addr):
    return bool(re.match(r"[^@]+@[^@]+\.[^@]+", addr.strip()))

SMTP_PRESETS = {
    "Gmail":              {"host": "smtp.gmail.com",                     "port": 587},
    "Outlook / Hotmail":  {"host": "smtp.office365.com",                 "port": 587},
    "Yahoo Mail":         {"host": "smtp.mail.yahoo.com",                "port": 465},
    "GMX":                {"host": "smtp.gmx.com",                       "port": 587},
    "GMX Germany":        {"host": "smtp.gmx.de",                        "port": 465},
    "Zoho Mail":          {"host": "smtp.zoho.com",                      "port": 587},
    "Mailgun":            {"host": "smtp.mailgun.org",                   "port": 587},
    "SendGrid via SMTP":  {"host": "smtp.sendgrid.net",                  "port": 587},
    "Amazon SES":         {"host": "email-smtp.us-east-1.amazonaws.com", "port": 587},
    "Brevo / Sendinblue": {"host": "smtp-relay.brevo.com",               "port": 587},
    "Postmark":           {"host": "smtp.postmarkapp.com",               "port": 587},
    "Other / Custom":     {"host": "",                                    "port": 587},
}

# ══════════════════════════════════════════════════════════════
#  SEND WITH LIVE PROGRESS BAR
# ══════════════════════════════════════════════════════════════
def _run_send(mode, host, port, username, password, api_key,
              from_email, from_name, reply_to,
              to, cc, bcc, subject, text_body, html_body, attachments):
    global _session_sent, _session_log

    console.print()
    console.print("  [dim]Sending your email now, please wait…[/dim]")
    console.print()

    if mode == "smtp":
        rb = [None]
        with Progress(
            SpinnerColumn(style="bright_cyan"),
            TextColumn("  [dim]{task.description}[/dim]"),
            BarColumn(bar_width=28, style="dim", complete_style="bright_cyan"),
            TaskProgressColumn(style="dim"),
            console=console, transient=False,
        ) as prog:
            task = prog.add_task("Connecting to mail server…", total=100)
            def _run():
                def _cb(a, t, p, l):
                    pct  = int(a / t * 100)
                    desc = "Trying method " + str(a) + " of " + str(t) + "…"
                    prog.update(task, completed=pct, description=desc)
                rb[0] = send_smtp(
                    host, port, username, password,
                    from_email, from_name, to, cc, bcc,
                    subject, text_body, html_body, attachments,
                    reply_to=reply_to, _progress_cb=_cb
                )
                prog.update(task, completed=100, description="Done.")
            th = threading.Thread(target=_run, daemon=True)
            th.start()
            th.join()
        success, used_port, used_label = rb[0] or (False, 0, "ALL_FAILED")
    else:
        with Progress(
            SpinnerColumn(style="bright_cyan"),
            TextColumn("  [dim]{task.description}[/dim]"),
            console=console, transient=False
        ) as prog:
            task = prog.add_task("Sending via SendGrid…", total=None)
            success = send_sendgrid(
                api_key, from_email, from_name,
                to, cc, bcc, subject, text_body,
                html_body, attachments, reply_to
            )
            prog.update(task, total=1, completed=1, description="Done.")
        success, used_port, used_label = success, 443, "HTTPS"

    if success is True:
        count = len(to) + len(cc) + len(bcc)
        _session_sent += count
        _session_log.append({
            "to":      ", ".join(to + cc + bcc),
            "subject": subject,
            "port":    used_port,
            "label":   used_label,
            "time":    datetime.now().strftime("%H:%M:%S"),
            "count":   count,
        })

    return success, used_port, used_label

# ══════════════════════════════════════════════════════════════
#  COLLECT RECIPIENTS
# ══════════════════════════════════════════════════════════════
def step_recipients():
    section_title("👥", "Who are you sending to?")
    tip(
        "You can enter up to " + str(BATCH_MAX) + " email addresses. "
        "Separate multiple with commas  e.g.  alice@gmail.com, bob@yahoo.com"
    )
    console.print(
        "  [dim]Session: [bold white]" + str(_session_sent) + "[/bold white] sent  ·  "
        "[bold white]" + str(_remaining()) + "[/bold white] remaining[/dim]"
    )
    console.print()

    while True:
        to_raw  = ask("Main recipients (To)", hint="required")
        cc_raw  = ask("CC  — copy to",        hint="optional, press Enter to skip", required=False)
        bcc_raw = ask("BCC — hidden copy",     hint="optional, press Enter to skip", required=False)

        to      = parse_addrs(to_raw)
        cc      = parse_addrs(cc_raw)
        bcc     = parse_addrs(bcc_raw)
        total_r = len(to) + len(cc) + len(bcc)

        if total_r == 0:
            warning_msg(
                "No recipients entered",
                "Please type at least one email address in the 'To' field."
            )
            continue

        bad = [a for a in to + cc + bcc if not valid_email(a)]
        if bad:
            warning_msg(
                "These addresses look incorrect:",
                "\n  ".join(bad) + "\n\nCheck for typos (missing @ or .com etc.)"
            )
            if not confirm("Continue anyway?", False):
                continue

        if total_r > BATCH_MAX:
            error_msg(
                "Too many recipients (" + str(total_r) + ")",
                "The maximum is " + str(BATCH_MAX) + " people per send.",
                "After sending, choose 'Send another email' to reach more people."
            )
            if not confirm("Enter fewer recipients?", True):
                return None
            continue

        if total_r > _remaining():
            warning_msg(
                "Not enough session quota",
                "Only " + str(_remaining()) + " email slots left this session.\n"
                "You entered " + str(total_r) + " recipients."
            )
            if not confirm("Enter fewer recipients?", True):
                return None
            continue

        break

    console.print()
    success_msg(
        str(total_r) + " recipient" + ("s" if total_r > 1 else "") + " added successfully."
    )
    return to, cc, bcc

# ══════════════════════════════════════════════════════════════
#  WRITE MESSAGE
# ══════════════════════════════════════════════════════════════
def step_message():
    section_title("✍️", "Write your message")

    subject = ask("Email subject line", hint="e.g.  Hello from John  or  Your order is ready")
    console.print()

    fmt = pick(
        "What type of message are you sending?",
        [
            ("text", "📄  Plain text      — simple, works in every inbox"),
            ("html", "🌐  HTML email      — styled with colours and images"),
            ("both", "📄🌐  Both formats   — styled HTML with a plain backup"),
        ]
    )

    text_body = ""
    html_body = ""

    # ── Plain text ────────────────────────────────────────────
    if fmt in ("text", "both"):
        section_title("📄", "Type your message")
        tip("Just type naturally below. When finished, press Enter, type  END  and press Enter again.")
        console.print()
        console.print(Rule(style="dim"))
        lines = []
        while True:
            try:
                line = input("")
            except EOFError:
                break
            s = line.rstrip()
            if s.upper() == "END":
                break
            if s.upper().endswith(" END"):
                lines.append(s[:-4].rstrip())
                break
            lines.append(line)
        console.print(Rule(style="dim"))
        text_body = "\n".join(lines)
        console.print()
        success_msg("Message saved — " + str(len(text_body)) + " characters.")

    # ── HTML ──────────────────────────────────────────────────
    if fmt in ("html", "both"):
        section_title("🌐", "HTML email content")
        tip(
            "Option A: Type the full path to an .html file on your computer.\n"
            "  Option B: Paste your HTML code directly, then type END on a new line."
        )
        console.print()
        raw = input("    File path or start pasting HTML:  ").strip()
        if raw and os.path.exists(raw):
            try:
                with open(raw, encoding="utf-8") as f:
                    html_body = f.read()
                success_msg("HTML loaded from: " + raw)
            except Exception as e:
                error_msg("Could not open that file", str(e))
        else:
            lines = [raw] if raw else []
            console.print("  [dim]Keep pasting, then type END on its own line to finish.[/dim]")
            while True:
                try:
                    line = input("")
                except EOFError:
                    break
                if line.strip().upper() == "END":
                    break
                lines.append(line)
            html_body = "\n".join(lines)
            if html_body.strip():
                success_msg("HTML content saved — " + str(len(html_body)) + " characters.")
            else:
                warning_msg("No HTML content entered", "The HTML body will be empty.")

    # ── Attachments ───────────────────────────────────────────
    console.print()
    section_title("📎", "Attach files?", "optional")
    tip("Leave blank and press Enter to skip. Separate multiple file paths with commas.")

    attach_raw  = ask(
        "File path(s) to attach",
        default="",
        hint="e.g.  C:\\Documents\\report.pdf  or just press Enter to skip",
        required=False
    )
    attachments = parse_addrs(attach_raw) if attach_raw else []
    not_found   = [p for p in attachments if not Path(p).exists()]
    found       = [p for p in attachments if Path(p).exists()]
    if not_found:
        warning_msg(
            "These files were not found:",
            "\n  ".join(not_found) + "\n\nCheck the file paths. They will be skipped."
        )
    if found:
        success_msg(str(len(found)) + " file(s) queued for attachment.")

    return subject, text_body, html_body, attachments

# ══════════════════════════════════════════════════════════════
#  REVIEW & SEND
# ══════════════════════════════════════════════════════════════
def step_review_and_send(mode, host, port, username, password, api_key,
                         from_email, from_name, reply_to,
                         to, cc, bcc, subject, text_body, html_body, attachments):

    section_title("📋", "Check everything before sending")
    console.print(
        "  [dim]Read through the details below. If anything looks wrong,\n"
        "  answer No and you can go back.[/dim]"
    )
    console.print()

    body_type = (
        "Plain text + HTML" if text_body and html_body else
        "HTML"              if html_body               else
        "Plain text"
    )
    via = ("SMTP — " + host) if mode == "smtp" else "SendGrid API"
    after = str(_remaining() - len(to) - len(cc) - len(bcc))

    show_summary([
        ("Sending via",       via),
        ("From",              (from_name + " <" + from_email + ">") if from_name else from_email),
        ("To",                ", ".join(to)),
        ("CC",                ", ".join(cc)  if cc  else ""),
        ("BCC",               ", ".join(bcc) if bcc else ""),
        ("Subject",           subject),
        ("Message type",      body_type),
        ("Attachments",       str(len(attachments)) + " file(s)" if attachments else "None"),
        ("Quota after send",  after + " emails remaining this session"),
    ])

    console.print()
    console.print(progress_bar())
    console.print()

    if not confirm("Everything looks good — send now?", True):
        warning_msg("Send cancelled", "No email was sent.")
        return False

    success, used_port, used_label = _run_send(
        mode, host, port, username, password, api_key,
        from_email, from_name, reply_to,
        to, cc, bcc, subject, text_body, html_body, attachments
    )

    console.print()
    rcpt_count = len(to) + len(cc) + len(bcc)

    if success is True:
        via_str = (host + " (port " + str(used_port) + ")") if mode == "smtp" else "SendGrid API"
        console.print(Panel(
            "  ✅  [bold green]Your email was sent successfully![/bold green]\n\n"
            "  [dim]Delivered to:  [white]"
            + str(rcpt_count) + " recipient" + ("s" if rcpt_count > 1 else "")
            + "[/white][/dim]\n"
            "  [dim]Sent via:      [white]" + via_str + "[/white][/dim]\n"
            "  [dim]Session total: [white]"
            + str(_session_sent) + " / " + str(SESSION_MAX)
            + "[/white][/dim]",
            border_style="green", padding=(0, 2)
        ))
        return True

    elif used_label == "AUTH_FAILED":
        console.print(Panel(
            "  ❌  [bold red]Login failed — username or password rejected[/bold red]\n\n"
            "  [white]Your email provider did not accept the login details.[/white]\n\n"
            "  [bold yellow]How to fix this:[/bold yellow]\n"
            "  [dim]• Gmail, Yahoo, Outlook: use an App Password, not your normal password[/dim]\n"
            "  [dim]  (App Passwords are found in your account Security settings)[/dim]\n"
            "  [dim]• GMX: log in to gmx.com → Settings → Email → POP3/IMAP/SMTP → enable[/dim]\n"
            "  [dim]• Check there are no spaces or typos in your username[/dim]",
            border_style="red", padding=(0, 2)
        ))
    else:
        console.print(Panel(
            "  ❌  [bold red]Could not connect to the mail server[/bold red]\n\n"
            "  [white]Pseudo Mailer tried every available connection method automatically.[/white]\n\n"
            "  [bold yellow]Things to try:[/bold yellow]\n"
            "  [dim]• Switch to SendGrid API mode — it uses web (HTTPS) and is never blocked[/dim]\n"
            "  [dim]• Check your internet connection[/dim]\n"
            "  [dim]• Try from a different Wi-Fi or use a mobile hotspot[/dim]\n"
            "  [dim]• Free SendGrid account at sendgrid.com — 100 emails/day free[/dim]",
            border_style="red", padding=(0, 2)
        ))

    return False

# ══════════════════════════════════════════════════════════════
#  SESSION LOG VIEW
# ══════════════════════════════════════════════════════════════
def show_log():
    section_title("📜", "Emails sent this session")
    if not _session_log:
        console.print("  [dim]You have not sent any emails yet this session.[/dim]")
        console.print()
        return
    t = Table(box=box.ROUNDED, border_style="bright_cyan dim", header_style="bold dim")
    t.add_column("#",       width=4,   style="dim")
    t.add_column("Time",    width=10,  style="bright_cyan")
    t.add_column("To",      min_width=26, style="white")
    t.add_column("Subject", min_width=22, style="white")
    t.add_column("Sent",    width=8,   style="bold green")
    for i, r in enumerate(_session_log, 1):
        to_d  = r["to"][:26]      + ("…" if len(r["to"])      > 26 else "")
        sub_d = r["subject"][:22] + ("…" if len(r["subject"]) > 22 else "")
        t.add_row(
            str(i), r["time"], to_d, sub_d,
            str(r["count"]) + " ✅"
        )
    console.print(Padding(t, (0, 2)))
    console.print()
    console.print("  " + progress_bar())
    console.print()

# ══════════════════════════════════════════════════════════════
#  ONE FULL SEND (recipients + message + review + send)
# ══════════════════════════════════════════════════════════════
def _do_one_send(mode, host, port, username, password, api_key,
                 from_email, from_name, reply_to, profile_data):
    result = step_recipients()
    if result is None:
        return False
    to, cc, bcc = result

    subject, text_body, html_body, attachments = step_message()

    return step_review_and_send(
        mode, host, port, username, password, api_key,
        from_email, from_name, reply_to,
        to, cc, bcc, subject, text_body, html_body, attachments
    )

# ══════════════════════════════════════════════════════════════
#  SESSION LOOP — stays open until user picks Exit
# ══════════════════════════════════════════════════════════════
def _session_loop(mode, host, port, username, password, api_key,
                  from_email, from_name, reply_to, profile_data):

    while True:
        console.print()
        console.print(Rule(style="bright_cyan dim"))
        console.print()
        console.print("  " + progress_bar())
        console.print()

        if _session_sent >= SESSION_MAX:
            console.print(Panel(
                "  ⛔  [bold red]Session limit reached[/bold red]\n\n"
                "  [white]You have sent [bold]" + str(_session_sent)
                + "[/bold] emails — that is the maximum for one session.[/white]\n\n"
                "  [dim]Close Pseudo Mailer and open it again to start a new session.[/dim]",
                border_style="red", padding=(0, 2)
            ))
            console.print()
            console.print("  [dim]Press Enter to close…[/dim]")
            input()
            break

        choice = pick(
            "What would you like to do next?",
            [
                ("send",   "📧  Send another email"),
                ("server", "🔧  Change my email account or server settings"),
                ("log",    "📜  See all emails sent this session"),
                ("save",   "💾  Save my settings so I don't have to retype them"),
                ("exit",   "🚪  I am finished — exit Pseudo Mailer"),
            ]
        )

        if choice == "send":
            _do_one_send(mode, host, port, username, password, api_key,
                         from_email, from_name, reply_to, profile_data)

        elif choice == "server":
            section_title("🔧", "Update your server settings")
            if mode == "smtp":
                host     = ask("Mail server address", default=host)
                port     = int(ask("Port number", default=str(port)))
                username = ask("Your email address (login)", default=username)
                password = ask_password("Your password or App Password")
                success_msg("Server settings updated.")
            else:
                api_key = ask_password("New SendGrid API Key")
                success_msg("API key updated.")

        elif choice == "log":
            show_log()

        elif choice == "save":
            section_title("💾", "Save your settings")
            tip(
                "Give this profile a short memorable name.\n"
                "  Next time you open Pseudo Mailer, choose 'Load profile' to skip setup."
            )
            pname = ask("Choose a name for this profile", hint="e.g.  work  or  personal")
            profile_data.update({
                "host":       host,
                "port":       port,
                "username":   username,
                "from_email": from_email,
                "from_name":  from_name,
                "reply_to":   reply_to,
                "mode":       mode,
            })
            save_profile(pname, profile_data)

        elif choice == "exit":
            console.print()
            console.print(Panel(
                "  👋  [bold bright_cyan]Thanks for using Pseudo Mailer![/bold bright_cyan]\n\n"
                "  [dim]Session summary: [bold white]"
                + str(_session_sent) + "[/bold white] email"
                + ("s" if _session_sent != 1 else "") + " sent today.[/dim]",
                border_style="bright_cyan", padding=(0, 2)
            ))
            console.print()
            break

# ══════════════════════════════════════════════════════════════
#  MAIN WIZARD
# ══════════════════════════════════════════════════════════════
def wizard():
    global _session_sent, _session_log
    _session_sent = 0
    _session_log  = []

    banner()

    # Welcome
    info_box(
        "Welcome to Pseudo Mailer  👋",
        [
            "This tool sends emails from any email account.",
            "",
            "📌  Send to up to [bold]" + str(BATCH_MAX) + " people[/bold] at once.",
            "📌  Up to [bold]" + str(SESSION_MAX) + " total emails[/bold] per session.",
            "📌  The tool stays open — you decide when to exit.",
            "📌  Your settings can be saved so setup is faster next time.",
            "",
            "Just follow the steps — it will guide you through everything.",
        ]
    )
    console.print()

    # Load profile?
    has_profiles = list_profiles()
    loaded = {}
    if has_profiles:
        if confirm("Would you like to load one of your saved profiles?", False):
            pname  = ask("Type the profile name")
            loaded = get_profile(pname) or {}
            if loaded:
                success_msg("Profile '" + pname + "' loaded. Your saved settings are ready.")
            else:
                warning_msg(
                    "That profile was not found",
                    "We will set things up from scratch instead."
                )
    else:
        console.print(
            "  [dim]No saved profiles yet — we will set everything up now.\n"
            "  You can save your settings at the end.[/dim]"
        )
        console.print()

    profile_data = {}

    # ── Step 1: How to send ────────────────────────────────────
    section_title("⚡", "Step 1 of 3 — How would you like to send?")
    tip(
        "Not sure which to choose?\n"
        "  Pick SMTP if you have a regular email account (Gmail, Outlook, Yahoo, etc.)\n"
        "  Pick SendGrid if you have a SendGrid account or your SMTP keeps failing."
    )

    mode = pick(
        "Choose your sending method:",
        [
            ("smtp",     "📧  SMTP          Use my existing email account"),
            ("sendgrid", "🚀  SendGrid API  Professional delivery service (great for bulk sending)"),
        ]
    )
    profile_data["mode"] = mode
    console.print()
    success_msg("Great choice! Setting up " + ("SMTP" if mode == "smtp" else "SendGrid") + " mode.")

    # ── Step 2: Server settings ────────────────────────────────
    section_title("🖥️", "Step 2 of 3 — Your email account details")

    host, port, username, password, api_key = "", 587, "", "", ""

    if mode == "smtp":
        tip("First, tell us which email provider you use so we can fill in the server details for you.")

        preset_names = list(SMTP_PRESETS.keys())
        preset_opts  = [(str(i), name) for i, name in enumerate(preset_names, 1)]
        chosen_idx   = pick("Which email provider are you using?", preset_opts, default=str(len(preset_names)))
        preset_name  = preset_names[int(chosen_idx) - 1]
        p            = SMTP_PRESETS[preset_name]
        profile_data["preset"] = preset_name

        if p["host"]:
            host = p["host"]
            port = p["port"]
            console.print()
            console.print(
                "  [dim]Server set automatically to: [bold white]"
                + host + "[/bold white]  port [bold white]" + str(port) + "[/bold white][/dim]"
            )
        else:
            console.print()
            host = ask("Mail server address", hint="e.g.  mail.yourdomain.com")
            port = int(ask("Port number", default="587", hint="usually 587 or 465"))

        profile_data.update({"host": host, "port": port})
        console.print()

        # Provider-specific tips
        if "Gmail" in preset_name:
            tip(
                "Gmail users need an App Password — not your normal Gmail password.\n"
                "  How to get one: myaccount.google.com → Security → App Passwords"
            )
        elif "Yahoo" in preset_name:
            tip(
                "Yahoo users need an App Password.\n"
                "  How to get one: login.yahoo.com → Account Security → App Passwords"
            )
        elif "Outlook" in preset_name or "Hotmail" in preset_name:
            tip("You can use your regular Outlook/Hotmail password here.")
        elif "GMX" in preset_name:
            tip(
                "GMX users must first enable SMTP access:\n"
                "  Log in to gmx.com → Settings → Email → POP3/IMAP/SMTP → turn on"
            )

        username = ask(
            "Your email address",
            default=loaded.get("username", ""),
            hint="the address you log in with  e.g. yourname@gmail.com"
        )
        password = ask_password("Your password or App Password")
        profile_data["username"] = username

    else:
        tip(
            "Your SendGrid API key starts with 'SG.'\n"
            "  Find it in your SendGrid dashboard under Settings → API Keys."
        )
        api_key = ask_password("SendGrid API Key")

    # ── Step 3: Who is this from? ──────────────────────────────
    section_title("✉️", "Step 3 of 3 — Who is this email from?")
    tip("This is what recipients see in their inbox as the sender name and address.")

    from_email = ask(
        "Your email address (From)",
        default=loaded.get("from_email", username if mode == "smtp" else ""),
        hint="e.g.  yourname@gmail.com"
    )
    from_name = ask(
        "Your name or business name",
        default=loaded.get("from_name", ""),
        hint="optional — e.g.  John Smith  or  My Shop",
        required=False
    )
    reply_to = ask(
        "Reply-To address",
        default=loaded.get("reply_to", ""),
        hint="optional — where replies go (leave blank to use From address)",
        required=False
    )
    profile_data.update({
        "from_email": from_email,
        "from_name":  from_name,
        "reply_to":   reply_to,
    })

    if from_email and not valid_email(from_email):
        warning_msg(
            "That address looks unusual",
            "Make sure it has an @ symbol and a domain  e.g. yourname@gmail.com"
        )

    console.print()
    success_msg("Setup complete! Now let's compose your first email.")

    # First send
    _do_one_send(mode, host, port, username, password, api_key,
                 from_email, from_name, reply_to, profile_data)

    # Session loop
    _session_loop(mode, host, port, username, password, api_key,
                  from_email, from_name, reply_to, profile_data)

# ══════════════════════════════════════════════════════════════
#  CLI MODE
# ══════════════════════════════════════════════════════════════
def cli():
    ap = argparse.ArgumentParser(
        prog="pseudomailer",
        description="Pseudo Mailer — Send emails from any provider",
    )
    ap.add_argument("--mode",          choices=["smtp", "sendgrid"])
    ap.add_argument("--host")
    ap.add_argument("--port",          type=int, default=587)
    ap.add_argument("--username")
    ap.add_argument("--password")
    ap.add_argument("--api-key",       dest="api_key")
    ap.add_argument("--from",          dest="from_email")
    ap.add_argument("--from-name",     dest="from_name",   default="")
    ap.add_argument("--reply-to",      dest="reply_to",    default="")
    ap.add_argument("--to")
    ap.add_argument("--cc",            default="")
    ap.add_argument("--bcc",           default="")
    ap.add_argument("--subject")
    ap.add_argument("--text")
    ap.add_argument("--html")
    ap.add_argument("--attach")
    ap.add_argument("--profile")
    ap.add_argument("--save-profile",  dest="save_profile")
    ap.add_argument("--list-profiles", dest="list_profiles", action="store_true")
    ap.add_argument("--diagnose")
    args = ap.parse_args()

    if args.list_profiles:
        banner(); list_profiles(); return

    if args.diagnose:
        banner()
        host = args.diagnose
        section_title("🔍", "Testing connection to " + host)
        try:
            ip = socket.gethostbyname(host)
            success_msg("DNS resolved → " + ip)
        except Exception as e:
            error_msg("DNS failed", str(e), "Check the server address spelling.")
            return
        for p in [587, 465, 25, 2525]:
            if _port_open(host, p):
                success_msg("Port " + str(p) + " is open and reachable")
            else:
                console.print("  [yellow]  Port " + str(p) + " appears to be blocked[/yellow]")
        return

    if not any([args.mode, args.to, args.profile]):
        wizard(); return

    loaded = {}
    if args.profile:
        loaded = get_profile(args.profile) or {}
        if not loaded:
            error_msg("Profile not found", "'" + args.profile + "' does not exist.")
            sys.exit(1)

    mode        = args.mode       or loaded.get("mode",       "smtp")
    from_email  = args.from_email or loaded.get("from_email", "")
    from_name   = args.from_name  or loaded.get("from_name",  "")
    reply_to    = args.reply_to   or loaded.get("reply_to",   "")
    to          = parse_addrs(args.to  or "")
    cc          = parse_addrs(args.cc  or "")
    bcc         = parse_addrs(args.bcc or "")
    subject     = args.subject    or ""
    attachments = parse_addrs(args.attach or "")
    text_body   = args.text or ""
    html_body   = ""
    if args.html:
        html_body = open(args.html).read() if os.path.exists(args.html) else args.html

    total_r = len(to) + len(cc) + len(bcc)
    if total_r == 0:
        error_msg("No recipients", "Use --to to specify email addresses.")
        sys.exit(1)
    if total_r > BATCH_MAX:
        error_msg(
            "Too many recipients (" + str(total_r) + ")",
            "Maximum is " + str(BATCH_MAX) + " per send."
        )
        sys.exit(1)

    banner()
    success, used_port, used_label = _run_send(
        mode,
        args.host     or loaded.get("host",     ""),
        args.port     or loaded.get("port",     587),
        args.username or loaded.get("username", ""),
        args.password or getpass.getpass("  Password: "),
        args.api_key  or loaded.get("api_key",  ""),
        from_email, from_name, reply_to,
        to, cc, bcc, subject, text_body, html_body, attachments
    )

    if success is True:
        success_msg("Email sent via port " + str(used_port) + " [" + used_label + "]")
    elif used_label == "AUTH_FAILED":
        error_msg("Authentication failed", "Check your username and password.")
        sys.exit(1)
    else:
        error_msg("Send failed", "All connection strategies were exhausted.")
        sys.exit(1)


if __name__ == "__main__":
    try:
        cli()
    except KeyboardInterrupt:
        console.print()
        console.print()
        console.print("  [dim]Closed. Goodbye![/dim]")
        console.print()
