#!/usr/bin/env python3
"""
# security_scanner.py — a lightweight web security audit tool.

# LEGAL / ETHICAL NOTICE
# ----------------------
# This tool performs active probing (port scans, directory brute forcing,
# injection probes). Run it ONLY against systems you own or for which you have
# explicit, written authorization to test. Unauthorized scanning may be illegal
# in your jurisdiction. You are solely responsible for how you use this tool.
"""

from __future__ import annotations

import argparse
import json
import os
import socket
import ssl
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from requests.adapters import HTTPAdapter

try:
    from urllib3.util.retry import Retry
except Exception:  # pragma: no cover - very old urllib3
    Retry = None  # type: ignore[assignment]


# --------------------------------------------------------------------------- #
# Output helpers
# --------------------------------------------------------------------------- #
class Colors:
    """ANSI colors. Disabled automatically when output is not a TTY."""

    HEADER = "\033[95m"
    OKGREEN = "\033[92m"
    OKBLUE = "\033[94m"
    WARNING = "\033[93m"
    FAIL = "\033[91m"
    ENDC = "\033[0m"
    BOLD = "\033[1m"

    _enabled = True

    @classmethod
    def disable(cls) -> None:
        cls._enabled = False
        for name in ("HEADER", "OKGREEN", "OKBLUE", "WARNING", "FAIL", "ENDC", "BOLD"):
            setattr(cls, name, "")


# Severity ordering for summaries.
SEVERITIES = ("info", "low", "medium", "high")
SEV_COLOR = {
    "info": Colors.OKBLUE,
    "low": Colors.OKGREEN,
    "medium": Colors.WARNING,
    "high": Colors.FAIL,
}


@dataclass
class Finding:
    category: str
    message: str
    severity: str = "info"
    data: dict[str, Any] = field(default_factory=dict)


@dataclass
class ScanReport:
    target: str
    url: str
    started_at: str
    finished_at: str | None = None
    findings: list[Finding] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        return d


# --------------------------------------------------------------------------- #
# Scanner
# --------------------------------------------------------------------------- #
class SecurityScanner:
    DEFAULT_PORTS = [21, 22, 25, 53, 80, 110, 143, 443, 3306, 3389, 5432, 6379, 8080, 8443]
    SECURITY_HEADERS = [
        "Content-Security-Policy",
        "Strict-Transport-Security",
        "X-Frame-Options",
        "X-Content-Type-Options",
        "Referrer-Policy",
        "Permissions-Policy",
    ]
    SENSITIVE_PATHS = ["/admin", "/dashboard", "/profile", "/settings", "/login"]
    API_PATHS = ["/api", "/api/v1", "/swagger.json", "/openapi.json", "/api/docs", "/graphql"]
    
    # Default Wordlist
    DEFAULT_WORDLIST = [
        "/.env", "/config.php", "/backup.sql", "/.git/config", "/.git/HEAD",
        "/wp-config.php", "/phpinfo.php", "/admin", "/login", "/uploads",
        "/sitemap.xml", "/robots.txt", "/settings.php", "/web.config",
        "/.hg/", "/.svn/entries", "/database.sql", "/backup.zip",
        "/old/", "/db/", "/administrator/", "/wp-admin/", "/dashboard/",
        "/backup", "/tmp", "/logs", "/test", "/debug", "/install",
        "/setup", "/phpmyadmin", "/mysql", "/cpanel", "/webmail"
    ]
    
    # Subdomain List
    SUBDOMAINS = ["www", "mail", "dev", "test", "api", "admin", "staging", 
                "beta", "app", "blog", "shop", "support", "help", "docs",
                "backup", "internal", "portal", "dashboard", "secure",
                "vpn", "remote", "exchange", "owa", "webmail", "autodiscover"]
    
    # WAF Signatures
    WAF_SIGNATURES = {
        "Cloudflare": ["cf-ray", "__cfduid", "cloudflare"],
        "AWS": ["aws", "x-amz-", "cloudfront"],
        "Sucuri": ["sucuri", "x-sucuri"],
        "Akamai": ["akamai", "x-akamai"],
        "F5": ["bigip", "f5"],
        "ModSecurity": ["mod_security", "modsecurity"],
        "Wordfence": ["wordfence", "wf"],
        "Barracuda": ["barracuda", "x-barracuda"]
    }
    
    # Backup Patterns
    BACKUP_PATTERNS = ["backup", "old", "copy", "tmp", "temp", "~", "bak", "save"]
    BACKUP_EXTENSIONS = [".zip", ".tar.gz", ".tar", ".sql", ".bak", ".old", ".gz", ".7z"]

    def __init__(
        self,
        target: str,
        *,
        scheme: str = "https",
        timeout: float = 5.0,
        threads: int = 10,
        ports: list[int] | None = None,
        wordlist: str | None = None,
        user_agent: str | None = None,
        verify_tls: bool = True,
    ) -> None:
        host = self._normalize_host(target)
        if not host:
            raise ValueError(f"Could not parse a hostname from {target!r}")
        self.domain = host
        self.scheme = scheme
        self.url = f"{scheme}://{host}"
        self.timeout = timeout
        self.threads = max(1, threads)
        self.ports = ports or self.DEFAULT_PORTS
        self.verify_tls = verify_tls

        self.wordlist = self._load_wordlist(wordlist) if wordlist else self.DEFAULT_WORDLIST

        self.report = ScanReport(
            target=host,
            url=self.url,
            started_at=datetime.now(timezone.utc).isoformat(),
        )

        ua = user_agent or "security-scanner/2.0 (+https://example.invalid)"
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": ua})
        if Retry is not None:
            retry = Retry(
                total=2,
                backoff_factor=0.3,
                status_forcelist=(500, 502, 503, 504),
                allowed_methods=frozenset({"GET", "HEAD", "POST"}),
            )
            adapter = HTTPAdapter(max_retries=retry)
            self.session.mount("http://", adapter)
            self.session.mount("https://", adapter)

    # -- utilities -------------------------------------------------------- #
    @staticmethod
    def _normalize_host(target: str) -> str:
        target = target.strip()
        if "://" not in target:
            target = "//" + target
        parsed = urlparse(target)
        host = parsed.hostname or ""
        return host

    def _load_wordlist(self, wordlist_path: str) -> list[str]:
        if not os.path.exists(wordlist_path):
            print(f"[!] Wordlist not found: {wordlist_path}, using default")
            return self.DEFAULT_WORDLIST
        try:
            with open(wordlist_path, "r", encoding="utf-8", errors="ignore") as f:
                return [line.strip() for line in f if line.strip()]
        except Exception:
            print(f"[!] Error reading wordlist: {wordlist_path}, using default")
            return self.DEFAULT_WORDLIST

    def add(self, category: str, message: str, severity: str = "info", **data: Any) -> None:
        finding = Finding(category=category, message=message, severity=severity, data=data)
        self.report.findings.append(finding)
        color = SEV_COLOR.get(severity, Colors.ENDC)
        print(f"{color}[{category.upper()}]{Colors.ENDC} {message}")

    def _section(self, title: str) -> None:
        print(f"\n{Colors.BOLD}--- {title} ---{Colors.ENDC}")

    def _get(self, path: str = "", **kwargs: Any) -> requests.Response | None:
        url = urljoin(self.url + "/", path.lstrip("/")) if path else self.url
        kwargs.setdefault("timeout", self.timeout)
        kwargs.setdefault("verify", self.verify_tls)
        kwargs.setdefault("allow_redirects", True)
        try:
            return self.session.get(url, **kwargs)
        except requests.RequestException:
            return None

    def _progress(self, current: int, total: int, msg: str = "") -> None:
        if total == 0:
            return
        percent = (current / total) * 100
        bar_len = 30
        filled = int(bar_len * current / total)
        bar = "█" * filled + "░" * (bar_len - filled)
        print(f"\r[{bar}] {percent:5.1f}% {msg}", end="", flush=True)
        if current == total:
            print()

    def _count_severity(self, severity: str) -> int:
        return sum(1 for f in self.report.findings if f.severity == severity)

    # -- checks ----------------------------------------------------------- #
    def scan_ports(self) -> None:
        self._section("Port Scanning")
        with ThreadPoolExecutor(max_workers=self.threads) as executor:
            futures = {executor.submit(self._probe_port, p): p for p in self.ports}
            open_ports = []
            total = len(futures)
            for idx, fut in enumerate(as_completed(futures), 1):
                port = futures[fut]
                if fut.result():
                    open_ports.append(port)
                self._progress(idx, total, f"Scanning port {port}")
        for port in sorted(open_ports):
            self.add("port", f"Port {port} is OPEN", severity="low", port=port)
        if not open_ports:
            self.add("port", "No common ports found open", severity="info")

    def _probe_port(self, port: int) -> bool:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(self.timeout)
            try:
                return s.connect_ex((self.domain, port)) == 0
            except OSError:
                return False

    def check_headers(self) -> None:
        self._section("Security Headers")
        r = self._get()
        if r is None:
            self.add("error", "Header analysis failed (no response)", severity="medium")
            return
        print(f"[*] {self.url} | Status: {r.status_code}")
        for h in self.SECURITY_HEADERS:
            if h in r.headers:
                self.add("header", f"{h}: present", severity="info")
            else:
                self.add("header", f"{h}: MISSING", severity="medium", header=h)

    def check_ssl(self) -> None:
        self._section("SSL / TLS")
        if self.scheme != "https":
            self.add("ssl", "Target not scanned over https; skipping TLS check", severity="info")
            return
        context = ssl.create_default_context()
        if not self.verify_tls:
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
        try:
            with socket.create_connection((self.domain, 443), timeout=self.timeout) as sock:
                with context.wrap_socket(sock, server_hostname=self.domain) as ssock:
                    cipher = ssock.cipher()
                    version = ssock.version()
                    cert = ssock.getpeercert()
        except (OSError, ssl.SSLError) as e:
            self.add("ssl", f"Cannot establish TLS: {e}", severity="medium")
            return

        if cipher:
            name, proto, bits = cipher
            sev = "medium" if (bits or 0) < 128 else "info"
            self.add("ssl", f"Cipher {name} ({bits} bits), {version}", severity=sev)
        weak = {"TLSv1", "TLSv1.1", "SSLv3", "SSLv2"}
        if version in weak:
            self.add("ssl", f"Weak protocol negotiated: {version}", severity="high")
        self._check_cert_expiry(cert)

    def _check_cert_expiry(self, cert: dict[str, Any] | None) -> None:
        if not cert:
            return
        not_after = cert.get("notAfter")
        if not not_after:
            return
        try:
            expires = datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z").replace(
                tzinfo=timezone.utc
            )
        except ValueError:
            return
        days = (expires - datetime.now(timezone.utc)).days
        if days < 0:
            self.add("ssl", f"Certificate EXPIRED ({-days} days ago)", severity="high")
        elif days < 21:
            self.add("ssl", f"Certificate expires soon ({days} days)", severity="medium")
        else:
            self.add("ssl", f"Certificate valid for {days} more days", severity="info")

    def check_cookies(self) -> None:
        self._section("Cookie Security")
        r = self._get()
        if r is None:
            self.add("error", "Cannot connect to check cookies", severity="medium")
            return
        if not r.cookies:
            self.add("cookie", "No cookies set", severity="info")
            return
        for c in r.cookies:
            http_only = bool(c._rest and "HttpOnly" in (c._rest or {}))
            issues = []
            if not c.secure:
                issues.append("missing Secure")
            if not http_only:
                issues.append("missing HttpOnly")
            sev = "medium" if issues else "info"
            detail = ", ".join(issues) if issues else "Secure + HttpOnly set"
            self.add(
                "cookie",
                f"{c.name}: {detail}",
                severity=sev,
                secure=c.secure,
                http_only=http_only,
            )

    def check_info(self) -> None:
        self._section("Information Disclosure")
        r = self._get()
        if r is None:
            return
        for header in ("Server", "X-Powered-By", "X-AspNet-Version"):
            value = r.headers.get(header)
            if value:
                self.add("info", f"{header}: {value}", severity="low", header=header, value=value)

    def find_sensitive_files(self) -> None:
        self._section("Directory / File Discovery")
        paths = self.wordlist if self.wordlist else self.DEFAULT_WORDLIST
        if not paths:
            self.add("dirscan", "No wordlist available; skipping", severity="info")
            return

        def probe(path: str) -> tuple[str, int] | None:
            r = self._get(path, allow_redirects=False)
            if r is not None and r.status_code in (200, 301, 302, 401, 403):
                return path, r.status_code
            return None

        found = 0
        total = len(paths)
        with ThreadPoolExecutor(max_workers=self.threads) as executor:
            futures = {executor.submit(probe, path): path for path in paths}
            for idx, fut in enumerate(as_completed(futures), 1):
                result = fut.result()
                if result:
                    path, status = result
                    if path in ["/.env", "/.git/config", "/.git/HEAD", "/wp-config.php", 
                                "/config.php", "/phpinfo.php", "/web.config"]:
                        sev = "high"
                    elif path in ["/backup.sql", "/backup.zip", "/database.sql", 
                                  "/admin", "/login", "/wp-admin", "/administrator"]:
                        sev = "medium"
                    else:
                        sev = "low"
                    self.add("found", f"{path} (Status: {status})", severity=sev, path=path, status=status)
                    found += 1
                self._progress(idx, total, f"Scanning {paths[idx-1][:30]}...")
        
        if found == 0:
            self.add("dirscan", "No interesting files/directories found", severity="info")
        else:
            self.add("dirscan", f"Found {found} interesting paths", severity="info")

    def check_api_endpoints(self) -> None:
        self._section("API Endpoint Discovery")
        found = 0
        for path in self.API_PATHS:
            r = self._get(path, allow_redirects=False)
            if r is not None and r.status_code in (200, 401, 403):
                sev = "medium" if r.status_code == 200 else "low"
                self.add("api", f"{path} (Status: {r.status_code})", severity=sev, path=path)
                found += 1
        if found == 0:
            self.add("api", "No API endpoints found", severity="info")

    def check_access_control(self) -> None:
        self._section("Access Control")
        found = 0
        for path in self.SENSITIVE_PATHS:
            r = self._get(path, allow_redirects=False)
            if r is not None and r.status_code == 200:
                self.add(
                    "access",
                    f"Sensitive path reachable without auth: {path}",
                    severity="medium",
                    path=path,
                )
                found += 1
        if found == 0:
            self.add("access", "No sensitive paths publicly accessible", severity="info")

    def discover_subdomains(self) -> None:
        self._section("Subdomain Discovery")
        
        def check_sub(sub: str) -> tuple[str, bool] | None:
            try:
                url = f"http://{sub}.{self.domain}"
                r = self.session.head(url, timeout=self.timeout, allow_redirects=False)
                if r.status_code < 400:
                    return (sub, True)
            except:
                pass
            return None
        
        found = []
        total = len(self.SUBDOMAINS)
        with ThreadPoolExecutor(max_workers=self.threads) as executor:
            futures = {executor.submit(check_sub, sub): sub for sub in self.SUBDOMAINS}
            for idx, fut in enumerate(as_completed(futures), 1):
                result = fut.result()
                if result and result[1]:
                    found.append(result[0])
                    self.add("subdomain", f"{result[0]}.{self.domain} - Found!", severity="low")
                self._progress(idx, total, f"Checking {futures[fut]}...")
        
        if found:
            self.add("subdomain", f"Found {len(found)} subdomains", severity="info")
        else:
            self.add("subdomain", "No subdomains found", severity="info")

    def detect_waf(self) -> None:
        self._section("WAF Detection")
        r = self._get()
        if not r:
            self.add("waf", "Cannot connect to detect WAF", severity="info")
            return
        
        detected = []
        for waf, sigs in self.WAF_SIGNATURES.items():
            for sig in sigs:
                for header, value in r.headers.items():
                    if sig.lower() in header.lower() or sig.lower() in str(value).lower():
                        if waf not in detected:
                            detected.append(waf)
                        break
                if waf in detected:
                    break
        
        if detected:
            self.add("waf", f"✅ WAF detected: {', '.join(detected)}", severity="info")
        else:
            try:
                test_url = f"{self.url}/?id=1%20OR%201=1"
                test_resp = self.session.get(test_url, timeout=self.timeout)
                if test_resp.status_code in (403, 406, 503):
                    self.add("waf", "⚠️ Possible WAF detected (blocked test payload)", severity="info")
                else:
                    self.add("waf", "ℹ️ No WAF detected", severity="info")
            except:
                self.add("waf", "ℹ️ No WAF detected", severity="info")

    def check_cors(self) -> None:
        self._section("CORS Configuration")
        
        r = self._get("/", headers={"Origin": "https://evil.com"})
        if not r:
            self.add("cors", "Cannot check CORS", severity="info")
            return
        
        if "Access-Control-Allow-Origin" not in r.headers:
            self.add("cors", "No CORS headers present", severity="info")
            return
        
        allow_origin = r.headers.get("Access-Control-Allow-Origin")
        if allow_origin == "*":
            self.add("cors", "⚠️ Wildcard CORS (*) allowed", severity="high")
        elif "evil.com" in allow_origin or allow_origin == self.url:
            self.add("cors", "⚠️ CORS reflects arbitrary origin", severity="high")
        else:
            self.add("cors", f"✅ CORS configured: {allow_origin}", severity="info")

    def check_directory_listing(self) -> None:
        self._section("Directory Listing")
        dirs_to_check = ["/images/", "/css/", "/js/", "/uploads/", "/files/", "/assets/"]
        found = False
        
        for path in dirs_to_check:
            r = self._get(path)
            if r and r.status_code == 200:
                if "Index of" in r.text or "Parent Directory" in r.text:
                    self.add("dirlist", f"Directory listing enabled: {path}", severity="medium")
                    found = True
        
        if not found:
            self.add("dirlist", "No directory listing found", severity="info")

    def check_backup_files(self) -> None:
        self._section("Backup Files")
        found = False
        
        for pattern in self.BACKUP_PATTERNS:
            for ext in self.BACKUP_EXTENSIONS:
                path = f"/{pattern}{ext}"
                r = self._get(path)
                if r and r.status_code == 200:
                    self.add("backup", f"Found: {pattern}{ext}", severity="high")
                    found = True
        
        if not found:
            self.add("backup", "No backup files found", severity="info")

    #============ FIX: robots.txt - Show ALL paths ===========
    def analyze_robots(self) -> None:
        self._section("robots.txt Analysis")
        r = self._get("/robots.txt")
        if not r or r.status_code != 200:
            self.add("robots", "robots.txt not found", severity="info")
            return
        
        self.add("robots", "✅ robots.txt found", severity="info")
        disallowed = []
        sitemaps = []
        
        for line in r.text.split("\n"):
            line = line.strip()
            if line.lower().startswith("disallow:"):
                path = line.replace("Disallow:", "").strip()
                if path and path != "/":
                    disallowed.append(path)
            elif line.lower().startswith("sitemap:"):
                sitemap_url = line.replace("Sitemap:", "").strip()
                if sitemap_url:
                    sitemaps.append(sitemap_url)
        
        # Show ALL disallowed paths (no truncation)
        if disallowed:
            self.add("robots", f"Found {len(disallowed)} disallowed paths:", severity="info")
            for path in disallowed:
                self.add("robots", f"  ⛔ {path}", severity="low")
        else:
            self.add("robots", "No disallowed paths found", severity="info")
        
        # Show sitemaps
        if sitemaps:
            self.add("robots", f"Found {len(sitemaps)} sitemap(s):", severity="info")
            for sitemap in sitemaps[:3]:  # Show first 3 sitemaps
                self.add("robots", f"  📄 {sitemap}", severity="info")
            if len(sitemaps) > 3:
                self.add("robots", f"  ... and {len(sitemaps) - 3} more sitemaps", severity="info")

    def test_rate_limiting(self) -> None:
        self._section("Rate Limiting Test")
        
        start = time.time()
        success = 0
        total = 10
        
        for i in range(total):
            r = self._get("/")
            if r and r.status_code == 200:
                success += 1
            time.sleep(0.1)
        
        elapsed = time.time() - start
        
        if success == total:
            self.add("ratelimit", "⚠️ No rate limiting detected (10/10 succeeded)", severity="medium")
        elif success >= 7:
            self.add("ratelimit", f"⚠️ Weak rate limiting ({success}/{total} succeeded)", severity="low")
        else:
            self.add("ratelimit", f"✅ Rate limiting active ({success}/{total} succeeded)", severity="info")
        self.add("ratelimit", f"Completed in {elapsed:.2f}s", severity="info")

    # -- driver ----------------------------------------------------------- #
    def run(self, checks: list[str] | None = None) -> ScanReport:
        all_checks: dict[str, Any] = {
            "ports": self.scan_ports,
            "headers": self.check_headers,
            "ssl": self.check_ssl,
            "cookies": self.check_cookies,
            "info": self.check_info,
            "dirscan": self.find_sensitive_files,
            "api": self.check_api_endpoints,
            "access": self.check_access_control,
            "subdomains": self.discover_subdomains,
            "waf": self.detect_waf,
            "cors": self.check_cors,
            "dirlist": self.check_directory_listing,
            "backup": self.check_backup_files,
            "robots": self.analyze_robots,
            "ratelimit": self.test_rate_limiting,
        }
        
        selected = checks or list(all_checks)
        print(
            f"\n{Colors.HEADER}{Colors.BOLD}=== Security Audit: {self.domain} ==={Colors.ENDC}"
        )
        print(f"{Colors.OKBLUE}[*] Checks: {', '.join(selected)}{Colors.ENDC}")
        print(f"{Colors.OKBLUE}[*] Threads: {self.threads}, Timeout: {self.timeout}s{Colors.ENDC}")
        print(f"{Colors.OKBLUE}[*] Wordlist: {'custom' if self.wordlist != self.DEFAULT_WORDLIST else 'default'}{Colors.ENDC}")
        
        for name in selected:
            fn = all_checks.get(name)
            if fn is None:
                self.add("error", f"Unknown check: {name}", severity="info")
                continue
            try:
                fn()
            except Exception as e:
                self.add("error", f"Check {name!r} crashed: {e}", severity="medium")

        self.report.finished_at = datetime.now(timezone.utc).isoformat()
        self._print_summary()
        return self.report

    def _print_summary(self) -> None:
        counts = {s: 0 for s in SEVERITIES}
        for f in self.report.findings:
            counts[f.severity] = counts.get(f.severity, 0) + 1
        print(f"\n{Colors.BOLD}[+] Audit finished.{Colors.ENDC}")
        parts = [f"{SEV_COLOR.get(s, '')}{s}: {counts.get(s, 0)}{Colors.ENDC}" for s in SEVERITIES]
        print("    " + "  ".join(parts))
        print(f"    Total findings: {sum(counts.values())}")


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Lightweight web security audit tool (authorized use only).",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("target", nargs="?", help="Target domain or URL (e.g. example.com)")
    p.add_argument("--scheme", choices=("http", "https"), default="https")
    p.add_argument("--timeout", type=float, default=5.0)
    p.add_argument("--threads", type=int, default=10)
    p.add_argument(
        "--ports",
        help="Comma-separated ports to scan (default: common set)",
    )
    p.add_argument("--wordlist", help="Path to wordlist for directory discovery")
    p.add_argument("--user-agent", help="Custom User-Agent string")
    p.add_argument(
        "--checks",
        help="Comma-separated subset of checks to run "
        "(ports,headers,ssl,cookies,info,dirscan,api,access,"
        "subdomains,waf,cors,dirlist,backup,robots,ratelimit)",
    )
    p.add_argument("--insecure", action="store_true", help="Do not verify TLS certificates")
    p.add_argument("--json", dest="json_out", metavar="FILE", help="Write JSON report to FILE")
    p.add_argument("--no-color", action="store_true", help="Disable colored output")
    p.add_argument(
        "--yes",
        action="store_true",
        help="Skip the interactive authorization confirmation",
    )
    return p.parse_args(argv)


def confirm_authorization(target: str, assume_yes: bool) -> bool:
    if assume_yes:
        return True
    print(
        f"{Colors.WARNING}You are about to actively scan '{target}'.\n"
        f"Only proceed if you own this system or have written authorization."
        f"{Colors.ENDC}"
    )
    try:
        answer = input("Type 'y' to continue: ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        return False
    return answer == "y"


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    if args.no_color or not sys.stdout.isatty():
        Colors.disable()

    target = args.target or input("Enter target domain (e.g. example.com): ").strip()
    if not target:
        print("No target provided.", file=sys.stderr)
        return 2

    if not confirm_authorization(target, args.yes):
        print("Aborted: authorization not confirmed.")
        return 1

    ports = None
    if args.ports:
        try:
            ports = [int(x) for x in args.ports.split(",") if x.strip()]
        except ValueError:
            print("Invalid --ports value.", file=sys.stderr)
            return 2

    checks = [c.strip() for c in args.checks.split(",")] if args.checks else None

    try:
        scanner = SecurityScanner(
            target,
            scheme=args.scheme,
            timeout=args.timeout,
            threads=args.threads,
            ports=ports,
            wordlist=args.wordlist,
            user_agent=args.user_agent,
            verify_tls=not args.insecure,
        )
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2

    report = scanner.run(checks)

    if args.json_out is not None:
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump(report.to_dict(), f, indent=2)
        print(f"\n[+] JSON report written to {args.json_out}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
