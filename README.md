# 100 Colpi di Lima - Drop Monitor & Bot Telegram

Monitor per controllare in tempo reale nuovi prodotti e restock su `100colpidilima.com`, con notifiche su Telegram e link diretti al carrello/checkout mantenendo attivo il proprio account (punti e indirizzi salvati).

Non usa librerie esterne, basta Python 3.

## Cosa fa

- Controlla periodicamente il catalogo tramite le API JSON di Shopify e manda un messaggio Telegram quando esce un prodotto nuovo o torna disponibile un articolo esaurito.
- Stima la quantità disponibile in magazzino al momento del rilevamento.
- Include i link diretti per aggiungere il prodotto al carrello o andare subito al checkout con la sessione già loggata nel browser.
- Risponde in chat ai comandi `/ultimi`, `/cerca <nome>` e `/status`.
- Supporta più destinatari (chat private o gruppi).

Nel repository ci sono anche gli script per usarlo in locale da PC:
- `fast_hub.py`: piccola web app locale con tabella prodotti, ricerca e controllo quantità.
- `drop_monitor.py`: script da terminale con avviso sonoro e apertura automatica del browser.
- `search_products.py`: ricerca veloce da riga di comando (con `--stock` per vedere i pezzi).

## Setup su Render (H24)

1. Crea un bot con `@BotFather` su Telegram (`/newbot`), copia il token e premi Avvia nella chat del bot.
2. Recupera il tuo Chat ID con `@userinfobot`.
3. Collega questo repository (o un tuo fork) su Render come **Web Service** Python 3.
4. Imposta come Start Command:
   ```
   python telegram_bot.py
   ```
5. Nelle Environment Variables di Render aggiungi:
   - `BOT_TOKEN`: il token di BotFather
   - `CHAT_ID`: il tuo ID (o più ID separati da virgola, es. `123456,789012`)
   - `TZ`: `Europe/Rome`
   - `CHECK_INTERVAL`: `10` (opzionale, secondi tra un controllo e l'altro)

Il file `telegram_bot.py` apre automaticamente una porta HTTP per l'health-check di Render. Se usi il piano gratuito, puoi usare un servizio come UptimeRobot per fare un ping ogni 5 minuti sull'URL di Render ed evitare che vada in standby.

## Uso in locale

Assicurati di avere Python 3 installato.

Per il bot Telegram:
```bash
python telegram_bot.py
```
Al primo avvio ti chiede token e chat ID e li salva in `telegram_config.json` (già escluso dal `.gitignore`).

Per l'interfaccia web locale:
```bash
python fast_hub.py
```

Per cercare da terminale:
```bash
python search_products.py "nome prodotto"
python search_products.py "nome prodotto" --stock
```

Su Windows puoi avviare gli script direttamente con i file `.bat` inclusi nella cartella.
