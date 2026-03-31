# Contributing

Thanks for your interest in improving `telegram-wordcloud-cli`.

## Development Setup

```bash
git clone https://github.com/brzvsk/telegram-wordcloud-cli.git
cd telegram-wordcloud-cli
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Before Opening a PR

- Run the test suite with `pytest`
- Run type checks with `mypy telegram_wordcloud_cli/`
- Format code with `black telegram_wordcloud_cli/ main.py`
- Sort imports with `isort telegram_wordcloud_cli/ main.py`

## Pull Requests

- Keep changes focused and well described
- Update documentation when behavior or CLI usage changes
- Include examples or reproduction steps for bug fixes when possible
