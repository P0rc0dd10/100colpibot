#!/usr/bin/env python3
"""
100 Colpi di Lima - Bot Telegram H24 & Notifiche Drop Istantanee
Supporta utenti multipli e/o gruppi Telegram.
Zero dipendenze esterne (solo libreria standard Python).
"""

import http.server
import json
import os
import re
import socketserver
import ssl
import sys
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta

BASE_URL = "https://www.100colpidilima.com"
CONFIG_FILE = os.path.join(os.path.dirname(__file__), "telegram_config.json")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json",
}
SSL_CTX = ssl.create_default_context()


def get_italian_now():
    """Restituisce la data e l'ora corrente nel fuso orario italiano (Europe/Rome), gestendo automaticamente ora solare/legale."""
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("Europe/Rome"))
    except Exception:
        pass
    now_utc = datetime.now(timezone.utc)
    year = now_utc.year
    mar_last = max(d for d in range(25, 32) if datetime(year, 3, d).weekday() == 6)
    dst_start = datetime(year, 3, mar_last, 1, 0, tzinfo=timezone.utc)
    oct_last = max(d for d in range(25, 32) if datetime(year, 10, d).weekday() == 6)
    dst_end = datetime(year, 10, oct_last, 1, 0, tzinfo=timezone.utc)
    offset = timedelta(hours=2) if dst_start <= now_utc < dst_end else timedelta(hours=1)
    return now_utc.astimezone(timezone(offset))


def get_italian_time_str(fmt="%H:%M:%S"):
    return get_italian_now().strftime(fmt)


def parse_chat_ids(val):
    """Accetta un intero, una stringa con virgole, o una lista di chat ID."""
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    if isinstance(val, (int, str)):
        raw = str(val)
        return [x.strip() for x in raw.split(",") if x.strip()]
    return []


def load_config():
    cfg = {
        "bot_token": os.environ.get("BOT_TOKEN", ""),
        "chat_ids": parse_chat_ids(os.environ.get("CHAT_ID") or os.environ.get("CHAT_IDS", "")),
        "check_interval_seconds": int(os.environ.get("CHECK_INTERVAL", "10")),
        "keywords": [],
    }
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                file_cfg = json.load(f)
                if not cfg["bot_token"]:
                    cfg["bot_token"] = file_cfg.get("bot_token", "")
                if not cfg["chat_ids"]:
                    raw_id = file_cfg.get("chat_ids") or file_cfg.get("chat_id", "")
                    cfg["chat_ids"] = parse_chat_ids(raw_id)
                if "check_interval_seconds" in file_cfg and not os.environ.get("CHECK_INTERVAL"):
                    cfg["check_interval_seconds"] = file_cfg["check_interval_seconds"]
                if "keywords" in file_cfg:
                    cfg["keywords"] = file_cfg.get("keywords", [])
        except Exception:
            pass
    return cfg


def save_config(cfg):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)


# Health check HTTP server per Render.com Web Service
class HealthCheckHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"OK - 100 Colpi di Lima Telegram Bot is Running H24\n")


def start_health_check_server(port):
    try:
        with socketserver.TCPServer(("", port), HealthCheckHandler) as httpd:
            print(f"[✓] Render Health-Check HTTP Server attivo sulla porta {port}")
            httpd.serve_forever()
    except Exception as e:
        print(f"[!] Errore avvio HTTP server su porta {port}: {e}")


def send_tg_api(method, payload, bot_token):
    url = f"https://api.telegram.org/bot{bot_token}/{method}"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, context=SSL_CTX, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        return {"ok": False, "error": str(e)}


def send_single_alert(bot_token, chat_id, text, buttons=None, photo_url=None):
    reply_markup = None
    if buttons:
        reply_markup = {"inline_keyboard": buttons}

    if photo_url and photo_url.startswith("http"):
        payload = {
            "chat_id": chat_id,
            "photo": photo_url,
            "caption": text,
            "parse_mode": "HTML",
        }
        if reply_markup:
            payload["reply_markup"] = reply_markup
        res = send_tg_api("sendPhoto", payload, bot_token)
        if res.get("ok"):
            return

    # Fallback su messaggio testo
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": False,
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    send_tg_api("sendMessage", payload, bot_token)


def broadcast_alert(bot_token, chat_ids, text, buttons=None, photo_url=None):
    """Invia la notifica a tutti i destinatari configurati (utenti o gruppi)."""
    for cid in chat_ids:
        try:
            send_single_alert(bot_token, cid, text, buttons, photo_url)
            time.sleep(0.08)  # Breve pausa per rispetto dei rate-limit Telegram
        except Exception:
            pass


def get_variant_stock(variant_id):
    url = f"{BASE_URL}/cart/add.js"
    data = json.dumps({"items": [{"id": int(variant_id), "quantity": 99999}]}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "User-Agent": HEADERS["User-Agent"],
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, context=SSL_CTX, timeout=5) as resp:
            return ">9999 pz"
    except urllib.error.HTTPError as e:
        if e.code == 422:
            try:
                body = json.loads(e.read().decode("utf-8"))
                nums = re.findall(r"\d+", body.get("message", ""))
                if nums:
                    return f"{nums[0]} pz"
            except Exception:
                pass
            return "0 pz (Esaurito)"
        return "N/D"
    except Exception:
        return "N/D"


def fetch_latest_products(limit=30):
    ts = int(time.time() * 1000)
    url = f"{BASE_URL}/products.json?limit={limit}&_={ts}"
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, context=SSL_CTX, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data.get("products", [])
    except Exception:
        return None


def fetch_all_products():
    all_prods = []
    page = 1
    while True:
        url = f"{BASE_URL}/products.json?limit=250&page={page}"
        req = urllib.request.Request(url, headers=HEADERS)
        try:
            with urllib.request.urlopen(req, context=SSL_CTX, timeout=10) as resp:
                batch = json.loads(resp.read().decode("utf-8")).get("products", [])
                if not batch:
                    break
                all_prods.extend(batch)
                page += 1
        except Exception:
            break
    return all_prods


def handle_commands(bot_token, authorized_chat_ids):
    """Gestisce comandi interattivi per tutti gli utenti autorizzati."""
    last_update_id = 0
    auth_set = set(authorized_chat_ids)

    while True:
        try:
            url = f"https://api.telegram.org/bot{bot_token}/getUpdates?offset={last_update_id + 1}&timeout=20"
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, context=SSL_CTX, timeout=25) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                updates = data.get("result", [])

                for u in updates:
                    last_update_id = u["update_id"]
                    msg = u.get("message")
                    if not msg:
                        continue

                    chat_id = str(msg.get("chat", {}).get("id", ""))
                    if auth_set and chat_id not in auth_set:
                        continue

                    text = msg.get("text", "").strip()

                    if text.startswith("/start") or text.startswith("/aiuto"):
                        help_text = (
                            "👋 <b>Bot 100 Colpi di Lima H24 Attivo!</b>\n\n"
                            "Ti avviserò in tempo reale per ogni nuovo drop o restock.\n\n"
                            "<b>Comandi disponibili:</b>\n"
                            "• <code>/ultimi</code> — Mostra gli ultimi 5 prodotti caricati\n"
                            "• <code>/cerca &lt;nome&gt;</code> — Cerca prodotti (es. <code>/cerca fiber</code>)\n"
                            "• <code>/status</code> — Stato del radar H24\n"
                        )
                        send_single_alert(bot_token, chat_id, help_text)

                    elif text.startswith("/status"):
                        send_single_alert(
                            bot_token,
                            chat_id,
                            f"🟢 <b>Radar H24 Operativo!</b>\nDestinatari attivi: {len(auth_set)} utente/i.",
                        )

                    elif text.startswith("/ultimi"):
                        prods = fetch_latest_products(limit=5)
                        if not prods:
                            send_single_alert(bot_token, chat_id, "Errore nel recupero degli ultimi prodotti.")
                            continue

                        for p in prods:
                            v = p["variants"][0] if p.get("variants") else {}
                            v_id = v.get("id", "")
                            price = v.get("price", "0.00")
                            avail = "🟢 Disponibile" if v.get("available") else "🔴 Esaurito"
                            stock = get_variant_stock(v_id) if v.get("available") else "0 pz"
                            img = p["images"][0]["src"] if p.get("images") else None

                            checkout_url = f"{BASE_URL}/cart/add?id={v_id}&quantity=1&return_to=/checkout"
                            cart_url = f"{BASE_URL}/cart/add?id={v_id}&quantity=1&return_to=/cart"

                            msg_text = (
                                f"📦 <b>{p['title']}</b>\n"
                                f"💶 Prezzo: <b>{price} €</b>\n"
                                f"📊 Stato: <b>{avail} ({stock})</b>"
                            )
                            buttons = [
                                [{"text": "⚡ Compra Subito (Account)", "url": checkout_url}],
                                [{"text": "🛒 Aggiungi al Carrello", "url": cart_url}],
                            ]
                            send_single_alert(bot_token, chat_id, msg_text, buttons, img)
                            time.sleep(0.3)

                    elif text.startswith("/cerca"):
                        q = text.replace("/cerca", "").strip()
                        if not q:
                            send_single_alert(bot_token, chat_id, "Uso: <code>/cerca nome_prodotto</code> (es. <code>/cerca fiber</code>)")
                            continue

                        all_p = fetch_all_products()
                        terms = q.lower().split()
                        matches = []
                        for p in all_p:
                            full = f"{p.get('title','')} {p.get('handle','')}".lower()
                            if all(t in full for t in terms):
                                matches.append(p)
                                if len(matches) >= 4:
                                    break

                        if not matches:
                            send_single_alert(bot_token, chat_id, f"Nessun prodotto trovato per: <i>{q}</i>")
                            continue

                        for p in matches:
                            v = p["variants"][0] if p.get("variants") else {}
                            v_id = v.get("id", "")
                            price = v.get("price", "0.00")
                            avail = "🟢 Disponibile" if v.get("available") else "🔴 Esaurito"
                            stock = get_variant_stock(v_id) if v.get("available") else "0 pz"
                            img = p["images"][0]["src"] if p.get("images") else None

                            checkout_url = f"{BASE_URL}/cart/add?id={v_id}&quantity=1&return_to=/checkout"
                            cart_url = f"{BASE_URL}/cart/add?id={v_id}&quantity=1&return_to=/cart"

                            msg_text = (
                                f"📦 <b>{p['title']}</b>\n"
                                f"💶 Prezzo: <b>{price} €</b>\n"
                                f"📊 Stato: <b>{avail} ({stock})</b>"
                            )
                            buttons = [
                                [{"text": "⚡ Compra Subito (Account)", "url": checkout_url}],
                                [{"text": "🛒 Aggiungi al Carrello", "url": cart_url}],
                            ]
                            send_single_alert(bot_token, chat_id, msg_text, buttons, img)
                            time.sleep(0.3)
        except Exception:
            time.sleep(3)


def monitor_loop(bot_token, chat_ids, interval, keywords):
    """Ciclo principale H24 con broadcast a tutti i destinatari."""
    print(f"[*] Inizializzazione memoria prodotti dello store...")
    initial = fetch_all_products()
    known = {}
    for p in initial:
        known[p["id"]] = {
            "title": p.get("title", ""),
            "handle": p.get("handle", ""),
            "variants": {v["id"]: v.get("available", False) for v in p.get("variants", [])},
        }

    print(f"[✓] {len(known)} prodotti registrati. Monitor H24 avviato.")
    print(f"[*] Destinatari attivi: {chat_ids}")

    while True:
        try:
            products = fetch_latest_products(limit=25)
            if products is not None:
                for p in products:
                    p_id = p["id"]
                    title = p.get("title", "Senza Titolo")
                    handle = p.get("handle", "")
                    variants = p.get("variants", [])
                    img = p["images"][0]["src"] if p.get("images") else None

                    matches_kw = True
                    if keywords:
                        target = f"{title.lower()} {handle.lower()}"
                        matches_kw = any(k.lower() in target for k in keywords)

                    # 1. NUOVO PRODOTTO
                    if p_id not in known:
                        known[p_id] = {
                            "title": title,
                            "handle": handle,
                            "variants": {v["id"]: v.get("available", False) for v in variants},
                        }
                        if matches_kw:
                            first_v = variants[0] if variants else {}
                            v_id = first_v.get("id", "")
                            v_price = first_v.get("price", "N/A")
                            v_stock = get_variant_stock(v_id) if first_v.get("available") else "0 pz"

                            checkout_url = f"{BASE_URL}/cart/add?id={v_id}&quantity=1&return_to=/checkout"
                            cart_url = f"{BASE_URL}/cart/add?id={v_id}&quantity=1&return_to=/cart"

                            text = (
                                f"🚨 <b>NUOVO DROP RILEVATO!</b> 🚨\n\n"
                                f"📦 <b>{title}</b>\n"
                                f"💶 Prezzo: <b>{v_price} €</b>\n"
                                f"📊 Scorte iniziali: <b>{v_stock}</b>\n"
                                f"📅 Rilevato alle: <b>{get_italian_time_str('%H:%M:%S')}</b>\n"
                            )
                            buttons = [
                                [{"text": "⚡ COMPRA SUBITO (ACCOUNT)", "url": checkout_url}],
                                [{"text": "🛒 Aggiungi al Carrello", "url": cart_url}],
                                [{"text": "🔗 Vedi sul Sito", "url": f"{BASE_URL}/products/{handle}"}],
                            ]
                            print(f"[!] Drop rilevato: {title} ({v_stock}) -> Invio alert a {len(chat_ids)} destinatari...")
                            broadcast_alert(bot_token, chat_ids, text, buttons, img)

                    # 2. RESTOCK
                    else:
                        stored_variants = known[p_id]["variants"]
                        for v in variants:
                            v_id = v["id"]
                            curr_avail = v.get("available", False)
                            prev_avail = stored_variants.get(v_id, False)

                            if not prev_avail and curr_avail:
                                stored_variants[v_id] = True
                                if matches_kw:
                                    v_price = v.get("price", "N/A")
                                    v_stock = get_variant_stock(v_id)
                                    checkout_url = f"{BASE_URL}/cart/add?id={v_id}&quantity=1&return_to=/checkout"

                                    text = (
                                        f"🟢 <b>RESTOCK RILEVATO!</b> 🟢\n\n"
                                        f"📦 <b>{title}</b> ({v.get('title')})\n"
                                        f"💶 Prezzo: <b>{v_price} €</b>\n"
                                        f"📊 Scorte ricaricate: <b>{v_stock}</b>\n"
                                        f"📅 Rilevato alle: <b>{get_italian_time_str('%H:%M:%S')}</b>\n"
                                    )
                                    buttons = [
                                        [{"text": "⚡ COMPRA SUBITO (ACCOUNT)", "url": checkout_url}],
                                    ]
                                    print(f"[!] Restock rilevato: {title} -> Invio alert a {len(chat_ids)} destinatari...")
                                    broadcast_alert(bot_token, chat_ids, text, buttons, img)
                            else:
                                stored_variants[v_id] = curr_avail
        except Exception:
            pass

        time.sleep(interval)


def main():
    print("=" * 60)
    print("  100 Colpi di Lima - Bot Telegram H24 (Multi-Destinatario)")
    print("=" * 60)

    cfg = load_config()

    if not cfg.get("bot_token") or not cfg.get("chat_ids"):
        print("\n[!] Configurazione Telegram mancante.")
        token = input("Inserisci il BOT TOKEN: ").strip()
        chat_id_input = input("Inserisci Chat ID (singolo o separati da virgola per più persone): ").strip()

        if token and chat_id_input:
            cfg["bot_token"] = token
            cfg["chat_ids"] = parse_chat_ids(chat_id_input)
            save_config(cfg)
        else:
            print("[!] Configurazione annullata.")
            return

    bot_token = cfg["bot_token"]
    chat_ids = cfg["chat_ids"]
    interval = max(3, cfg.get("check_interval_seconds", 10))
    keywords = cfg.get("keywords", [])

    render_port = os.environ.get("PORT")
    if render_port:
        port_num = int(render_port)
        hc_thread = threading.Thread(target=start_health_check_server, args=(port_num,), daemon=True)
        hc_thread.start()

    test_res = send_tg_api("getMe", {}, bot_token)
    if not test_res.get("ok"):
        print(f"[!] Errore: Token Bot non valido ({test_res.get('error')}).")
        return

    bot_username = test_res.get("result", {}).get("username")
    print(f"[✓] Connesso con successo al Bot: @{bot_username}")
    print(f"[*] Destinatari configurati ({len(chat_ids)}): {', '.join(chat_ids)}")

    cmd_thread = threading.Thread(target=handle_commands, args=(bot_token, chat_ids), daemon=True)
    cmd_thread.start()

    try:
        monitor_loop(bot_token, chat_ids, interval, keywords)
    except KeyboardInterrupt:
        print("\n[*] Bot arrestato.")


if __name__ == "__main__":
    main()
