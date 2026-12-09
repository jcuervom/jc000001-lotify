# Lotify

Independent Python utility that monitors publicly listed TIE (Foreigner Identity Card) batch numbers in Murcia, Spain, and sends notifications to a configured Telegram chat. It is intended to reduce repetitive manual checks of batch information. It does not book appointments, access private government data, or claim affiliation with public authorities.

## Features

- Select a police station and target batch number via environment variables.
- Periodic updates and a goal notification when the published batch reaches the configured target.
- Optional repeat alerts, disabled by default to avoid unnecessary messages.
- Configurable, conservative polling; HTTP timeouts and retry delays.
- Offline unit tests, GitHub Actions configuration and Docker support.

## Quick start

Requires Python 3.10+ (3.12 recommended) and a Telegram bot created with BotFather. Start a conversation with your bot and configure the intended chat ID.

```bash
git clone https://github.com/jcuervom/jc000001-lotify.git
cd jc000001-lotify
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` with your own settings, then run `python bot.py`.

| Variable | Description | Default |
| --- | --- | --- |
| `TARGET_LOT` | Positive target batch number | required |
| `TARGET_COMISARIA` | Station name as published by the source | required |
| `TELEGRAM_BOT_TOKEN` | BotFather token (keep private) | required |
| `TELEGRAM_CHAT_ID` | Destination chat | required |
| `POLL_SECONDS` | Normal polling interval | 28800 (8 hours) |
| `GOAL_POLL_SECONDS` | Polling interval after target reached | 300 |
| `RETRY_SECONDS` | Delay after an HTTP or notification failure | 600 |
| `GOAL_REPEAT_SECONDS` | Minimum time between repeated goal alerts; 0 disables repeats | 0 |

Polling and retry intervals must be at least 60 seconds. Reminders are evaluated at polling time. Alert state is in memory and resets if the process restarts. No Telegram acknowledgement handler is implemented. Keep `.env` private and never commit real credentials.

## Docker

```bash
docker build -t lotify .
docker run --rm --env-file .env lotify
```

The existing Heroku `Procfile` defines a worker process. Set environment variables in the deployment platform instead of uploading `.env`; verify supported Python runtimes before deployment.

## Development and testing

```bash
python -m unittest discover -s tests -v
```

Tests use synthetic HTML and mocked HTTP requests; they do not contact Telegram or the source site. The parser supports the original text layout and simple table rows; changes in the real source layout may require updates. Ambiguous results are not reported as confirmed batches.

## Reach and responsible use

Lotify addresses a practical information-access problem for people following published TIE batch updates. Its parsing, scheduling and notification code can be adapted for other legitimate public-information monitoring applications. No verified usage or adoption statistics are claimed.

Source: [Extranjería Murcia — lotes recibidos](https://www.extranjeriamurcia.com/lotes-recibidos). Respect the source website's terms and access policies, keep request frequency low, and verify administrative information directly with the relevant authorities. This tool is not an official service and is not a substitute for official notices.

## Español

Lotify permite consultar periódicamente los lotes de TIE publicados para una comisaría de Murcia y enviar avisos por Telegram cuando se alcanza el objetivo. Configura tus variables en `.env`; ejecuta `python bot.py` y consulta siempre la información oficial antes de tomar decisiones administrativas. Los avisos repetidos de objetivo están desactivados por defecto y pueden configurarse con `GOAL_REPEAT_SECONDS`.

Contribuciones: [CONTRIBUTING.md](CONTRIBUTING.md). Seguridad: [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE).
