# 100 Colpi di Lima — Drop Monitor & Bot Telegram H24

Bot Telegram e suite di monitoraggio ad alta velocità per **100colpidilima.com** (Shopify).  
Permette di intercettare in tempo reale i nuovi rilasci (drop) e i restock, verificare le scorte esatte a magazzino e completare l'acquisto in un clic mantenendo il proprio account (punti fedeltà e indirizzi salvati).

**Zero dipendenze esterne:** scritto interamente con la libreria standard di Python 3.

---

## ✨ Funzionalità Principali

* **Notifiche Telegram H24 in Tempo Reale:** invia un avviso push con foto, prezzo, scorte iniziali e orario italiano (`Europe/Rome`) appena esce un nuovo prodotto o torna disponibile un articolo esaurito.
* **Checkout Diretto 1-Click (con Account):** i pulsanti sotto ogni messaggio (`Compra Subito` e `Aggiungi al Carrello`) usano l'endpoint `/cart/add` preservando la sessione loggata sul browser dello smartphone o del PC.
* **Verifica Scorte Reali:** stima automaticamente i pezzi effettivamente caricati a magazzino al momento del drop.
* **Comandi Interattivi in Chat:**
  * `/ultimi` — mostra gli ultimi 5 prodotti caricati sullo store.
  * `/cerca <nome>` — cerca prodotti nel catalogo direttamente da Telegram (es. `/cerca fiber`).
  * `/status` — verifica lo stato operativo del monitor.
* **Supporto Multi-Utente:** invia notifiche a più chat private contemporaneamente o a un gruppo Telegram.
* **Strumenti Locali Inclusi:** dashboard web compatta (`fast_hub.py`), monitor PC con allarme sonoro (`drop_monitor.py`) e ricerca da terminale (`search_products.py`).

---

## 🚀 Come Usarlo (Cloud H24 Gratis su Render.com)

Il bot è pronto per girare 24 ore su 24 a costo zero su **Render.com** (include un mini server HTTP di health-check integrato).

### 1. Crea il tuo Bot su Telegram
1. Scrivi a **`@BotFather`** su Telegram, invia `/newbot` e segui le istruzioni per ottenere il tuo **`BOT_TOKEN`**.
2. Apri la chat con il bot appena creato e premi **AVVIA** (`/start`).
3. Scrivi a **`@userinfobot`** per ottenere il tuo **`CHAT_ID`** numerico (puoi inserire più ID separati da virgola per notificare più persone).

### 2. Deploy su Render.com
1. Fai un **Fork** di questo repository (o carica i file in un tuo repo).
2. Su [Render.com](https://render.com/) crea un nuovo **Web Service** collegato al repository.
3. Imposta:
   * **Runtime:** `Python 3`
   * **Start Command:** `python telegram_bot.py`
   * **Instance Type:** `Free`
4. Nella scheda **Environment**, aggiungi le seguenti variabili:

| Key | Value |
|---|---|
| `BOT_TOKEN` | *Il token ottenuto da @BotFather* |
| `CHAT_ID` | *Il tuo Chat ID (o più ID separati da `,`)* |
| `TZ` | `Europe/Rome` |
| `CHECK_INTERVAL` | `10` |

5. *(Opzionale per mantenerlo sveglio H24)*: configura un monitor gratuito su [UptimeRobot](https://uptimerobot.com/) che faccia ping ogni 5 minuti all'URL assegnato da Render.

---

## 💻 Avvio in Locale (Windows / Mac / Linux)

Requisito unico: **Python 3**.

### Bot Telegram da PC
```bash
python telegram_bot.py
```
Al primo avvio ti chiederà Token e Chat ID e li salverà in `telegram_config.json` (ignorato da `.gitignore` per non esporre le chiavi).

### Dashboard Web Locale
Avvia il server locale ad alta densità (con ricerca istantanea e controllo scorte `Q.tà?`):
```bash
python fast_hub.py
```
*(Su Windows puoi usare direttamente `AVVIA_DASHBOARD.bat`, `AVVIA_TELEGRAM_BOT.bat` o `AVVIA_MONITOR_DROP.bat`).*

### Ricerca Veloce da Terminale (CLI)
```bash
# Ultimi 15 prodotti pubblicati
python search_products.py

# Cerca per nome con verifica scorte esatte
python search_products.py "fiber base" --stock
```

---

## 🔒 Sicurezza
Non caricare mai su GitHub il file `telegram_config.json` con il tuo token personale. Usa sempre le **Environment Variables** quando deployi su servizi cloud.
