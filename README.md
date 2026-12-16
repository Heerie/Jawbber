# Jawbber

[![CI](https://github.com/heerie/Jawbber/actions/workflows/ci.yml/badge.svg)](https://github.com/heerie/Jawbber/actions/workflows/ci.yml)

Use an alternative email because a high email bounce rate could possibly lead to gmail account deactivation.

Upload your resume. Claude finds the companies that fit you and the people to contact there, and
Jawbber emails them your resume from your own Gmail, in your own words.

Jawbber is a standalone app that runs on your computer, with your own Claude plan and your own Gmail
account. There's no shared server, and nobody else sees your data.

![Jawbber's home page: the resume as Claude read it, roles and cities, and the companies found](docs/home.png)

## Contents

- [What it does](#what-it-does)
- [How it works](#how-it-works)
- [What you need](#what-you-need)
- [Install](#install)
- [Set up](#set-up)
- [Use it](#use-it)
- [How Jawbber works out email addresses](#how-jawbber-works-out-email-addresses)
- [Limits that protect your Gmail](#limits-that-protect-your-gmail)
- [Your data](#your-data)
- [Troubleshooting](#troubleshooting)
- [Questions](#questions)
- [Use it considerately](#use-it-considerately)
- [Development](#development)
- [License](#license)

## What it does

- **Reads your resume.** Claude works out your skills, the domains you've worked in, your level, and
  the industries where your background is valued. Then it fills in the roles that fit you.
- **Finds the openings.** In the Indian metro cities you choose, Claude searches the web for every
  company that fits: first those with a current opening for your roles, then those whose work fits
  your background even if nothing is listed.
- **Finds the people.** At each company, Claude looks up the founders, executives and recruiters,
  and any address the company publishes for applications.
- **Emails them, in your words.** You write your emails once. Jawbber fills in each person's name,
  company and role, attaches your resume, and sends them from your Gmail, slowly, like a person would.
- **Sends at the right time.** Send right away, or only in hours you choose on weekdays. Jawbber
  suggests mornings, and shows the research behind it.
- **Follows up on what happened.** It checks for bounces as soon as a batch ends, tries the next
  likely address when one bounces, and stops emailing a company once someone there replies.

## How it works

```mermaid
flowchart LR
    resume[Your resume] --> read[Claude reads it]
    read --> roles[Roles and cities]
    roles --> search[Claude searches the web]
    search --> companies[Companies and people]
    companies --> review[You review the emails]
    templates[Emails you wrote] --> review
    review --> send[Sent from your Gmail]
    send --> bounce{Bounced?}
    bounce -- yes --> next[Next likely address] --> send
    bounce -- no --> replies[Replies in your inbox]
```

Jawbber runs [Claude Code](https://code.claude.com/docs/en/overview) on your computer in the
background, so it works with whatever Claude plan you're signed in to there. You sign in to Claude
Code yourself: Jawbber never asks for, sees or stores your Claude login.

## What you need

- **Python 3.11 or later.** [Download it](https://www.python.org/downloads/). On Windows, tick *Add
  python.exe to PATH* when you install it.
- **Claude Code**, signed in with a paid Claude plan (Pro, Max, Team or Enterprise) or a Claude
  Console account. [Install it](https://code.claude.com/docs/en/setup).
- **A Gmail account** with 2-Step Verification turned on, so that you can create an app password.
- **Your resume as a PDF.**

Jawbber runs on Windows, macOS and Linux.

## Install

Open a terminal: PowerShell on Windows, Terminal on macOS or Linux.

**1. Get the code:**

```sh
git clone https://github.com/heerie/Jawbber.git
cd Jawbber
```

If you want to change Jawbber, [fork it](https://github.com/heerie/Jawbber/fork) first and clone
your fork instead.

**2. Install Jawbber** in a virtual environment, which keeps it apart from other Python software:

```powershell
# Windows
python -m venv .venv
.venv\Scripts\activate
pip install .
```

```sh
# macOS and Linux
python3 -m venv .venv
source .venv/bin/activate
pip install .
```

**3. Sign in to Claude Code**, if you haven't already. A browser window opens for you to sign in:

```sh
claude auth login
```

**4. Start Jawbber:**

```sh
jawbber
```

Jawbber opens in your browser at http://127.0.0.1:8765. Keep the terminal open while you use it.
To stop Jawbber, press Ctrl+C in the terminal.

Next time, open a terminal in the `Jawbber` folder and run `.venv\Scripts\jawbber` on Windows, or
`.venv/bin/jawbber` on macOS and Linux.

| Option | What it does |
| --- | --- |
| `jawbber --port 8770` | Use another port, if 8765 is taken |
| `jawbber --no-browser` | Start without opening a browser tab |

## Set up

The first time you open Jawbber, a banner lists what's left to set up. It takes about five minutes.

### Connect Claude

Open **Settings** with the gear icon at the top right. If Claude Code is signed in, the Claude card
shows your account and plan. If not, run `claude auth login` in a terminal, come back, and press
**Check again**.

You can also choose the model Claude uses. *Your plan's default* suits most people. Opus is the most
thorough, while Sonnet and Haiku use less of your plan.

### Connect Gmail

Jawbber sends through Gmail with an *app password*, a separate password that works only for apps
like this one:

1. Turn on [2-Step Verification](https://myaccount.google.com/signinoptions/twosv) for your Google
   account, if it isn't already.
2. Create an [app password](https://myaccount.google.com/apppasswords). Name it Jawbber.
3. In Jawbber's **Settings**, enter your Gmail address and the 16-letter app password, then press
   **Connect**. Jawbber signs in to check it before saving it.

Your app password is stored in your computer's keychain. To revoke it, delete it on the same Google
page.

### Fill in your settings

![Settings: Claude, Gmail, sending limits and your details](docs/settings.png)

- **Emails per day.** From 1 to 100. Start with about 20: Gmail can restrict an account that suddenly
  sends a lot.
- **Never contact.** Domains Jawbber must never email, such as your current employer's. Type each one
  and press Enter. Jawbber also leaves out their subdomains.
- **You.** Your name, and optionally your phone number and LinkedIn or website, for your emails'
  signature.

Changes save from the bar at the bottom of the page.

### Write your emails

Open the **Templates** tab. Jawbber doesn't write emails for you: an email that sounds like a person
gets more replies, so you write them yourself. Nothing is sent to a kind of recipient until you have
written their email.

![Templates: write each email once, with placeholders for the parts that change](docs/templates.png)

There are three emails, because you'd write differently to each:

- **Founders and leaders**, such as a CEO or CTO.
- **Hiring teams**: HR, recruiters, and shared addresses such as careers@.
- **Recruiters** you add yourself by name.

Parts in braces are filled in for each email. Click one under the email to insert it at the cursor.

| Placeholder | Becomes |
| --- | --- |
| `{first_name}` | The person's first name. For a shared address, the company's name and "team", such as "Acme team" |
| `{company}` | The company's name |
| `{role}` | The opening's title, or the role of yours that the company fits |
| `{sender_name}` | Your name |
| `{phone}` | Your phone number |
| `{link}` | Your LinkedIn or website |

If you leave your phone or link empty in Settings, the lines that only hold them are left out. Every
email has your resume attached, named after you.

## Use it

### 1. Upload your resume

On the **Home** tab, drop your resume into the box or press **Choose file**. Claude reads it once and
writes a short summary of your background, which every search uses. If it got something wrong or
missed something, press **Correct this** and edit it.

To use a new resume, press **Replace**. Claude reads the new one.

### 2. Choose roles and cities

The roles that fit your resume are already filled in. To remove one, click its ×. To add one, type it
and press Enter.

Choose the cities to search in: Ahmedabad, Bengaluru, Chennai, Delhi NCR, Hyderabad, Kolkata, Mumbai
or Pune. If you don't choose any, Jawbber searches all eight. Suburbs count as their city: Gurugram
and Noida are in Delhi NCR, and Navi Mumbai and Thane are in Mumbai.

Under **Anything else**, add anything that matters to you, such as "startups only" or "no consulting
firms".

### 3. Find openings

Choose how many companies to look for, at most, and press **Find openings**. Claude searches until it
runs out of good matches or reaches that number. Then it looks up the people at each company.

A panel at the bottom right shows what Claude is doing. A search takes a few minutes, and bigger
searches use more of your Claude plan. You can press **Stop** at any time: everything found so far is
kept.

Claude remembers your earlier searches in brief, so a new search skips companies you already have, and
avoids ones like those you turned down.

### 4. Choose companies

Each company shows the role it fits, whether it has an opening now, and how far you've got with it.
Expand a company to see why it fits and who Claude found there, with links to the pages it found them
on.

Untick any company you don't want to email. Unticked companies stay in the list, but they're never
emailed.

### 5. Review and send

Press **Review and send** to see the next batch. Every email is listed, and you can expand each one to
read it exactly as it will be sent.

![Review the next batch: every email, before anything is sent](docs/review.png)

- **Send me samples** sends the first three emails to your own inbox, so you can see them as the
  recipients will. Do this before your first real batch.
- **Send** sends the batch. The panel shows the countdown to the next email and how long is left.

![Sending: the panel shows the next email's countdown and the time left](docs/sending.png)

Jawbber waits 45 to 120 seconds between emails, so a batch of 20 takes about half an hour. Keep your
computer awake and Jawbber running until it finishes. You can press **Stop** at any time; the next
batch carries on from where it stopped. You can search for more companies while a batch is sending.

#### Choose when to send

In the same window, choose **Right away**, or **Weekdays, between** and two times. Jawbber then sends
only between those times, Monday to Friday, by your computer's clock. Whatever doesn't fit, or goes
over your daily limit, carries on the next weekday.

![Choose the hours to send in, with the research behind the advice](docs/schedule.png)

Weekday mornings work best, from about 8 to 11. People are fresher then, and reply more:

- **Mornings get more replies**: 1.28% at 8 am, down to 0.84% by 2 pm.
  [Smartlead, 850 million emails, 2026](https://www.smartlead.ai/benchmarks/best-time-of-day-to-send-cold-email)
- **People wake up in a good mood, and it fades through the day.**
  [Golder & Macy, Science, 2011](https://doi.org/10.1126/science.1202775)
- **Focus can dip in the mid-afternoon**, even without lunch.
  [Monk, Clinics in Sports Medicine, 2005](https://doi.org/10.1016/j.csm.2004.12.002)
- **Weekend emails get slower, shorter replies.**
  [Kooti et al., 16 billion emails, 2015](https://arxiv.org/abs/1504.00704)

These are averages from sales and everyday email, not job applications.

While a batch waits, keep Jawbber running. If your computer sleeps, Jawbber carries on when it wakes,
if it's still within your hours. Changes you make meanwhile still count: unticked companies, your
never-contact list, your templates and your daily limit.

A batch emails at most two people at each company, so no company gets several emails at once. The
next batch moves on to the others.

### 6. Follow the results

About 20 seconds after the last email, Jawbber checks your inbox for bounces and replies. If an
address bounced, it tries that person's next likely address.

The **Activity** card lists every email and its status:

| Status | Meaning |
| --- | --- |
| Sent | Sent. Jawbber is still watching for a bounce |
| Delivered | It hasn't bounced after an hour, or the person replied |
| Bounced | The address doesn't exist. Jawbber tries the next likely one |
| Replied | Someone at the company wrote back |

Press **Check inbox** at any time to look again. When a person at a company replies, Jawbber stops
emailing that company. Automatic replies, such as "Thanks for applying", don't count.

Your sent emails and the replies are also in Gmail itself, as normal.

### Email a recruiter

If you know a recruiter's name but not their address, press **Email a recruiter**. Enter their name,
the company and the role, and the company's email domain if you know it. If you don't, Claude looks it
up. Jawbber shows the email, then tries the likely addresses one at a time until one doesn't bounce.

## How Jawbber works out email addresses

Most people's work addresses aren't public, so Jawbber guesses, then learns:

1. **An address on the web comes first.** If Claude found a published address at the company's
   domain, Jawbber uses it. An address at any other domain is ignored, in case it's a mistake or a
   trap in a web page.
2. **For a person, the common patterns, likeliest first**: asha@, asha.rao@, asharao@, arao@, and so
   on. Middle names, accents and titles like "Dr." are handled. Patterns that could reach a shared
   inbox by accident, such as pr@ for Priya Raman, are left out.
3. **For a company's hiring team, the shared inboxes**: careers@, hr@, jobs@, talent@, people@ and
   hiring@.
4. **It learns from each company.** Once an address is delivered, colleagues at the same company get
   that pattern first. Patterns that bounced there go last.

Jawbber never emails the same address twice. It tries up to four addresses for a person found by
Claude, and every likely address for a recruiter you add yourself.

## Limits that protect your Gmail

Gmail can restrict accounts that send a lot of email, or a lot of email that bounces. Jawbber stays
well inside the lines:

| Limit | Value |
| --- | --- |
| Emails per day | You choose, from 1 to 100. Gmail's own limit is 500 |
| Pause between emails | 45 to 120 seconds, chosen at random |
| People per company in one batch | 2 |
| Addresses tried for one person | 4, or all the likely ones for a recruiter you added |
| Companies a reply stops | The one that replied, for good |

Guessed addresses bounce, so start with small batches and watch the **Activity** card.

## Your data

Everything Jawbber keeps stays on your computer, in a private folder outside this repository:

| System | Folder |
| --- | --- |
| Windows | `%LOCALAPPDATA%\jawbber` |
| macOS | `~/Library/Application Support/jawbber` |
| Linux | `~/.local/share/jawbber` |

It holds your resume, Claude's summary of it, your settings and email templates, and a database of
the companies, the people and what was sent. Your Gmail app password is stored in your system's keychain instead.

Jawbber connects to:

- **Claude**, through Claude Code, which receives your resume, your roles and the companies being
  researched. Claude gets one tool for each task: reading your resume, or searching and reading web
  pages. It can't send email or run programs.
- **Gmail**, to send your emails and to read bounces and replies. Jawbber only reads messages from
  the companies you emailed and from the services that report bounces.
- **DNS**, to check that a company's domain can receive email.

Claude Code also keeps its own history of these conversations on your computer, as it does for
everything you use it for.

The page Jawbber serves only answers requests from your own computer, and other websites can't make it
do anything. To keep your data somewhere else, set the `JAWBBER_HOME` environment variable to a folder
before you start Jawbber. To delete everything, delete the folder.

## Troubleshooting

| What you see | What to do |
| --- | --- |
| "Jawbber isn't running" | The terminal running Jawbber was closed, or Jawbber stopped. Start it again |
| The terminal says the address is already in use | Jawbber is already running in another window, or another app uses port 8765. Close it, or run `jawbber --port 8770` |
| `jawbber` isn't recognized as a command | Activate the virtual environment first, or run `.venv\Scripts\jawbber` (Windows) or `.venv/bin/jawbber` |
| "Install Claude Code first" | [Install Claude Code](https://code.claude.com/docs/en/setup), then restart Jawbber |
| "Connect Claude first" | Run `claude auth login` in a terminal, then press **Check again** in Settings |
| "Claude stopped: You've hit your limit" | Your Claude plan's usage limit was reached. The message says when it resets. Everything found so far is kept. Choose Sonnet or Haiku in Settings to use less |
| "Gmail didn't accept that" | Use an app password, not your normal Gmail password. Make sure 2-Step Verification is on |
| "Write your email to … in Templates first" | Write that email on the **Templates** tab |
| "Add your name in Settings first" | Add your name under **You** in Settings |
| "Upload your resume first" | Upload your resume on the **Home** tab |
| "Nobody's left to email today" | You've reached your daily limit, or everyone found has been emailed. Find more openings, or choose hours to send in and the batch carries on tomorrow |
| "Wait for this to finish first" | Jawbber does one search and one mail task at a time. Wait, or press **Stop** on the one in the corner |
| Many emails bounce | That's expected for guessed addresses: Jawbber tries the next one. Keep batches small |
| "This computer has no keychain" (Linux) | Set the `JAWBBER_GMAIL_APP_PASSWORD` environment variable to your app password instead |

The terminal running Jawbber shows more detail when something goes wrong.

## Questions

**Does it cost anything?** Jawbber is free. Claude's work counts towards your Claude plan's usage
limits, or is billed to your Console account. Gmail is free.

**Can I use a Claude Pro plan?** Yes. Any paid plan works through Claude Code. Searches use less of
your plan with Sonnet or Haiku.

**Does Claude write my emails?** No. You write them, and they're sent exactly as you wrote them, with
the placeholders filled in.

**Will anyone get the same email twice?** No. Jawbber never emails the same address twice, and once
an email to a person is delivered, it doesn't email them again.

**What happens when someone replies?** Jawbber stops emailing that company. You reply from Gmail as
usual.

**Can I use Outlook or another email service?** Not yet: only Gmail.

**Can it search outside India?** Not yet. Developers can add cities; see
[Development](#development).

**What if my computer sleeps while sending?** Sending pauses. When it wakes, Jawbber carries on. If
you close Jawbber, a batch that was waiting or sending ends there, and the next batch picks up where
it stopped.

## Use it considerately

Jawbber is for applying to jobs you want, not for bulk email. It sends slowly, up to a daily limit,
writes to each person once, and stops emailing a company as soon as someone there replies. Claude can
get things wrong and guessed addresses can bounce, so read each batch before you send it. You're
responsible for what you send, and for following the rules on unsolicited email where you live.

## Development

You need Python 3.11 or later. To change the dashboard, you also need [Node.js](https://nodejs.org)
24 or later.

```sh
python -m pip install --upgrade pip
pip install --editable . --group dev
pytest        # Tests, with a fake Claude and a fake Gmail: nothing is sent or billed
mypy          # Type checks
ruff check .  # Lint
ruff format . # Format
```

The dashboard is a React app in `web/`, built with [Material UI](https://mui.com) and Google Sans
Flex. Its build output is committed to `src/jawbber/static`, so people who install Jawbber don't need
Node. To work on it, run `jawbber --no-browser` in one terminal and this in another:

```sh
cd web
npm install
npm run dev      # A live preview at http://localhost:5173
npm run build    # Update src/jawbber/static. Commit the result
```

| Module | What it does |
| --- | --- |
| `cli.py` | The `jawbber` command |
| `api.py` | The web server behind the dashboard |
| `dashboard.py` | Puts together what the dashboard shows |
| `scout.py` | Asks Claude to read the resume and find companies, people and email domains |
| `claude.py` | Runs Claude Code in the background, with only the tools each task needs |
| `addresses.py` | Works out the likely addresses for a name, and checks domains |
| `outreach.py` | Decides who to email next, sends, and learns from bounces and replies |
| `gmail.py` | Sends email, and reads bounces and replies |
| `templates.py` | Fills in the emails people write |
| `store.py` | The SQLite database, including upgrades from earlier versions |
| `workspace.py` | The data folder, settings and keychain |
| `jobs.py` | Runs long tasks in the background, with progress, cooldowns and a stop button |
| `models.py` | The data types shared by all of these |

To search in more cities, add them to `City` in `models.py`. The dashboard picks them up from there.

GitHub Actions runs the checks on Windows, macOS and Linux, and builds the dashboard, for every push
and pull request.

## License

[MIT](LICENSE). Jawbber runs Claude Code, but it isn't made or endorsed by Anthropic.


Idea inspired by @aditdesai
