# fenecy

My Python Telegram bot for practicing Aiogram.

It can:
- Square a number with `/square`
- Make text uppercase with `/upper`
- Reply with your name using `/name`
- Play a small luck game with `/luck` or `/удача`
- Save a name, login and test password with `/register`
- Find a saved user by login with `/find`

To run it:

1. Install the libraries: `pip install -r requirements.txt`
2. Create a `.env` file and add `TOKEN=your_bot_token`
3. Run `python step_aiogram_bot.py`

The bot uses SQLite to save users. Only use a made-up password for testing.
