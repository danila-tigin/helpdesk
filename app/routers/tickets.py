from fastapi import APIRouter, Depends, Request, Form, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import Ticket, Review
from app.routers.auth import get_current_user

router = APIRouter()
templates = Jinja2Templates(directory="templates")

@router.get("/tickets/create")
def create_ticket_page(request: Request, user = Depends(get_current_user)):
    if not user or user.role != "student":
        return RedirectResponse(url="/", status_code=303)
    return templates.TemplateResponse("create_ticket.html", {"request": request, "user": user})

@router.post("/tickets/create")
def create_ticket(
    request: Request,
    title: str = Form(...),
    description: str = Form(...),
    location: str = Form(...),
    category: str = Form(...),
    user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not user or user.role != "student":
        raise HTTPException(status_code=403)
    
    ticket = Ticket(
        title=title,
        description=description,
        location=location,
        category=category,
        author_id=user.id,
        status="Новая"
    )
    db.add(ticket)
    db.commit()
    return RedirectResponse(url="/tickets/my", status_code=303)

@router.get("/tickets/my")
def my_tickets(
    request: Request, 
    status: str = None,
    sort: str = "desc",
    user = Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    query = db.query(Ticket).filter(Ticket.author_id == user.id)
    if status:
        query = query.filter(Ticket.status == status)
    if sort == "asc":
        query = query.order_by(Ticket.created_at.asc())
    else:
        query = query.order_by(Ticket.created_at.desc())
    tickets = query.all()
    return templates.TemplateResponse("my_tickets.html", {"request": request, "user": user, "tickets": tickets, "current_status": status, "current_sort": sort})


@router.get("/tickets/queue")
def queue(request: Request, user = Depends(get_current_user), db: Session = Depends(get_db)):
    if not user or user.role != "master":
        return RedirectResponse(url="/", status_code=303)
    tickets = db.query(Ticket).filter(Ticket.status.in_(["Новая", "В работе"])).order_by(Ticket.created_at.desc()).all()
    return templates.TemplateResponse("queue.html", {"request": request, "user": user, "tickets": tickets})

@router.post("/tickets/{ticket_id}/take")
def take_ticket(ticket_id: int, user = Depends(get_current_user), db: Session = Depends(get_db)):
    if not user or user.role != "master":
        raise HTTPException(status_code=403)
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket or ticket.status != "Новая":
        raise HTTPException(status_code=400)
    ticket.status = "В работе"
    ticket.executor_id = user.id
    db.commit()
    return RedirectResponse(url="/tickets/queue", status_code=303)

@router.post("/tickets/{ticket_id}/close")
def close_ticket(ticket_id: int, user = Depends(get_current_user), db: Session = Depends(get_db)):
    if not user or user.role != "master":
        raise HTTPException(status_code=403)
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket or ticket.status != "В работе" or ticket.executor_id != user.id:
        raise HTTPException(status_code=400)
    ticket.status = "Закрыта"
    db.commit()
    return RedirectResponse(url="/tickets/queue", status_code=303)

@router.post("/tickets/{ticket_id}/review")
def add_review(
    ticket_id: int,
    rating: int = Form(...),
    comment: str = Form(""),
    user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not user or user.role != "student":
        raise HTTPException(status_code=403)
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id, Ticket.author_id == user.id).first()
    if not ticket or ticket.status != "Закрыта":
        raise HTTPException(status_code=400, detail="Можно оставить отзыв только на закрытую свою заявку")
    existing = db.query(Review).filter(Review.ticket_id == ticket_id).first()
    if existing:
        raise HTTPException(status_code=400, detail="Отзыв уже оставлен")
    
    review = Review(rating=rating, comment=comment, ticket_id=ticket_id, author_id=user.id)
    db.add(review)
    db.commit()
    return RedirectResponse(url="/tickets/my", status_code=303)
