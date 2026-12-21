import asyncio
from pathlib import Path
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, comments, posts, votes, users, follows, verification
from app.core.database import Base, engine
from app.models import comment, post, user, vote, follow
from app.services.moderator import moderator



@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    # Preload DistilBART NLI model at startup so first user request isn't slow
    await asyncio.to_thread(moderator.load_model)
    yield


app = FastAPI(title="CampusToCorporate API", lifespan=lifespan)

Path("uploads").mkdir(exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(posts.router)
app.include_router(comments.router)
app.include_router(votes.router)
app.include_router(users.router)
app.include_router(follows.router)
app.include_router(verification.router)




@app.get("/")
async def root():
    return {"status": "CampusToCorporate API running"}