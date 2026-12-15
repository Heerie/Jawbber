# Jawbber

Describe the job you want. Claude finds companies that fit and the people to contact there, and
Jawbber emails them your resume from your own Gmail.

It's a standalone app that runs on your computer, with your own Claude plan and Gmail account. There's
no shared server, and nobody else sees your data.

![The Jawbber dashboard](docs/dashboard.png)

## What it does

1. **Reads your resume.** Claude works out your skills, the domains you've worked in, your level, and
   the industries where your background is valued, and suggests roles. You can correct what it got
   wrong.
2. **Finds every company that fits.** Tell it the roles you want and the cities: Ahmedabad,
   Bengaluru, Chennai, Delhi NCR, Hyderabad, Kolkata, Mumbai or Pune, for now. Claude searches the
   web until it runs out of good matches, up to a limit you choose. Companies with openings for your
   roles come first, then those whose work fits your background.
3. **Finds people.** For the companies you keep, Claude looks up founders, executives, recruiters
   and any published address for applications.
4. **Emails them.** You review every email before it goes out. Each email names the role that
   company fits. Most people's addresses aren't
   public, so Jawbber tries the likeliest one. If it bounces, it tries the next.
5. **Follows the results.** The dashboard shows what was delivered, what bounced and who replied.

Know a recruiter's name but not their address? Enter the name and company on the **Recruiters** tab.

## Get started

You need:

- [Python 3.11 or later](https://www.python.org/downloads/)
- [Claude Code](https://code.claude.com/docs/en/setup), signed in with a paid Claude plan or a
  Claude Console account
- A Gmail account

Fork this repository, then:

```sh
git clone https://github.com/GITHUB_USERNAME/jawbber.git
cd jawbber
pip install .
claude auth login    # If you aren't signed in to Claude Code yet
jawbber
```

The dashboard opens in your browser. On the **Settings** tab:

1. **Check that Claude is connected.** It shows the account and plan that Claude Code is signed in to.
2. **Connect Gmail.** Turn on 2-Step Verification, create an
   [app password](https://myaccount.google.com/apppasswords), and paste it in.
3. **Add your resume** as a PDF, and fill in your name.
4. **Add your current employer's domain** to *Never contact*, if you don't want them to hear from you.

Then check how Claude read your resume on the **Companies** tab, and choose your roles and cities. Before your first batch, use **Send me samples** to
see the emails in your own inbox, and edit the wording on the **Templates** tab.

## How it uses Claude

Jawbber runs the Claude Code on your computer in the background. You sign in to Claude Code yourself,
so Jawbber never asks for, sees or stores your Claude login. Searches count towards your plan's usage
limits, so start with five companies. If you reach a limit, everything found so far is kept.

To use less of your plan, Claude reads your resume once and keeps a short summary, which you can
edit. Each search is one
conversation, so Claude remembers what it has already looked at. The next search starts with brief
notes on what worked before and the companies you turned down.

Claude can only search and read web pages while it looks for companies and people. It can't send email.

## Your data

Everything stays in a private folder on your computer, outside this repository, and your Gmail app
password is stored in your system's keychain. Jawbber talks to:

- **Claude**, which receives your resume, your job description and the companies being researched.
- **Gmail**, to send your emails and to look for bounces and replies.
- **DNS**, to check that a company's domain can receive email.

Claude Code also keeps its own history of these conversations on your computer, as it does for
everything you use it for.

The dashboard only answers the computer it runs on. To keep the data somewhere else, set
`JAWBBER_HOME` to a folder. On a computer without a keychain, set `JAWBBER_GMAIL_APP_PASSWORD`.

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
| `claude.py` | Runs Claude Code in the background |
| `addresses.py` | Works out the likely addresses for a name |
| `outreach.py` | Decides who to email next, sends, and learns from bounces |
| `gmail.py` | Sends email, and reads bounces and replies |
| `store.py`, `workspace.py` | Keep the data, settings and secrets |
| `jobs.py` | Runs long tasks in the background |
| `api.py`, `dashboard.py` | Serve the dashboard |

## License

[MIT](LICENSE). Jawbber runs Claude Code, but it isn't made or endorsed by Anthropic.
