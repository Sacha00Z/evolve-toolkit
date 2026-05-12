# Evolve Toolkit Ticket Cleaner

Command-line utility to delete Inspire Evolve Front Office tickets.

## Install

```bash
cd "/Users/sacha/Library/CloudStorage/OneDrive-Quadient/Documents/5 Demos/QuadientTools/evolve-toolkit"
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
python3 ticket_cleaner.py --user s.trube@quadient.com
```

Delete tickets for all users:

```bash
python3 ticket_cleaner.py --all
```

Dry run without deleting anything:

```bash
python3 ticket_cleaner.py --user s.trube@quadient.com --dry-run
```

Skip confirmation prompts:

```bash
python3 ticket_cleaner.py --all --yes
```
