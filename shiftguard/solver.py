"""Deterministic bounded branch-and-bound assignment with explicit gaps."""
from collections import defaultdict
from datetime import timedelta
from .models import PlanRequest

def overlaps(a,b):
    return a.start < b.end and b.start < a.end

def solve(request: PlanRequest) -> dict:
    workers={w.id:w for w in request.workers}
    shifts={s.id:s for s in request.shifts}
    minutes={s.id:int((s.end-s.start).total_seconds()//60) for s in shifts.values()}
    rest=timedelta(minutes=request.min_rest_minutes)
    eligible={s.id:tuple(sorted(w.id for w in workers.values()
        if s.skill in w.skills and minutes[s.id]<=w.max_minutes
        and not any(overlaps(s,u) for u in w.unavailable))) for s in shifts.values()}
    slots=sorted((s.id,i) for s in shifts.values() for i in range(s.required))
    slots.sort(key=lambda slot:(len(eligible[slot[0]]),shifts[slot[0]].start,slot[0],slot[1]))
    assigned=defaultdict(list)
    loads={w:0 for w in workers}
    chosen=[]
    best=()
    best_score=(-1,0)
    nodes=0
    truncated=False

    def can_assign(wid,sid):
        s=shifts[sid]
        if loads[wid]+minutes[sid]>workers[wid].max_minutes:
            return False
        return all(s.end+rest<=other.start or other.end+rest<=s.start
                   for other in assigned[wid])
    def score(count):
        return count,-sum(v*v for v in loads.values())
    def choices(sid):
        return sorted((w for w in eligible[sid] if can_assign(w,sid)),
                      key=lambda w:(loads[w],w))
    def add(w,sid):
        assigned[w].append(shifts[sid])
        loads[w]+=minutes[sid]
    def remove(w,sid):
        assigned[w].pop()
        loads[w]-=minutes[sid]
    # Always obtain a valid incumbent, even if the search budget is exhausted.
    for sid,_ in slots:
        options=choices(sid)
        w=options[0] if options else None
        chosen.append(w)
        if w is not None:
            add(w,sid)
    best=tuple(chosen)
    best_score=score(sum(w is not None for w in chosen))
    for (sid,_),w in reversed(list(zip(slots,chosen))):
        if w is not None:
            remove(w,sid)
    chosen.clear()

    def search(index,count):
        nonlocal best,best_score,nodes,truncated
        if nodes>=request.node_limit:
            truncated=True
            return
        nodes+=1
        # Optimistic coverage (before dynamic constraints); safe upper bound.
        if count+sum(bool(eligible[sid]) for sid,_ in slots[index:])<best_score[0]:
            return
        if index==len(slots):
            candidate=score(count)
            if candidate>best_score:
                best_score=candidate
                best=tuple(chosen)
            return
        sid,slot=slots[index]
        options=choices(sid)
        # Slots for one shift are indistinguishable. Enumerate each combination once.
        previous=chosen[-1] if slot else None
        if slot:
            options=[] if previous is None else [w for w in options if w>previous]
        for wid in options+[None]:
            chosen.append(wid)
            if wid is not None:
                add(wid,sid)
            search(index+1,count+int(wid is not None))
            if wid is not None:
                remove(wid,sid)
            chosen.pop()
            if truncated:
                break
    search(0,0)
    output={sid:[] for sid in shifts}
    totals={wid:0 for wid in workers}
    for (sid,_),wid in zip(slots,best):
        if wid is not None:
            output[sid].append(wid)
            totals[wid]+=minutes[sid]
    return {"coverage":{"assigned":best_score[0],"required":len(slots),
                         "unfilled":len(slots)-best_score[0]},
            "optimality_proven":not truncated,"nodes_visited":nodes,
            "assignments":[{"shift_id":sid,"skill":s.skill,
                            "start":s.start.isoformat(),"end":s.end.isoformat(),
                            "workers":sorted(output[sid]),
                            "unfilled":s.required-len(output[sid]),
                            "eligible_before_rest_and_load":list(eligible[sid])}
                           for sid,s in sorted(shifts.items(),key=lambda x:(x[1].start,x[0]))],
            "workload_minutes":totals}
