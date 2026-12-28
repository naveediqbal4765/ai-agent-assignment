# Orbit AI Agent

Orbit is a chat app with a React frontend and a FastAPI backend that calls Gemini. The agent’s system prompt lives in `practice/server/agent/prompt.py`. Refreshing the page clears the conversation.

## Run locally

You need Node.js 22.12 or newer and uv with Python 3.14 or newer.

Add your Gemini API key to `.env` in the repository root.

```dotenv
GEMINI_API_KEY=your_key_here
```

Set `FIRECRAWL_API_KEY` in the same `.env` file to enable web search and page reading.

From the repository root, run the following commands.

```sh
cd practice
uv sync
npm install
npm run dev
```

Open [Orbit on localhost](http://localhost:5173/). If PowerShell blocks `npm.ps1`, use `npm.cmd ci` and `npm.cmd run dev`.
