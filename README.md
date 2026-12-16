# Jawbber

[![CI](https://github.com/Heerie/Jawbber/actions/workflows/ci.yml/badge.svg)](https://github.com/Heerie/Jawbber/actions/workflows/ci.yml)

Use an alternative email because a high email bounce rate could possibly lead to gmail account deactivation.

Cold email companies for a job, from your own computer.

You upload your resume. Claude finds companies that fit you, and who to write to there. You write
the email. Jawbber sends it from your Gmail.

![Jawbber](docs/home.png)

## What you need

- [Python](https://www.python.org/downloads/) 3.11 or newer
- [Claude Code](https://code.claude.com/docs/en/setup) and a paid Claude plan
- Gmail
- Your resume as a PDF

## Set it up

Windows:

```powershell
git clone https://github.com/Heerie/Jawbber.git
cd Jawbber
python -m venv .venv
.venv\Scripts\pip install .
claude auth login
.venv\Scripts\jawbber
```

Mac or Linux:

```sh
git clone https://github.com/Heerie/Jawbber.git
cd Jawbber
python3 -m venv .venv
.venv/bin/pip install .
claude auth login
.venv/bin/jawbber
```

It opens in your browser. Keep the terminal open while you use it. Next time, you only need the last
line.

## Use it

1. Upload your resume. Claude reads it and fills in roles for you.
2. Pick your cities and press **Find openings**. It only covers big Indian cities for now.
3. Write your emails in **Templates**. They start empty so they sound like you.
4. Open **Settings**. Add your name, and connect Gmail with an
   [app password](https://myaccount.google.com/apppasswords). Add any company you never want to
   email, like the one you work at.
5. Press **Review and send**. Try **Send me samples** first.

You can send right away or pick the hours. Weekday mornings work best, and the app shows you why.

![Pick when to send](docs/schedule.png)

## Good to know

- Most work emails are guesses. If one bounces, Jawbber tries the next one.
- It waits 45 to 120 seconds between emails, like a person would.
- You choose how many go out in a day. Start small, or Gmail may block you.
- When someone replies, it stops emailing that company.
- Your data stays on your computer. Claude sees your resume, and Gmail sends your emails.

## If something goes wrong

- **Gmail won't connect:** use an app password, not your normal one.
- **Claude won't connect:** run `claude auth login` again.
- **The port is taken:** add `--port 8770` to the last line.

## Change the code

```sh
pip install -e . --group dev
pytest
```

The web page is in `web/`. After you change it, run `npm install` and `npm run build` there.

## License

[MIT](LICENSE). Jawbber uses Claude Code, but Anthropic didn't make it.

Idea inspired by @aditdesai
