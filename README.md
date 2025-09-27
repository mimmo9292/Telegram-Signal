# TradingView -> Telegram Webhook Bot (pronto per GitHub + Render)


Questa repository contiene un semplice *webhook* che riceve gli alert di TradingView e li inoltra su Telegram
(come messaggi contenenti Entry, Stop Loss e Take Profit). Non accede al tuo conto di trading: serve solo
come canale di notifica.

## Cosa include
- `bot.py`: applicazione Flask (endpoint `/webhook/<secret>` e `/health`)
- `requirements.txt`
- `Procfile` (per servizi che lo richiedono)

## Prima di iniziare
1. Crea un bot su Telegram con @BotFather -> ottieni `TELEGRAM_TOKEN`.
2. Avvia una chat con il tuo bot (invia `/start`) e recupera il `CHAT_ID`:
   - Metodo rapido: apri nel browser `https://api.telegram.org/bot<TELEGRAM_TOKEN>/getUpdates` e cerca il campo `chat.id`.
   - Oppure usa il bot `@userinfobot` per ottenere il tuo chat id.

## Configurazione (locale o su Render / Railway)
Imposta queste variabili d'ambiente:
- `TELEGRAM_TOKEN` = token fornito da BotFather
- `CHAT_ID` = tuo chat id (numerico)
- `WEBHOOK_SECRET` = una stringa segreta a tua scelta (es. `mysecret`) - sarà parte dell'URL

### Deploy su Render.com (esempio)
1. Crea un nuovo repo GitHub e carica questi file.
2. Su Render: `New` -> `Web Service` -> collega GitHub -> scegli il repo e branch `main`.
3. Build command: lascia vuoto (Render usa pip install automaticamente) oppure `pip install -r requirements.txt`.
4. Start command: `gunicorn bot:app`
5. Nella sezione **Environment** di Render, aggiungi le variabili `TELEGRAM_TOKEN`, `CHAT_ID`, `WEBHOOK_SECRET`.
6. Deploy: Render ti darà un URL tipo `https://tuobot.onrender.com`.

## URL Webhook da inserire in TradingView
L'endpoint è:
`https://TUO_SERVICE.onrender.com/webhook/<WEBHOOK_SECRET>`

## Esempi di payload da mettere come "Message" in TradingView

### Opzione A - invii entry + percentuali (consigliata)
Copia esattamente questo nel campo "Message" dell'alert in TradingView:

```json
{"direction":"LONG","entry":{{close}},"sl_pct":0.02,"tp_pct":0.03,"symbol":"{{ticker}}"}
```

Per SHORT cambia `"direction":"SHORT"`.

### Opzione B - invii entry, sl e tp *già calcolati*
```json
{"direction":"LONG","entry":{{close}},"sl":{{close}}*0.98,"tp":{{close}}*1.03}
```
> Nota: se metti espressioni come `{{close}}*0.98`, TradingView non le calcola sempre; è più sicuro passare solo `entry` e le percentuali.

## Test locale via curl
```bash
curl -X POST https://TUO_SERVICE.onrender.com/webhook/mysecret -H "Content-Type: application/json" \
  -d '{"direction":"LONG","entry":30000,"sl_pct":0.02,"tp_pct":0.04,"symbol":"BTC/USDT"}'
```

## Note di sicurezza
- Usa `WEBHOOK_SECRET` per evitare chiamate non autorizzate.
- Non inserire token nel codice pubblico: usa variabili d'ambiente in Render/GitHub secrets.

## Domande / Estensioni possibili
- Backup su file dei segnali
- Formattazione Markdown avanzata
- Verifica HMAC (se desideri più sicurezza)

Buon deploy! Se vuoi, passo dopo passo ti guido nella creazione del repo GitHub e nel deploy su Render.
