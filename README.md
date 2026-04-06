# my-tools

A collection of personal CLI tools.

## notebooklm

A CLI tool to list your Google NotebookLM notebooks using browser automation (Playwright).

### Setup

```bash
cd notebooklm
pip install -r requirements.txt
playwright install chromium
```

### Usage

```bash
# First, log in (opens a browser window)
python cli.py login

# List your notebooks
python cli.py list

# Output as JSON
python cli.py list --json-output

# Run with visible browser (useful for debugging)
python cli.py --no-headless list
```

You can also install it as a CLI tool:

```bash
pip install -e .
notebooklm login
notebooklm list
```