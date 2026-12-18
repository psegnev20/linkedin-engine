# linkedin-engine

A local tool that turns notes from my personal knowledge vault into LinkedIn post drafts.

I keep a markdown knowledge base in Obsidian: weekly deliverables, market theses, decision
logs. Turning any of that into a post used to mean copying text into a chat window, writing a
prompt from scratch, and losing track of which note produced which post. This tool does the
same work with a schema behind it.

Live demo: *pending deployment.* It runs on fictional data and does not call the model.

---

## What it does

1. I upload a document (`.md`, `.txt`, `.pdf`, `.docx`), paste a link to an article, or paste
   the text. Where it comes from does not matter: a vault note, an email, a newsletter, a work
   report. It becomes a `fuente` row. Minimum 300 words, enforced server side after extraction.
2. I pick one source as the axis of the post, and optionally others as context.
3. I list which vault paths the system may read. Only those paths, read only at this step.
4. The system builds a prompt: the sources, the vault context, and my voice profile. It shows
   the prompt in an editable box. What runs is what is in that box.
5. It calls Claude Code as a subprocess and stores the draft.
6. It audits the draft with 20 checks and shows me where it fails: 13 ask if it sounds like me,
   3 look for typical AI patterns and 4 are about reach on LinkedIn.

Editing and publishing happen outside the tool. It never posts anything.

## Stack

| Layer | Choice |
|---|---|
| Backend | Python, FastAPI |
| Database | SQLite, schema versioned as `db/schema.sql` |
| Frontend | HTML, CSS and vanilla JavaScript, no build step |
| Model | Claude Code CLI called with `subprocess`, no API key |
| Hosting | Local for the real engine, Render for the fictional demo |

Three tables: `fuente`, `post`, and a join table `post_fuente` that lets one post draw on
several sources and one source feed several posts.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp config.example.json config.json      # set vault_root to your own path
python db/init_db.py --seed             # creates db/linkedin_engine.db with example rows
python db/migrar.py                     # only for a database created before schema v1.1

uvicorn backend.main:app --reload --port 8000
```

Then open `http://127.0.0.1:8000`.

Generating a real draft needs Claude Code installed and logged in. Check it with
`claude -p "say hello"`. Without it, set `"modo_demo": true` in `config.json` and the interface
works end to end with a placeholder draft.

Smoke test of the whole flow, no vault and no model needed:

```bash
python tests/test_flujo.py
```

Public demo build:

```bash
python db/init_db.py --ruta db/demo.db --seed --demo
LE_MODO_DEMO=1 LE_DB_PATH=db/demo.db uvicorn backend.main:app --port 8000
```

## What it does not cover

- It does not publish to LinkedIn and has no LinkedIn API integration.
- It does not track whether a draft was published, when, or in what final form. The record
  stops at the generated draft, on purpose.
- It does not check for repeated topics across posts.
- It reads the vault, it never writes to it.
- The voice profile configuration it uses is specified but not yet validated by a blind test,
  so every draft still needs a full read before it goes anywhere.
- The audit only measures 18 of the 20 checks. The other two (concrete anchoring and
  biographical leakage) can't be automated, so they're marked for me to review by hand.

## Layout

```
backend/    FastAPI app, vault reader, text extractors (PDF, DOCX, URL), prompt builder,
            Claude Code runner, draft auditor
frontend/   Two pages, dashboard and history
db/         schema.sql, init script, example rows
demo/       fictional dataset for the public deployment
voice/      the injectable voice profile block
docs/       design decisions
tests/      end to end smoke test
```

Design decisions and the reasoning behind them are in `docs/decisiones.md`, in Spanish.
