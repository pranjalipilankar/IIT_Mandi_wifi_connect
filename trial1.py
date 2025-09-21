#!/usr/bin/env python3
"""
auto_login_iitmandi_simple.py
Hardcoded credentials version for IIT Mandi captive portal.
"""

import re
import time
import urllib3
import requests

# Disable warnings for self-signed campus certs
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# 🔒 Hardcode your credentials here
USERNAME = "B22120"
PASSWORD = "pRED&824"

# Default values observed from the portal
GOOGLE_CHECK_URL = "http://clients3.google.com/generate_204"
DEFAULT_4TREDIR = "https://login.iitmandi.ac.in:1003/portal?"


def is_online(timeout: float = 5.0) -> bool:
    try:
        r = requests.get(GOOGLE_CHECK_URL, timeout=timeout)
        return r.status_code == 204
    except requests.RequestException:
        return False


def detect_captive_portal(timeout: float = 5.0):
    try:
        r = requests.get(GOOGLE_CHECK_URL, timeout=timeout, allow_redirects=True)
    except requests.RequestException:
        return None

    if r.status_code == 204:
        return None

    html = r.text or ""
    m = re.search(r'window\.location\s*=\s*"([^"]+)"', html)
    if m:
        return m.group(1)
    m2 = re.search(r'location\.href\s*=\s*"([^"]+)"', html)
    if m2:
        return m2.group(1)
    return None


def fetch_portal_and_magic(session: requests.Session, fgtauth_url: str):
    headers = {"User-Agent": "Mozilla/5.0"}
    resp = session.get(fgtauth_url, headers=headers, verify=False, timeout=10)
    resp.raise_for_status()
    html = resp.text

    m = re.search(r'<input[^>]*name=["\']magic["\'][^>]*value=["\']([^"\']+)["\']', html, re.IGNORECASE)
    magic = m.group(1) if m else None

    parsed = requests.utils.urlparse(fgtauth_url)
    post_target = "https://login.iitmandi.ac.in:1003"
    return post_target, magic, html


def perform_login(session, fgtauth_url, username, password, magic):
    post_target = "https://login.iitmandi.ac.in:1003/"
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Referer": fgtauth_url,
        "Host": "login.iitmandi.ac.in:1003",
    }
    payload = {
        "username": username,
        "password": password,
        "magic": magic,
        "4Tredir": "https://login.iitmandi.ac.in:1003/portal?",
    }
    resp = session.post(post_target, data=payload, headers=headers, verify=False, timeout=10)
    return resp


def auto_login():
    if is_online():
        print("[+] Already online ✅")
        return True

    fgtauth_url = detect_captive_portal()
    if not fgtauth_url:
        print("[-] No captive portal detected.")
        return False
    print(f"[+] Captive portal detected: {fgtauth_url}")

    session = requests.Session()
    post_target, magic, page_html = fetch_portal_and_magic(session, fgtauth_url)
    print(f"[+] Post target: {post_target}")
    print(f"[+] Magic: {magic}")

    # extract other hidden fields
    hidden_fields = {}
    for match in re.finditer(
        r'<input[^>]*type=["\']hidden["\'][^>]*name=["\']([^"\']+)["\'][^>]*value=["\']([^"\']*)["\']',
        page_html,
        re.IGNORECASE,
    ):
        name, val = match.group(1), match.group(2)
        if name.lower() not in ("magic", "4tredir"):
            hidden_fields[name] = val

    if hidden_fields:
        print("[*] Extra hidden fields found:", hidden_fields)

    resp = perform_login(session, fgtauth_url, USERNAME, PASSWORD, magic)
    print(f"[*] POST status: {resp.status_code}")
    print(resp.text[:400])  # debug snippet

    time.sleep(1)
    if is_online():
        print("[+] Login successful ✅")
        return True
    else:
        print("[!] Login request sent, but internet still blocked ❌")
        return False


if __name__ == "__main__":
    auto_login()
