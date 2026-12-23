import re
from datetime import datetime, timezone
import httpx
from .models import JobInput

async def greenhouse(board:str):
    slug=board.strip().rstrip('/').split('/')[-1]
    url=f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true"
    async with httpx.AsyncClient(timeout=20,follow_redirects=True) as c: r=await c.get(url); r.raise_for_status(); data=r.json()
    out=[]
    for x in data.get("jobs",[]):
        out.append((JobInput(title=x.get("title") or "Untitled",company=slug,description=re.sub('<[^>]+>',' ',x.get("content",'')) or x.get("title",''),location=(x.get("location") or {}).get("name",''),url=x.get("absolute_url",''),source="greenhouse",posted_at=(datetime.fromisoformat(x["updated_at"].replace("Z","+00:00")).date() if x.get("updated_at") else None)),f"greenhouse:{slug}:{x.get('id')}"))
    return out

async def lever(company:str):
    slug=company.strip().rstrip('/').split('/')[-1]
    url=f"https://api.lever.co/v0/postings/{slug}?mode=json"
    async with httpx.AsyncClient(timeout=20,follow_redirects=True) as c: r=await c.get(url); r.raise_for_status(); data=r.json()
    return [(JobInput(title=x.get("text") or "Untitled",company=slug,description=" ".join([x.get("descriptionPlain",''),x.get("additional",'')]),location=((x.get("categories") or {}).get("location") or ''),url=x.get("hostedUrl",''),source="lever"),f"lever:{slug}:{x.get('id')}") for x in data]
