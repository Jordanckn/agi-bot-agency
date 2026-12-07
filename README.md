<div align="center">

# AGI-BOT Agency

### Don't manage a list of AI agents. **Walk into your company.**

Turn your [OpenClaw](https://docs.openclaw.ai) agents into a living, immersive agency: a skyline, a headquarters, offices, an org chart, and meetings where your agents answer you.

<a href="https://docs.openclaw.ai"><img src="docs/openclaw-logo.svg" alt="OpenClaw logo" width="84"></a>

**Requires [OpenClaw](https://docs.openclaw.ai), installed and configured, before anything else.**

![Local first](https://img.shields.io/badge/local--first-127.0.0.1-2ea44f) ![No dependencies](https://img.shields.io/badge/Python-no%20dependencies-3776AB) ![Languages](https://img.shields.io/badge/onboarding-9%20languages-8A2BE2) ![License](https://img.shields.io/badge/license-MIT-blue)

<img src="docs/city-window.png" alt="The agency headquarters in an animated city" width="100%">

</div>

<div align="center"><img src="docs/team.svg" alt="The AI team: you, the CEO and department managers" width="100%"></div>

## Big-company organisation, for small businesses

AGI-BOT borrows the way large organisations work, the kind of structure found in **banking, insurance and tech**: clear leadership, specialised departments, managers who brief their teams, delegation, quality checks, meetings, reporting and human sign-off.

Until now, that organisational discipline came with headcount. Here it is **brought to small businesses, freelancers and teams**, as something concrete you can see:

| In a large company | In your AGI-BOT agency |
|---|---|
| Board / owner | You |
| Chief executive | AI CEO |
| Department heads | Manager agents |
| Specialists | Agents launched as sub-agents |
| Committee meetings | Meetings you call, with missions you approve |
| Org chart and reporting | Live org chart, department pages, results and errors |

**No theory to read first: install it, answer three questions, and watch the organisation work.**

<sub>Inspired by common management practices. Not affiliated with, or endorsed by, any particular company.</sub>

<p align="center"><img src="https://flagcdn.com/w40/fr.png" alt="Français" title="Français" width="28"> &nbsp; <img src="https://flagcdn.com/w40/us.png" alt="English" title="English" width="28"> &nbsp; <img src="https://flagcdn.com/w40/cn.png" alt="中文" title="中文" width="28"> &nbsp; <img src="https://flagcdn.com/w40/es.png" alt="Español" title="Español" width="28"> &nbsp; <img src="https://flagcdn.com/w40/il.png" alt="עברית" title="עברית" width="28"> &nbsp; <img src="https://flagcdn.com/w40/sa.png" alt="العربية" title="العربية" width="28"> &nbsp; <img src="https://flagcdn.com/w40/ru.png" alt="Русский" title="Русский" width="28"> &nbsp; <img src="https://flagcdn.com/w40/de.png" alt="Deutsch" title="Deutsch" width="28"> &nbsp; <img src="https://flagcdn.com/w40/it.png" alt="Italiano" title="Italiano" width="28"><br><sub>Onboarding and tutorial in 9 languages</sub></p>

## 🆕 What's new — December 7, 2026

Talk to your **whole company as one**, see the files your agents produce, and follow your **sales** without invented numbers.

*Screenshots come from the fictional demo agency "Nova Labs", with invented data and scripted agent replies. The newest screens are in French, the base language.*

### ✦ Immersive View: your agency's work, as a living timeline

<img src="docs/immersive-window.png" alt="Animated timeline of what each agent did, with one action opened and a conversation with that agent" width="100%">

A button at the top right of **Automations** opens a full-screen animated timeline of what really happened: scheduled runs, approved missions, delivered files and fixed failures, with what is planned next. Open any card to read the report, see the files and **talk to the agent about that exact action**. Let it rework the result (it is told not to publish, send or spend), or give **feedback** that is written to its `FEEDBACK.md` for the next similar task.

**Honest statuses:** a run that finishes without crashing but reports it was blocked or only partly done now shows *blocked* or *partial* ("bloquée", "partielle") instead of a success, in Automations and Immersive View. It reads the opening of the report (French and English).

### 🗣️ One question, the whole team

<img src="docs/wholeteam-window.png" alt="The CEO consults two departments and answers for the whole team" width="100%">

A new conversation now addresses **the whole agency**: the CEO consults the relevant departments (up to four), shows you each exchange, then answers with one voice. Conversations are independent: switch freely while another one keeps working.

### ✅ Approve, and the work starts

<img src="docs/preview-window.png" alt="A file cited by an agent opened in a side panel" width="100%">

**Validate the mission** now makes the agent write its brief, inform its manager, **do the work** and report back in the same place. Duplicate approval requests are gone. Files cited by an agent appear as chips and open in a side panel (PDF, Word, Excel, CSV, text, images, video, audio, web pages).

### 📄 A manager who knows the department

<img src="docs/summary-window.png" alt="A department PDF summary delivered in the chat" width="100%">

The dashboard keeps each manager briefed on their department (tasks, files, missions, tickets). Ask for a **PDF summary**: the manager checks with up to two team members, then delivers it in the chat with previews. Needs Google Chrome.

### 💼 Sales tab

<img src="docs/sales-window.png" alt="Sales dashboard with funnel and pending decisions" width="100%">

Pick your sales agent in **Settings**: monthly goal, real funnel, pending decisions, mandates and morning report. A missing number shows "—", never an estimate. File formats are in [`examples/ventes`](examples/ventes). The **Stop** button creates a flag file: it only affects agents whose instructions tell them to check it.

### 💡 Help & FAQ

<img src="docs/help-window.png" alt="Help articles" width="100%">

Built-in articles, live agency pages, and an optional **Guide** that answers questions. It runs Claude Haiku through your local `claude` command, with no tools at all: it explains, it never acts.

### Also new

| New | What you get |
|---|---|
| 🧭 **Menu sorted by use** | Steer, My agency, Production, Monitoring, System and help. |
| 🖥️ **Dock icon (macOS)** | `./make-dock-app.sh --dock`: one click starts OpenClaw and the dashboard, then opens the page. |
| ✖️ **Tidier chat** | Mission cards can be closed and folded. |
| ⚙️ **Settings** | Redesigned as cards, with the sales agent and goal. |
| 🐞 **IT desk** | When a model quota is reached, the retry waits for the announced reset. |
| 🔒 **Security** | Web pages and SVG files produced by agents can no longer run scripts with the dashboard's rights. Mission status updates are no longer lost. |

## Previously: December 3, 2026

Your agency now **debates, decides, hires and fixes itself**, then **tells you how the week went**.

*Screenshots come from a fictional demo agency, "Nova Labs", with invented data. The newest screens are shown in French, the base language.*

### 📄 A weekly IT report you actually read

<img src="docs/it-report.png" alt="Three pages of the weekly IT report: key figures, daily charts and causes explained" width="100%">

Instead of a list of tickets, you get a **PDF summary** built from real activity:

- 📌 the week in a few plain sentences, with a reliability score;
- 📊 charts: scheduled runs per day, reliability trend, problems raised and solved, work time and tokens;
- 🧩 causes grouped into families, each explained without jargon;
- 🛡️ an honest answer to "will it come back?": protected, fixed, to be confirmed, may return, or waiting for you;
- 👥 agents that had problems, agents that had none, agents not used;
- 🚀 what depends on you, and next week's priorities.

The IT agent must now record a **prevention** before closing a ticket. Build it any time with `python3 incidents.py rapport-pdf` (needs Google Chrome). With email enabled in Settings (`gog` CLI), it is sent as an attachment every Friday at 17:00.

### 🐞 IT desk: failures become tickets

<img src="docs/itdesk-window.png" alt="IT desk with indicators, run checks and tickets" width="100%">

Every scheduled run is checked. A failure opens a ticket, your IT agent diagnoses and traces each step, and a ticket closes by itself when the next run succeeds. Stale browser locks are cleaned automatically.

### 🏛️ Committee meetings: you decide

<img src="docs/committee-window.png" alt="Meeting room with agenda, two options and a recommendation" width="100%">

An objective, an agenda, expert positions, an open debate, then **options with a recommendation**. Each decision becomes an action plan (who, what, when, indicator) and a written report. Send a manager out to fetch another, listen with one voice per agent, or let a manager consult a team member in a live aside.

### 🧑‍💼 Human Resources, as a conversation

<img src="docs/hr-window.png" alt="Human resources page: chat with the CEO, suggestions and staff on the side" width="100%">

**Redesigned**: a clean chat with your CEO in the middle, key figures on top, suggestions and the whole staff in a side panel you can fold. Hire, replace or remove in one confirmed click; removal is reversible and folders are kept.

### 📁 Deliverables library

<img src="docs/deliverables-window.png" alt="Deliverables grouped by department, as thumbnails" width="100%">

Every video, image, audio file and document your agents produce, by department, as thumbnails or a list.

### Also new

| New | What you get |
|---|---|
| 🧩 **Extensions** | MCP servers, accounts, browsers and plugins with their **observed** status, also on each agent profile. ElevenLabs is now detected. |
| 🤝 **One-to-one that stays private** | Nothing is escalated until you press **Validate the mission**. |
| 📓 **Work journal** | Every conversation, automation and delegated task of an agent, readable from its profile. |
| ⚙️ **Settings** | Agency name, meeting length, speaking time, periodic meetings, IT agent and report email. |
| ✨ **Cleaner chat** | Bold text and headings rendered properly, clearer buttons, a sidebar that stays on every page. |

> Setup notes: choose your IT agent and email options in **Settings**. Emails are off until you turn them on. Nothing is hired, removed, published or sent without your action.

## Previously: your agency now runs like a real company

**Updated November 30, 2026.** The agency got a management layer: a real chain of command, feedback, one-click control and numbers you can steer with.

### Talk to anyone, like a CEO would

Open the office, pick a department, then any agent, and press **Talk to**. A fresh one-to-one conversation opens on the right, already addressed to that agent. The agent knows the boss is asking. Its direct manager is notified automatically, and your request is added to that manager's tasks (`DEMANDES-DIRECTES.md`).

<img src="docs/talk-window.png" alt="Talk to any agent from the office; the conversation opens on the right" width="100%">

### A chain of command, and feedback that makes agents better

The CEO sets general missions and gives them to managers only. Managers orchestrate their experts: they split the work, give each task to the right specialist, and carry out the allowed external action themselves. After each task, the manager writes feedback in the agent's `FEEDBACK.md` and improves the team's `PROCESS.md`. The CEO does the same for managers. Agents created by the setup wizard or by hiring get these rules automatically.

### Agent profiles, editable, with a personal org chart

Click an agent in **Staff** to open its profile: N+1, N+2 and colleagues, role, expertise, expected deliverable, special instructions, model, real activity and the feedback it received. Saving writes straight into the agent's OpenClaw instructions (a copy of the previous version is kept).

<img src="docs/profile-window.png" alt="Agent profile with a personal org chart" width="100%">

<img src="docs/staff-window.png" alt="Staff grouped by department" width="100%">

### Automations, one click to turn on or off

Toggle switches, readable schedules (“Every day at 09:30”, “Fridays at 17:00”), filters for active, paused and failing tasks. A built-in guardian re-links automations that break after an account sign-in, every 10 minutes.

<img src="docs/automations-window.png" alt="Automations with toggle switches and readable schedules" width="100%">

### Statistics: who works, who spends, which tools

Active time and tokens per day, rankings by department or by agent, the models each agent really uses: the data you need to choose the right model for each job.

<img src="docs/stats-window.png" alt="Work time and tokens per day, rankings by department" width="100%">

Every extension, app and tool your agents use, as icons. Click one to see what it does, who uses it and how often. Requests for new plugins or access are collected too.

<img src="docs/extensions-window.png" alt="Extensions and tools as icons, with details on click" width="100%">

### Also new

- **Meetings:** the CEO calls only the departments that matter (everyone for a general meeting), you can click a manager or use `@` to speak to them live, and saying “we close the meeting” ends it.
- **Voice mode:** choose who you talk to (CEO or any manager), see their avatar, and mute the microphone.
- **History:** right-click a conversation to rename, archive, move or delete it.

<sub>All screenshots come from a fictional demo agency (“Nova Labs”). No real data.</sub>

## Three questions. One AI-run agency.

1. **What is your company called?**
2. **Do you have a website?**
3. If not, **what does your agency do?**

Your AI proposes an organisation. You approve it. AGI-BOT creates the agents in OpenClaw and opens your headquarters.

**You** → **AI CEO** → **Department managers** → **Agents, launched as sub-agents**

<img src="docs/onboarding-window.png" alt="Onboarding screen" width="100%">

## Watch your company work

Offices light up, documents travel between desks when agents delegate, and managers walk to the meeting room.

<img src="docs/office-window.png" alt="Top-view office with managers and teams" width="100%">

## Meetings that end on time

Managers leave their offices, the view zooms into the meeting room, and a board shows who proposes what. A timekeeper limits each speaker and the whole round; you can step in or ask to conclude.

## Conversations, kept in order

History by date or folder, automatic titles, archive and delete, summaries for long threads, and a voice mode that writes into the same conversation (Chrome or Safari).

## Hire as you grow

Tell the AI CEO what is missing: three questions, a proposal of departments and specialists, and nothing is created until you approve. Orders cascade from CEO to managers to staff, and "delivered" means a file really exists.

> The screens for meetings, history, hiring and orders are currently in French. Break animations are decoration; "working" reflects a real task.

## Talk to your team

Message everyone, or pick one agent with `@`. Get tables and diagrams, dictate, and listen to replies.

<img src="docs/chat-window.png" alt="Conversation with a diagram and a table" width="100%">

## Know who does what

A clickable org chart, department pages, scheduled tasks, results and errors.

<img src="docs/orgchart-window.png" alt="Organisation chart" width="100%">

## And it's fun

Day and night, a living street with shops, showrooms, angular pickups and humanoid robots strolling among passers-by, company signs on the rooftops, a park, a rooftop hero, fireworks when you celebrate a win, and your logo on top of the tallest tower in town.

## Your agency by night

Windows light up and go dark, and your company name shines in the sky.

<img src="docs/night-window.png" alt="The agency at night with a spotlight showing the company name" width="100%">

## Three questions, then your agency

<div align="center"><img src="docs/form-en-window.png" alt="Three-question setup form" width="70%"></div>

## Supported languages

| Language | Onboarding and tutorial | Dashboard menus and main labels | Agents asked to reply in it |
|---|:---:|:---:|:---:|
| <img src="https://flagcdn.com/w40/fr.png" alt="Français" title="Français" width="22"> &nbsp;Français | Yes | Yes, base language | Yes |
| <img src="https://flagcdn.com/w40/us.png" alt="English" title="English" width="22"> &nbsp;English | Yes | Most labels | Yes |
| <img src="https://flagcdn.com/w40/cn.png" alt="中文" title="中文" width="22"> &nbsp;中文 | Yes | Main labels | Yes |
| <img src="https://flagcdn.com/w40/es.png" alt="Español" title="Español" width="22"> &nbsp;Español | Yes | Main labels | Yes |
| <img src="https://flagcdn.com/w40/il.png" alt="עברית" title="עברית" width="22"> &nbsp;עברית (RTL) | Yes | Main labels | Yes |
| <img src="https://flagcdn.com/w40/sa.png" alt="العربية" title="العربية" width="22"> &nbsp;العربية (RTL) | Yes | Main labels | Yes |
| <img src="https://flagcdn.com/w40/ru.png" alt="Русский" title="Русский" width="22"> &nbsp;Русский | Yes | Main labels | Yes |
| <img src="https://flagcdn.com/w40/de.png" alt="Deutsch" title="Deutsch" width="22"> &nbsp;Deutsch | Yes | Main labels | Yes |
| <img src="https://flagcdn.com/w40/it.png" alt="Italiano" title="Italiano" width="22"> &nbsp;Italiano | Yes | Main labels | Yes |

"Main labels" and "Most labels" mean longer dashboard sentences still appear in French. Right-to-left layout applies to onboarding and tutorial. Translation fixes are welcome.

| <img src="https://flagcdn.com/w40/es.png" alt="Español" title="Español" width="18"> Español | <img src="https://flagcdn.com/w40/cn.png" alt="中文" title="中文" width="18"> 中文 | <img src="https://flagcdn.com/w40/de.png" alt="Deutsch" title="Deutsch" width="18"> Deutsch |
|:---:|:---:|:---:|
| <img src="docs/lang-es-window.png" alt="Welcome tutorial in Spanish" width="100%"> | <img src="docs/lang-zh-window.png" alt="Welcome tutorial in Chinese" width="100%"> | <img src="docs/lang-de-window.png" alt="Welcome tutorial in German" width="100%"> |
| <img src="https://flagcdn.com/w40/il.png" alt="עברית" title="עברית" width="18"> **עברית** | <img src="https://flagcdn.com/w40/sa.png" alt="العربية" title="العربية" width="18"> **العربية** | <img src="https://flagcdn.com/w40/ru.png" alt="Русский" title="Русский" width="18"> **Русский** |
| <img src="docs/lang-he-window.png" alt="Welcome tutorial in Hebrew" width="100%"> | <img src="docs/lang-ar-window.png" alt="Welcome tutorial in Arabic" width="100%"> | <img src="docs/lang-ru-window.png" alt="Welcome tutorial in Russian" width="100%"> |

## Quick start

**Prerequisites:** [OpenClaw](https://docs.openclaw.ai) with at least one working model, and Python 3.9+. Tested on macOS only.

```bash
git clone https://github.com/Jordanckn/agi-bot-agency.git
cd agi-bot-agency
python3 server.py        # or double-click start.command
```

On macOS, `./make-dock-app.sh --dock` adds a one-click icon to your Dock (it saves a copy of your Dock settings first). Keep the folder where it is, or recreate the app after moving it.

Open http://127.0.0.1:8788 and follow the assistant. Back up `~/.openclaw/openclaw.json` first: approving a proposal adds real agents.

## How autonomous is it?

Agents can delegate and run the tasks you schedule in OpenClaw. **You stay in charge:** agents are instructed not to publish, send or spend without your approval, and meeting missions are only handed out after you validate them. Instructions are not a sandbox: review each agent's permissions in OpenClaw.

## What it touches

- Runs on your machine, listens on `127.0.0.1` only. No authentication: never expose it to a network.
- Reads OpenClaw data; writes to its configuration only to add the agents you approve.
- Feedback from Immersive View is appended to the agent's `FEEDBACK.md` (and, if missing, a rule to read it is added to its `AGENTS.md`, with a backup).
- Writes notes into agent workspaces: `ETAT-DU-POLE.md` for managers (refreshed every 10 minutes), `DEMANDES-DIRECTES.md`, PDF summaries and the sales stop flag.
- Shows files from your agents' workspaces in the preview panel (not secrets, keys or databases). `AGIBOT_PREVIEW_ROOTS` adds folders.
- **The Help Guide sends data to Anthropic** when you ask it a question: help articles, agent instructions, tasks, tickets and meetings, with a best-effort masking of secrets. If you don't want that, only read the articles.
- Meetings and messages call your agents, which uses your model plan.
- A website you enter is downloaded and its text sent to your model.
- Browser dictation and read-aloud may send voice data to the browser vendor.

## Settings

`AGIBOT_PORT`, `OPENCLAW_STATE_DIR`, `OPENCLAW_BIN`, `AGIBOT_PRIVATE_AGENT` (an agent kept out of shared views), `AGIBOT_PREVIEW_ROOTS`. The Guide needs the `claude` command; Excel previews need `openpyxl`. Delete `config.json` to run the assistant again.

## Status

Early release. The dashboard is only partly translated (French is the base language), translations are not native-reviewed, and OpenClaw internals may change between versions. Screenshots show fictional demo data.

Released under the [MIT licence](LICENSE): use it, change it, share it. Independent project, not affiliated with or endorsed by OpenClaw. The OpenClaw logo belongs to its owners and is used to show compatibility.
