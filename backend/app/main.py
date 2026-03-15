from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import projects, papers, ideas, runs, llm_config, ws, memories, search

app = FastAPI(
    title="Research IDEA Engine",
    description="单用户科研IDEA生成引擎 - Multi-Agent + Multi-LLM",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(projects.router, prefix="/api/projects", tags=["projects"])
app.include_router(papers.router, prefix="/api", tags=["papers"])
app.include_router(ideas.router, prefix="/api", tags=["ideas"])
app.include_router(runs.router, prefix="/api", tags=["runs"])
app.include_router(llm_config.router, prefix="/api/config", tags=["llm-config"])
app.include_router(ws.router, prefix="/api", tags=["websocket"])
app.include_router(memories.router, prefix="/api", tags=["memories"])
app.include_router(search.router, prefix="/api", tags=["search"])


@app.get("/api/health")
async def health():
    return {"status": "ok"}
