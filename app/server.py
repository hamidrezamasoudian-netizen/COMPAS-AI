"""سرور مرکزی COMPAS-AI (FastAPI).

اجرا:
    python -m uvicorn app.server:app --host 127.0.0.1 --port 8787

اگر متغیر محیطی COMPAS_API_TOKEN تنظیم شود، همه درخواست‌ها باید هدر
X-API-Token داشته باشند.
"""

import os

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from . import orders as orders_service
from .db import init_db
from .sites import SiteError

app = FastAPI(title="COMPAS-AI API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def check_token(x_api_token: str | None = Header(default=None)):
    expected = os.getenv("COMPAS_API_TOKEN", "").strip()
    if expected and x_api_token != expected:
        raise HTTPException(status_code=401, detail="توکن نامعتبر است.")


@app.on_event("startup")
def startup():
    init_db()


class VisitorMessage(BaseModel):
    platform: str
    chat_id: str
    text: str
    name: str = ""


class ApproveBody(BaseModel):
    site: str = ""


class PlaceBody(BaseModel):
    site: str


@app.get("/health")
def health():
    return {"ok": True, "service": "COMPAS-AI"}


@app.post("/api/visitor/message", dependencies=[Depends(check_token)])
def visitor_message(body: VisitorMessage):
    return orders_service.handle_visitor_message(
        body.platform, body.chat_id, body.text, body.name
    )


@app.get("/api/orders", dependencies=[Depends(check_token)])
def orders_list(status: str | None = None):
    return {"orders": orders_service.list_orders(status=status)}


@app.get("/api/orders/{order_id}", dependencies=[Depends(check_token)])
def order_detail(order_id: int):
    order = orders_service.get_order(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="سفارش پیدا نشد.")
    return order


@app.post("/api/orders/{order_id}/approve", dependencies=[Depends(check_token)])
def order_approve(order_id: int, body: ApproveBody):
    if not orders_service.approve_order(order_id, site=body.site):
        raise HTTPException(status_code=400, detail="سفارش پیدا نشد یا قلمی ندارد.")
    return {"ok": True, "order": orders_service.get_order(order_id)}


@app.post("/api/orders/{order_id}/place", dependencies=[Depends(check_token)])
def order_place(order_id: int, body: PlaceBody):
    try:
        result = orders_service.place_order(order_id, body.site)
    except SiteError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not result.get("ok"):
        raise HTTPException(status_code=400, detail=result.get("message", "خطا"))
    return result


@app.get("/api/reports/summary", dependencies=[Depends(check_token)])
def report_summary():
    data = orders_service.report()
    return {
        "counts": data["counts"],
        "total": data["total"],
        "approved": data["approved"],
        "placed": data["placed"],
        "remaining": data["remaining"],
    }
