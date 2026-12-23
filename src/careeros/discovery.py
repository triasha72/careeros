"""Configured daily public job board refresh."""
import asyncio, logging, os
from .collectors import ashby, greenhouse, lever
from .store import Store

log=logging.getLogger(__name__)

def configured_boards():
    return {"greenhouse":[x.strip() for x in os.getenv("CAREEROS_GREENHOUSE_BOARDS","").split(",") if x.strip()],"lever":[x.strip() for x in os.getenv("CAREEROS_LEVER_BOARDS","").split(",") if x.strip()],"ashby":[x.strip() for x in os.getenv("CAREEROS_ASHBY_BOARDS","").split(",") if x.strip()]}

async def refresh(store:Store):
    boards=configured_boards(); report={"greenhouse":0,"lever":0,"ashby":0,"errors":[]}
    for source,items in boards.items():
        collect={"greenhouse":greenhouse,"lever":lever,"ashby":ashby}[source]
        for board in items:
            try:
                rows=await collect(board)
                slug=board.strip().rstrip('/').split('/')[-1]
                store.sync_board(source,slug,rows)
                report[source]+=len(rows)
            except Exception as exc:
                log.exception("Job board refresh failed for %s/%s",source,board)
                report["errors"].append({"source":source,"board":board,"error":str(exc)[:300]})
    report["configured_boards"]=boards
    return report

def scheduled_refresh(store:Store):
    asyncio.run(refresh(store))
