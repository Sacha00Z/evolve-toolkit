# Evolve Toolkit Ticket Cleaner

Command-line utility to delete Inspire Evolve Front Office tickets.

Tickets from the last month are always kept. Only tickets whose `created`
timestamp is earlier than the same time on the same day last month are deleted
(capped to the last day of that month, e.g. 31 March keeps tickets since
28/29 February). The list request filters with `created=lt:<cutoff>`, and
each returned ticket is re-checked locally: tickets with a missing or
unreadable `created` value are kept.

## Install

```bash
cd "evolve-toolkit"
python3 -m pip install -r requirements.txt
```

## Configuration

Copy `config.example.yml` to `config.yml` and update the values:

```yaml
environment:
  apiKey: "YOUR_API_KEY_HERE"
  cloudUrl: "https://your-cloud-url"
```

- `apiKey` is your API bearer token.
- `cloudUrl` is the base URL for the Evolve Front Office API.
- Ticket selection is controlled with command-line options only.

## Usage

Delete tickets for a specific user:

```bash
python3 ticket_cleaner.py --user username@quadient.com
```

Delete tickets for all users:

```bash
python3 ticket_cleaner.py --all
```

Dry run without deleting anything:

```bash
python3 ticket_cleaner.py --user username@quadient.com --dry-run
```

Skip confirmation prompts:

```bash
python3 ticket_cleaner.py --all --yes
```
