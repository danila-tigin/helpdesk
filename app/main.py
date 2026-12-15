from fastapi import FastAPI, Request, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from app.models.models import User, Ticket, Review  # чтобы таблицы создались
from app.database import engine, Base
from app.routers import auth, tickets
from app.routers.auth import get_current_user


Base.metadata.create_all(bind=engine)

app = FastAPI(title="Help Desk")

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

app.include_router(auth.router)
app.include_router(tickets.router)

@app.get("/")
def root(request: Request, user = Depends(get_current_user)):
    return templates.TemplateResponse("index.html", {"request": request, "user": user})
