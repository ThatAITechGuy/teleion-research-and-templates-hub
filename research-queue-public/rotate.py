"""Choose underexplored questions and revisit prior work without networking."""
import datetime as dt
import json
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parent
FIELDS = {'id','lane','question','search','source','variation','test','reject','output'}


def load(file=BASE/'questions.json'):
    rows = json.loads(file.read_text())
    if any(not FIELDS <= row.keys() or any(not isinstance(row[k], str) or not row[k].strip() for k in FIELDS) for row in rows):
        raise ValueError('Each question requires all nine text fields')
    for key in ('id','question'):
        if len(set(q[key].strip().casefold() for q in rows)) != len(rows):
            raise ValueError('Duplicate '+key)
    return rows


def select(tasks, events, today, count=4):
    """Cover different subjects before repeating a lane. Prefer overdue checks."""
    last = {e['id']:e for e in events}
    open_items = []
    for q in tasks:
        event = last.get(q['id'])
        if event and (event['state']=='retired' or event['due']>today):
            continue
        priority = (0, event['due']) if event else (1, '')
        open_items.append((priority,q))
    ordered = [q for _,q in sorted(open_items, key=lambda x:x[0])]
    picks = []
    # Preserve room for discovery if there is a backlog of rechecks.
    for prefix in ('T','M'):
        unseen = [q for q in ordered if q['id'].startswith(prefix) and q['id'] not in last]
        if unseen and len(picks)<count:
            picks.append(unseen[0])
    for diversify in (True, False):
        for q in ordered:
            if len(picks)>=count:
                return picks
            if q in picks or (diversify and q['lane'] in {x['lane'] for x in picks}):
                continue
            picks.append(q)
    return picks


if __name__=='__main__':
    history = [json.loads(line) for line in Path(sys.argv[1]).read_text().splitlines() if line.strip()] if len(sys.argv)>1 else []
    print(json.dumps(select(load(),history,dt.date.today().isoformat()),indent=2,ensure_ascii=False))
