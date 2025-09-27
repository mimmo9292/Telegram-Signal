# Minimal webhook -> Telegram forwarder for TradingView alerts
# Uso: impostare TELEGRAM_TOKEN, CHAT_ID e WEBHOOK_SECRET come variabili d'ambiente
import os
import re
import json
import logging
from flask import Flask, request, jsonify
import requests

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("tv_telegram_bot")

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "REPLACE_WITH_YOUR_TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID", "REPLACE_WITH_YOUR_CHAT_ID")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "mysecret")  # es: setta 'mysecret' e userai /webhook/mysecret

app = Flask(__name__)

def try_float(x):
    try:
        return float(x)
    except Exception:
        # estrai primo numero trovato nella stringa
        m = re.search(r"-?\d+\.?\d*(e-?\d+)?", str(x))
        if m:
            try:
                return float(m.group(0))
            except:
                return None
        return None

def pretty_price(p):
    # arrotonda dinamicamente: se <1 allora 6-8 decimali, altrimenti 2
    try:
        p = float(p)
    except:
        return str(p)
    if p == 0:
        return "0"
    if p < 1:
        return f"{p:.8f}".rstrip('0').rstrip('.')
    elif p < 10:
        return f"{p:.4f}".rstrip('0').rstrip('.')
    else:
        return f"{p:.2f}"

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status":"ok"})

@app.route('/webhook/<secret>', methods=['POST'])
def webhook(secret):
    if secret != WEBHOOK_SECRET:
        log.warning("Secret mismatch: %s", secret)
        return "unauthorized", 401

    data = None
    if request.is_json:
        data = request.get_json()
    else:
        # prova a leggere testo grezzo e parsarlo come JSON se possibile
        text = request.get_data(as_text=True)
        try:
            data = json.loads(text)
        except Exception:
            # fallback: mette tutto in campo 'text'
            data = {"text": text}

    log.info("Payload ricevuto: %s", data)

    # Campi supportati (preferenze):
    # direction (LONG/SHORT), entry (numero), sl (numero), tp (numero)
    # oppure sl_pct e tp_pct (es. 0.02 per 2%)
    direction = str(data.get('direction') or data.get('side') or data.get('action') or '').upper()
    if direction not in ('LONG', 'SHORT'):
        # prova a estrarre da testo
        txt = str(data.get('text','')).upper()
        if 'LONG' in txt:
            direction = 'LONG'
        elif 'SHORT' in txt:
            direction = 'SHORT'

    entry = try_float(data.get('entry') or data.get('price') or data.get('close'))
    sl = try_float(data.get('sl') or data.get('stop'))
    tp = try_float(data.get('tp') or data.get('take_profit') or data.get('target'))
    sl_pct = try_float(data.get('sl_pct') or data.get('stop_pct'))
    tp_pct = try_float(data.get('tp_pct') or data.get('target_pct'))

    # se entry non è presente, prova a cercare un numero nel campo 'text'
    if entry is None:
        entry = try_float(data.get('text') or '')

    # valori di default se non forniti
    DEFAULT_SL_PCT = 0.02  # 2%
    DEFAULT_TP_PCT = 0.03  # 3%

    if entry is None:
        return jsonify({"error":"entry price non trovato nel payload"}), 400

    # calcola sl/tp se non presenti esplicitamente
    if sl is None or tp is None:
        # se sono passate percentuali usa quelle, altrimenti usa default
        if sl_pct is None:
            sl_pct = DEFAULT_SL_PCT
        if tp_pct is None:
            tp_pct = DEFAULT_TP_PCT

        if direction == 'LONG':
            sl = entry * (1 - float(sl_pct))
            tp = entry * (1 + float(tp_pct))
        elif direction == 'SHORT':
            sl = entry * (1 + float(sl_pct))
            tp = entry * (1 - float(tp_pct))
        else:
            # se non conosciamo la direzione, applichiamo LONG per default
            sl = entry * (1 - float(sl_pct))
            tp = entry * (1 + float(tp_pct))

    # formatta il messaggio
    symbol = data.get('symbol') or data.get('ticker') or ''
    msg_lines = ["📊 *Segnale Trading*"]
    if symbol:
        msg_lines.append(f"Simbolo: {symbol}")
    if direction:
        msg_lines.append(f"Direzione: {direction}")
    msg_lines.append(f"Entry: {pretty_price(entry)}")
    msg_lines.append(f"Stop Loss: {pretty_price(sl)}")
    msg_lines.append(f"Take Profit: {pretty_price(tp)}")
    # aggiungi dati grezzi opzionali
    if data.get('comment'):
        msg_lines.append(f"Note: {data.get('comment')}")

    message = "\n".join(msg_lines)

    # invia su Telegram
    if TELEGRAM_TOKEN.startswith('REPLACE') or CHAT_ID.startswith('REPLACE'):
        log.info("TELEGRAM_TOKEN o CHAT_ID non impostati -- stampa il messaggio invece di inviarlo.")
        log.info("Messaggio:\n%s", message)
        return jsonify({"status":"test","message":message}), 200

    send_url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": message}
    try:
        r = requests.post(send_url, data=payload, timeout=10)
        r.raise_for_status()
    except Exception as e:
        log.exception("Errore invio Telegram: %s", e)
        return jsonify({"error":"invio telegram fallito","detail":str(e)}), 500

    return jsonify({"status":"ok"}), 200

if __name__ == '__main__':
    # per esecuzione locale
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
