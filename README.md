# Mini_Bot
Scrapes support articles into Markdown and syncs them to a Gemini File Search store.

## Setup
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
Copy `.env.sample` to `.env` and set `API_KEY` (from Google AI Studio).

## Run
    python main.py                      # scrape and upload the delta
    python ask.py "How do I add a YouTube video?"
    python -m pytest
    docker build -t mini-bot .
    docker run -e API_KEY=... mini-bot main.py

## How it works
- Takes the 30 most recently updated articles (`MAX_ARTICLES`), plus the YouTube guide
  so the sanity-check question can always be answered.
- A SHA-256 of each Markdown file is stored as document metadata, so no local state is needed.
- Chunking: 400 tokens with 40 overlap, keeping short how-to steps together.
  Chunk counts in the log are estimates based on word count.
- The assistant was tested with `ask.py` (Gemini API) using the required system prompt.

## Daily job
Runs once a day on GitHub Actions: [all runs](https://github.com/nguyentrungtinh2003/Mini_Bot/actions/workflows/daily.yml) ·
[sample log](https://github.com/nguyentrungtinh2003/Mini_Bot/actions/runs/52923883626/job/163850265695)

### All runs
![All daily job runs](daily-runs.png)

### Sample log
![Daily job summary](screenshot3.png)

![Daily job upload details](screenshot4.png)

## Sample answer
![Sample answer](screenshot.png)

![Second answer](screenshot2.png)