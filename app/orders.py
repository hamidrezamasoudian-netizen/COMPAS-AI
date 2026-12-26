"""منطق سفارش‌ها: ثبت پیام ویزیتور، جلوگیری از تکرار، تأیید و گزارش."""

from .analyzer import normalize_name, parse_message
from .db import connect, init_db, now_iso

OPEN_STATUSES = ("draft", "pending_approval", "approved", "placing")
ACTIVE_FOR_DEDUP = ("draft", "pending_approval", "approved", "placing", "placed", "partial")
FINAL_STATUSES = ("placed", "partial", "failed", "cancelled", "delivered")
ALL_STATUSES = (
    "draft", "pending_approval", "approved", "placing",
    "placed", "partial", "failed", "cancelled", "delivered",
)


def _get_or_create_visitor(conn, platform: str, chat_id: str, name: str) -> int:
    row = conn.execute(
        "SELECT id FROM visitors WHERE platform = ? AND chat_id = ?",
        (platform, chat_id),
    ).fetchone()
    if row:
        if name:
            conn.execute("UPDATE visitors SET name = ? WHERE id = ?", (name, row["id"]))
        return row["id"]
    cur = conn.execute(
        "INSERT INTO visitors (platform, chat_id, name, created_at) VALUES (?, ?, ?, ?)",
        (platform, chat_id, name or "", now_iso()),
    )
    return cur.lastrowid


def _add_event(conn, order_id: int, status: str, message: str = "") -> None:
    conn.execute(
        "INSERT INTO order_events (order_id, status, message, created_at) VALUES (?, ?, ?, ?)",
        (order_id, status, message, now_iso()),
    )


def _find_open_order(conn, visitor_id: int):
    placeholders = ",".join("?" for _ in OPEN_STATUSES)
    return conn.execute(
        f"SELECT * FROM orders WHERE visitor_id = ? AND status IN ({placeholders}) "
        "ORDER BY id DESC LIMIT 1",
        (visitor_id, *OPEN_STATUSES),
    ).fetchone()


def _recent_active_norm_names(conn, visitor_id: int) -> set:
    placeholders = ",".join("?" for _ in ACTIVE_FOR_DEDUP)
    rows = conn.execute(
        "SELECT oi.norm_name FROM order_items oi JOIN orders o ON o.id = oi.order_id "
        f"WHERE o.visitor_id = ? AND o.status IN ({placeholders})",
        (visitor_id, *ACTIVE_FOR_DEDUP),
    ).fetchall()
    return {row["norm_name"] for row in rows}


def handle_visitor_message(platform: str, chat_id: str, text: str, name: str = "", db=None) -> dict:
    """پیام ویزیتور را تحلیل و به سفارش باز او اضافه می‌کند.

    اگر قلمی قبلاً در سفارش باز همان ویزیتور باشد، دوباره ثبت نمی‌شود.
    """
    init_db(db)
    items = parse_message(text)

    with connect(db) as conn:
        visitor_id = _get_or_create_visitor(conn, platform, str(chat_id), name)
        order = _find_open_order(conn, visitor_id)
        if order is None:
            ts = now_iso()
            cur = conn.execute(
                "INSERT INTO orders (visitor_id, status, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (visitor_id, "pending_approval", ts, ts),
            )
            order_id = cur.lastrowid
            _add_event(conn, order_id, "pending_approval", "سفارش از پیام ویزیتور ساخته شد.")
        else:
            order_id = order["id"]

        existing_in_order = {
            r["norm_name"]
            for r in conn.execute(
                "SELECT norm_name FROM order_items WHERE order_id = ?", (order_id,)
            ).fetchall()
        }
        active_names = _recent_active_norm_names(conn, visitor_id)

        added, duplicates = [], []
        for item in items:
            norm = normalize_name(item["name"])
            if not norm:
                continue
            if norm in existing_in_order:
                duplicates.append(item)
                continue
            if norm in active_names:
                duplicates.append(item)
                continue
            cur = conn.execute(
                "INSERT INTO order_items (order_id, raw_text, name, norm_name, qty, unit) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (order_id, item["raw"], item["name"], norm, item["qty"], item["unit"]),
            )
            item["id"] = cur.lastrowid
            item["norm_name"] = norm
            added.append(item)
            existing_in_order.add(norm)
            active_names.add(norm)

        if added:
            conn.execute("UPDATE orders SET updated_at = ? WHERE id = ?", (now_iso(), order_id))

        order_items = [
            dict(r)
            for r in conn.execute(
                "SELECT id, name, qty, unit FROM order_items WHERE order_id = ? ORDER BY id",
                (order_id,),
            ).fetchall()
        ]
        status_row = conn.execute("SELECT status FROM orders WHERE id = ?", (order_id,)).fetchone()

    return {
        "order_id": order_id,
        "status": status_row["status"] if status_row else None,
        "added": added,
        "duplicates": duplicates,
        "items": order_items,
        "message": _summary_message(added, duplicates),
    }


def _summary_message(added: list, duplicates: list) -> str:
    if not added and duplicates:
        return "همه اقلام تکراری بودند و دوباره ثبت نشدند."
    if not added and not duplicates:
        return "قلمی در پیام پیدا نشد."
    text = f"{len(added)} قلم ثبت شد."
    if duplicates:
        text += f" {len(duplicates)} قلم تکراری رد شد."
    return text


def get_order(order_id: int, db=None) -> dict | None:
    init_db(db)
    with connect(db) as conn:
        row = conn.execute(
            "SELECT o.*, v.platform, v.chat_id, v.name AS visitor_name "
            "FROM orders o LEFT JOIN visitors v ON v.id = o.visitor_id WHERE o.id = ?",
            (order_id,),
        ).fetchone()
        if not row:
            return None
        data = dict(row)
        data["items"] = [
            dict(r)
            for r in conn.execute(
                "SELECT id, name, qty, unit, raw_text FROM order_items WHERE order_id = ? ORDER BY id",
                (order_id,),
            ).fetchall()
        ]
        data["events"] = [
            dict(r)
            for r in conn.execute(
                "SELECT status, message, created_at FROM order_events WHERE order_id = ? ORDER BY id",
                (order_id,),
            ).fetchall()
        ]
        return data


def list_orders(status: str | None = None, db=None) -> list:
    init_db(db)
    with connect(db) as conn:
        query = (
            "SELECT o.id, o.site, o.status, o.created_at, o.updated_at, "
            "v.platform, v.chat_id, v.name AS visitor_name "
            "FROM orders o LEFT JOIN visitors v ON v.id = o.visitor_id "
        )
        params = ()
        if status:
            query += "WHERE o.status = ? "
            params = (status,)
        query += "ORDER BY o.id DESC"
        orders = []
        for row in conn.execute(query, params).fetchall():
            data = dict(row)
            data["items"] = [
                dict(r)
                for r in conn.execute(
                    "SELECT id, name, qty, unit FROM order_items WHERE order_id = ? ORDER BY id",
                    (row["id"],),
                ).fetchall()
            ]
            orders.append(data)
        return orders


def set_status(order_id: int, status: str, message: str = "", site: str | None = None, db=None) -> bool:
    if status not in ALL_STATUSES:
        raise ValueError(f"وضعیت نامعتبر: {status}")
    init_db(db)
    with connect(db) as conn:
        row = conn.execute("SELECT id FROM orders WHERE id = ?", (order_id,)).fetchone()
        if not row:
            return False
        if site is not None:
            conn.execute(
                "UPDATE orders SET status = ?, site = ?, updated_at = ? WHERE id = ?",
                (status, site, now_iso(), order_id),
            )
        else:
            conn.execute(
                "UPDATE orders SET status = ?, updated_at = ? WHERE id = ?",
                (status, now_iso(), order_id),
            )
        _add_event(conn, order_id, status, message)
        return True


def approve_order(order_id: int, site: str = "", db=None) -> bool:
    order = get_order(order_id, db=db)
    if not order or not order["items"]:
        return False
    return set_status(order_id, "approved", "سفارش تأیید شد.", site=site or None, db=db)


def report(db=None) -> dict:
    """گزارش سفارش‌های تأییدشده و سفارش‌های مانده (تأییدنشده یا در جریان)."""
    init_db(db)
    orders = list_orders(db=db)
    counts = {}
    for order in orders:
        counts[order["status"]] = counts.get(order["status"], 0) + 1

    approved = [o for o in orders if o["status"] == "approved"]
    done = [o for o in orders if o["status"] in ("placed", "partial", "delivered")]
    remaining = [
        o for o in orders
        if o["status"] in ("pending_approval", "draft", "approved", "placing", "failed")
    ]
    return {
        "counts": counts,
        "total": len(orders),
        "approved": approved,
        "placed": done,
        "remaining": remaining,
    }


def place_order(order_id: int, site: str, adapter=None, db=None) -> dict:
    """ثبت سفارش در سایت پخش. آداپتور باید شیء دارای place_order(order) باشد."""
    from .sites import get_adapter

    order = get_order(order_id, db=db)
    if not order:
        return {"ok": False, "message": "سفارش پیدا نشد."}
    if order["status"] not in ("approved", "failed"):
        return {"ok": False, "message": "اول سفارش باید تأیید شود."}
    if not order["items"]:
        return {"ok": False, "message": "سفارش قلمی ندارد."}

    adapter = adapter or get_adapter(site)
    set_status(order_id, "placing", f"شروع ثبت در سایت {site}.", site=site, db=db)
    try:
        result = adapter.place_order(order) or {}
        status = result.get("status") or "placed"
        message = result.get("message") or "سفارش در سایت ثبت شد."
        set_status(order_id, status, message, db=db)
        return {"ok": True, "status": status, "message": message, "ref": result.get("ref", "")}
    except Exception as exc:
        set_status(order_id, "failed", f"خطا: {exc}", db=db)
        return {"ok": False, "message": str(exc)}
