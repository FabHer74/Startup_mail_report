# Startup News Monitor

Reads startup names from a local financial operations CSV file, searches in
English and French through DDGS's DuckDuckGo news backend, and uses LangChain's
Mistral integration to summarize the results. Startups without dated search
results in the configured calendar-date period are omitted. Each startup has
at most ten dated news points, with source links.

## Setup

1. Install Python 3.10 or newer.
2. Create and activate a virtual environment.
3. Install the dependencies:

   ```sh
   python -m pip install -r requirements.txt
   ```

4. Put `fabien_hernandez_export_des_operations_financieres.csv` next to
   `main.py`. The file must be semicolon-separated and include a `Startup`
   column. Set `search_period_days` in `config.json` to the number of calendar
   days to search (allowed: 1-365).
5. Run the application as a systemd service and provide the Mistral API key
   through a systemd credential named `mistral_api_key`. See the systemd
   credential setup below.

Execution progress and errors are recorded in `logs/application.log`.
Successfully emailed reports, including their contents, are recorded in
`logs/email_results.log`. Both logs rotate automatically; the `logs/` directory
is excluded from version control.

## Email delivery

To email the report through your Laposte.net account, set `sender_address` and
`recipient_address` in the `email` section of `config.json`. Set
`SMTP_USERNAME` in the systemd service environment; the SMTP password is read
from a systemd credential named `smtp_password`. The SMTP username may differ
from the configured sender address.

The application sends mail only when `email.recipient_address` is set. It uses
`smtp.laposte.net` on port `587` with STARTTLS and SMTP authentication.
`SMTP_USERNAME` is used for authentication and may differ from the sender
address in `config.json`. The password is not stored in configuration or an
environment variable. If email credentials are missing or delivery fails,
the report is still printed and the error is reported.
See [Laposte.net's mail client setup guide](https://aide.laposte.net/kb/guide/fr/comment-parametrer-un-logiciel-de-messagerie-pour-envoyer-et-recevoir-mes-courriers-electroniques-hezo9Creu6).

### systemd credentials

Add these directives to the service unit or a service drop-in. Replace the
encrypted credential paths with the paths used on your system:

```ini
[Service]
LoadCredentialEncrypted=mistral_api_key:/etc/credstore.encrypted/startup-news-mistral-api-key
LoadCredentialEncrypted=smtp_password:/etc/credstore.encrypted/startup-news-smtp-password
Environment=SMTP_USERNAME=your-smtp-login
```

systemd exposes the credentials to the service as read-only files in its
private credentials directory, pointed to by `CREDENTIALS_DIRECTORY`. The
application reads the files named `mistral_api_key` and `smtp_password`
directly; it does not put either secret in the process environment or logs.
The Mistral credential is required for every run. The SMTP credential is
required only when `email.recipient_address` is configured. `LoadCredentialEncrypted`
requires a systemd version that supports encrypted credentials.

Set `MISTRAL_MODEL` to choose another model supported by Mistral (default:
`mistral-medium-latest`). DDGS's news backend requires no additional API key.
Each language search has a 30-second timeout and is retried once after a short
delay. A connection reset is retried once after 30 seconds; if it persists, no
further DDG requests are sent for that startup.

Startup names are read from the `Startup` column; empty values are ignored and
duplicates are removed. Startup names are used in English and French DDG news
searches and sent to Mistral along with fresh public search snippets. Other
transaction details, such as amounts, are not read or sent.

Only search results dated within the configured period are sent to Mistral.
Their calendar dates are preserved as reported by the search engine, avoiding
date shifts caused by timezone conversion. Summaries are retained only when
their URLs match those search results. Older, undated, or uncited content is
discarded rather than used to fill the report. CSV parsing and name normalization
are handled in `startup_csv.py`.
The Mistral chat API is accessed through LangChain's
[`ChatMistralAI`](https://docs.langchain.com/oss/python/integrations/chat/mistralai)
integration; DDGS uses the DuckDuckGo news backend.
