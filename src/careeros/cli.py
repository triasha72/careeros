import argparse
from .store import Store
from .models import Achievement
from .matching import retrieve

def main():
    p=argparse.ArgumentParser(prog="careeros"); sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("init"); sub.add_parser("profile")
    q=sub.add_parser("search"); q.add_argument("query")
    args=p.parse_args(); s=Store()
    if args.command=="init": s.seed(); print(f"CareerOS initialized at {s.path}")
    elif args.command=="profile": print(s.profile().model_dump_json(indent=2))
    else:
        for a in retrieve(args.query,s.get_all("achievements",Achievement)):
            print(f"- {a.statement} [{', '.join(a.skills)}] — {'verified' if a.verified else 'needs review'}")
