# Blog Writing Agent

An agentic technical blog writer built with LangGraph, Gemini, Tavily, and Streamlit.

## Architecture

```text
User Topic
   ↓
Router
   ├── Closed Book ─────────────┐
   └── Research → Evidence ────┤
                               ↓
                         Orchestrator
                               ↓
                         Parallel Workers
                               ↓
                            Reducer
                               ↓
                         Final Markdown
```

## Features

- LangGraph agent workflow
- Automatic closed-book / hybrid / open-book routing
- Tavily web research when needed
- Structured blog planning with Pydantic
- Parallel section generation with LangGraph `Send`
- Final section reducer
- Markdown preview
- Download generated Markdown
- Saved blogs during the app runtime

Image generation has intentionally been removed.

## Project Structure

```text
blog-writing-agent/
├── app.py
├── backend/
│   ├── __init__.py
│   └── graph.py
├── generated_blogs/
│   └── .gitkeep
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Local Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create `.env` from `.env.example` and add:

```env
GOOGLE_API_KEY=your_google_api_key
TAVILY_API_KEY=your_tavily_api_key
```

Run:

```bash
streamlit run app.py
```

## Streamlit Cloud Deployment

1. Push the project to GitHub.
2. Create a Streamlit Community Cloud app.
3. Select the GitHub repository.
4. Set the main file to `app.py`.
5. Add these secrets in the deployment settings:

```toml
GOOGLE_API_KEY = "your_google_api_key"
TAVILY_API_KEY = "your_tavily_api_key"
```

Never commit API keys to GitHub.

## Storage Note

`generated_blogs/` is runtime storage. Hosted deployments should not be treated as permanent storage. Add a database or cloud storage later if permanent blog history is required.
