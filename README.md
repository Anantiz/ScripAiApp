# ScriptAI App

The generation server behind [ScriptAIServer](https://github.com/Anantiz/ScriptAIServer): a FastAPI service that researches a topic on the web and writes a short-form video script (YouTube Shorts, TikTok, Reels).

Pipeline: `Deep Search` (Brave Search + LLM summaries) → `Content Generation` (several drafts per script block) → `Master Synthesis` (merges the best drafts into one script).

See the [main repository](https://github.com/Anantiz/ScriptAIServer) for the full write-up, the architecture and the Docker/nginx deployment.

## Run standalone

```sh
pip install -r requirements.txt
# needs ANTHROPIC_API_KEY, BRAVE_API_KEY and AUTHORIZED_USERS in a .env (see the main repo's .env.example)
python3 app/main.py       # API server
python3 app/main_dev.py   # one generation, no server
```
