
import os
from fastapi import FastAPI
import datetime
import threading
import requests
import time

NOTION_API_TOKEN = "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"
NOTION_DB_ID = os.getenv("NOTION_DATABASE_ID", "280c319c92db802db900c3b0b8913790")
POLL_INTERVAL_SECONDS = 5

HEADERS = {
    "Authorization": f"Bearer {NOTION_API_TOKEN}",
    "Notion-Version": "2022-06-28",
    "Content-Type": "application/json"
}

QUERY_URL = f"https://api.notion.com/v1/databases/{NOTION_DB_ID}/query"
PAGE_URL = "https://api.notion.com/v1/pages/{}"

app = FastAPI()

def now_date_08_local():
    today = datetime.date.today()
    return datetime.datetime.combine(today, datetime.time(8,0,0))

def isoformat_with_z(dt: datetime.datetime):
    return dt.isoformat()

def fetch_all_pages():
    pages = []
    payload = {}
    url = QUERY_URL
    while True:
        res = requests.post(url, json=payload, headers=HEADERS, timeout=30)
        res.raise_for_status()
        j = res.json()
        pages.extend(j.get("results", []))
        if j.get("has_more"):
            payload["start_cursor"] = j.get("next_cursor")
        else:
            break
    return pages

def update_page_properties(page_id, properties):
    url = PAGE_URL.format(page_id)
    res = requests.patch(url, json={"properties": properties}, headers=HEADERS, timeout=20)
    res.raise_for_status()

def build_number_property(n):
    if n is None:
        return {"number": None}
    return {"number": n}

def build_date_property(start_dt, end_dt=None):
    if start_dt is None:
        return {"date": None}
    if end_dt is None:
        return {"date": {"start": isoformat_with_z(start_dt)}}
    return {"date": {"start": isoformat_with_z(start_dt), "end": isoformat_with_z(end_dt)}}

def build_empty_date():
    return {"date": None}

def process():
    try:
        pages = fetch_all_pages()
    except Exception as e:
        print("Error fetching pages:", e)
        return

    if not pages:
        return

    sample_props = pages[0].get("properties", {})
    title_prop = next((k for k,v in sample_props.items() if v.get("type")=="title"), "Name")
    HOY, ORDEN, DUR, INICIO, FIN = "Hoy", "Orden Hoy", "Duración (mins)", "Inicio", "Fin"

    rows = []
    for p in pages:
        props = p.get("properties", {})
        hoy_val = props.get(HOY,{}).get("checkbox", False)
        orden_val = props.get(ORDEN,{}).get("number")
        dur_val = props.get(DUR,{}).get("number") or 0
        title = "".join([t.get("plain_text","") for t in props.get(title_prop,{}).get("title",[])])

        rows.append({
            "id": p.get("id"),
            "title": title,
            "hoy": bool(hoy_val),
            "order": orden_val,
            "dur": int(dur_val),
            "last_edited_time": p.get("last_edited_time"),
            "props": props
        })

    checked = [r for r in rows if r["hoy"]]
    unchecked = [r for r in rows if not r["hoy"] and r["order"] is not None]

    for r in unchecked:
        try:
            update_page_properties(r["id"], {ORDEN: build_number_property(None), INICIO: build_empty_date(), FIN: build_empty_date()})
            r["order"] = None
        except:
            pass

    existing_orders = [r["order"] for r in checked if r["order"] is not None]
    max_order = max(existing_orders) if existing_orders else 0
    checked_missing_order = [r for r in checked if r["order"] is None]
    checked_missing_order.sort(key=lambda x: x.get("last_edited_time") or "")
    next_order = max_order+1
    for r in checked_missing_order:
        try:
            update_page_properties(r["id"], {ORDEN: build_number_property(next_order)})
            r["order"] = next_order
            next_order +=1
        except:
            pass

    checked_with_order = [r for r in checked if r["order"] is not None]
    checked_with_order.sort(key=lambda x: x["order"])
    start_cursor = now_date_08_local()
    for r in checked_with_order:
        start_dt = start_cursor
        end_dt = start_dt + datetime.timedelta(minutes=r["dur"])
        try:
            update_page_properties(r["id"], {INICIO: build_date_property(start_dt), FIN: build_date_property(start_dt,end_dt)})
        except:
            pass
        start_cursor = end_dt

def worker_loop():
    while True:
        try:
            process()
        except:
            pass
        time.sleep(POLL_INTERVAL_SECONDS)

threading.Thread(target=worker_loop, daemon=True).start()

@app.get("/")
def root():
    return {"status":"Notion Scheduler running"}
