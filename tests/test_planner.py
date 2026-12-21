import json
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from shiftguard.api import app
from shiftguard.models import PlanRequest
from shiftguard.solver import solve

def worker(id,skills=None,**kwargs):
    return {"id":id,"skills":skills or ["ward"],**kwargs}
def shift(id,start="2027-01-01T07:00:00Z",end="2027-01-01T19:00:00Z",required=1,skill="ward"):
    return dict(id=id,start=start,end=end,required=required,skill=skill)
def plan(workers,shifts,**kwargs):
    return solve(PlanRequest(workers=workers,shifts=shifts,**kwargs))

class PlanningTests(unittest.TestCase):
    def test_coverage_and_no_double_booking(self):
        result=plan([worker("a"),worker("b")],[shift("one",required=2),shift("two")])
        self.assertEqual(result["coverage"],{"assigned":2,"required":3,"unfilled":1})
        self.assertEqual(sum(result["workload_minutes"].values()),1440)
    def test_leave_and_skill(self):
        result=plan([worker("a",unavailable=[{"start":"2027-01-01T06:00Z","end":"2027-01-01T20:00Z"}]),
                     worker("b",["icu"])],[shift("one")])
        self.assertEqual(result["coverage"]["unfilled"],1)
    def test_rest(self):
        result=plan([worker("a"),worker("b")],[shift("one"),shift("two","2027-01-01T19:00Z","2027-01-02T07:00Z")])
        self.assertEqual(result["coverage"]["assigned"],2)
        self.assertEqual(set(result["workload_minutes"].values()),{720})
    def test_max_workload(self):
        result=plan([worker("a",max_minutes=720)],[shift("one"),shift("two","2027-01-03T07:00Z","2027-01-03T19:00Z")])
        self.assertEqual(result["coverage"]["assigned"],1)
    def test_fairness(self):
        result=plan([worker("a"),worker("b")],[shift("one"),shift("two","2027-01-03T07:00Z","2027-01-03T19:00Z")])
        self.assertEqual(result["workload_minutes"],{"a":720,"b":720})
    def test_reallocation_beats_greedy(self):
        res=plan([worker("a",["ward","icu"]),worker("b")],[shift("ward"),shift("icu",skill="icu")])
        self.assertEqual(res["coverage"]["assigned"],2)
    def test_limit_honest(self):
        result=plan([worker(str(i)) for i in range(8)],[shift("one",required=8)],node_limit=100)
        self.assertEqual(result["coverage"]["assigned"],8)
        self.assertFalse(result["optimality_proven"])
    def test_endpoint_and_schema(self):
        c=TestClient(app); example=json.loads(Path("examples/plan.json").read_text())
        r=c.post("/api/v1/plan",json=example)
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json()["coverage"]["required"],7)
        self.assertEqual(c.get("/").status_code,200)
        self.assertEqual(c.get("/openapi.json").status_code,200)
        example["workers"].append(example["workers"][0])
        self.assertEqual(c.post("/api/v1/plan",json=example).status_code,422)
    def test_naive_timestamp_rejected(self):
        with self.assertRaises(ValueError):
            PlanRequest(workers=[worker("a")],shifts=[shift("s","2027-01-01T07:00","2027-01-01T19:00")])
if __name__=="__main__":
    unittest.main()
