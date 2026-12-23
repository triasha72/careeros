"""Configured daily public job board refresh."""
import asyncio, logging, os
from .collectors import greenhouse, lever
from .models import Job
from .store import Store, uid

log=logging.getLogger(__name__)

def configured_boards():
    return {"greenhouse":[x.strip() for x in os.getenv("CAREEROS_GREENHOUSE_BOARDS","").split(",") if x.strip()],"lever":[x.strip() for x in os.getenv("CAREEROS_LEVER_BOARDS","").split(",") if x.strip()]}

async def refresh(store:Store):
    boards=configured_boards(); report={"greenhouse":0,"lever":0,"errors":[]}
    for source,items in boards.items():
        collect=greenhouse if source=="greenhouse" else lever
        for board in items:
            try:
                rows=await collect(board)
                for item,external_id in rows:
                    store.add_job(Job(id=uid(),external_id=external_id,**item.model_dump()))
                report[source]+=len(rows)
            except Exception as exc:
                log.exception("Job board refresh failed for %s/%s",source,board)
                report["errors"].append({"source":source,"board":board,"error":str(exc)[:300]})
    report["configured_boards"]=boards
    return report

def scheduled_refresh(store:Store):
    asyncio.run(refresh(store))
