# Jawbber

Describe the job you want. Claude finds companies that fit and the people to contact there, and
Jawbber emails them your resume from your own Gmail.

It runs on your computer, with your own Claude and Gmail accounts.

![The Jawbber dashboard](docs/dashboard.png)

## What it does

1. **Finds companies.** Claude searches the web for companies that match your description and your
   resume, with current openings first. Choose which cities to search: Ahmedabad, Bengaluru, Chennai,
   Delhi NCR, Hyderabad, Kolkata, Mumbai and Pune for now.
2. **Finds people.** For the companies you keep, Claude looks up founders, executives, recruiters
   and any published address for applications.
3. **Emails them.** You review every email before it goes out. Most people's addresses aren't
   public, so Jawbber tries the likeliest one. If it bounces, it tries the next.
4. **Follows the results.** The dashboard shows what was delivered, what bounced and who replied.

Know a recruiter's name but not their address? Enter the name and company on the **Recruiters** tab.

## Get started

You need [Python 3.11 or later](https://www.python.org/downloads/) and a Gmail account.

```sh
git clone https://github.com/GITHUB_USERNAME/jawbber.git
cd jawbber
pip install .
jawbber
```

The dashboard opens in your browser. On the **Settings** tab:

1. **Connect Claude.** Sign in with the [Claude CLI](https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart)
   by running `ant auth login`, or paste an API key from the
   [Claude Console](https://platform.claude.com/keys/api-keys). A Console account is separate from a
   claude.ai subscription, and it's billed for what you use. The dashboard shows an estimate of the
   cost so far.
2. **Connect Gmail.** Turn on 2-Step Verification, create an
   [app password](https://myaccount.google.com/apppasswords), and paste it in.
3. **Add your resume** as a PDF, and fill in your name and the role you want.
4. **Add your current employer's domain** to *Never contact*, if you don't want them to hear from you.

Then describe the job on the **Companies** tab. Before your first batch, use **Send me samples** to
see the emails in your own inbox, and edit the wording on the **Templates** tab.

## Your data

Everything stays in a private folder on your computer, and your API key and app password are stored
in your system's keychain. Jawbber has no server of its own. It talks to:

- **Claude**, which receives your job description, your resume and the companies being researched.
- **Gmail**, to send your emails and to look for bounces and replies.
- **DNS**, to check that a company's domain can receive email.

The dashboard only answers the computer it runs on. To keep the data somewhere else, set
`JAWBBER_HOME` to a folder. On a computer without a keychain, set `ANTHROPIC_API_KEY` and
`JAWBBER_GMAIL_APP_PASSWORD` instead.

## Use it considerately

Jawbber is for applying to jobs you want, not for bulk email. It sends slowly, up to a daily limit,
writes to each person once, and stops emailing a company as soon as someone there replies. Claude can
get things wrong and guessed addresses can bounce, so read the batch before you send it. Too many
bounces can also get a Gmail account restricted, so start small. You're responsible for what you send
and for following the rules on unsolicited email where you live.

## Development

```sh
python -m pip install --upgrade pip
pip install --editable . --group dev
pytest && mypy && ruff check .
```

The dashboard is a React app in `web/`. Its build output is committed to `src/jawbber/static`, so
that people who install Jawbber don't need Node. To change it, run `jawbber --no-browser` in one
terminal and this in another:

```sh
cd web
npm install
npm run dev      # Live preview
npm run build    # Update src/jawbber/static
```

To search in more cities, add them to `City` in `models.py`. The dashboard picks them up from there.

| Module | What it does |
| --- | --- |
| `scout.py` | Asks Claude to find companies, people and email domains |
| `addresses.py` | Works out the likely addresses for a name |
| `outreach.py` | Decides who to email next, sends, and learns from bounces |
| `gmail.py` | Sends email, and reads bounces and replies |
| `store.py`, `workspace.py` | Keep the data, settings and secrets |
| `jobs.py` | Runs long tasks in the background |
| `api.py`, `dashboard.py` | Serve the dashboard |

## License

[MIT](LICENSE)
