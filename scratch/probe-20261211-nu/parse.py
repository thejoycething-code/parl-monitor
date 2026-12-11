import sys,sqlite3,collections
S="/private/tmp/claude-501/s/345248398311/scratchpad"
sys.path[:0]=[S+"/wt3"]; sys.path.append(sys.argv[1])
from src import db, prov_store as ps
from src.ingest import prov_nu as base, prov_nu_hansard as h, prov_nb_hansard as nb
from src.prov_fetch import pdf_text
raw=open(S+"/nuday/h.pdf","rb").read()
text=base.scanned_text(raw,pdf_text(raw)); open(S+"/nuday/h.txt","w").write(text)
conn=sqlite3.connect(":memory:"); conn.row_factory=sqlite3.Row; ps.ensure_schema(conn)
for l in open(S+"/nuday/nu.sql"):
    try: conn.execute(l)
    except Exception as e: print("sql",e); break
print("session",base.session_of(text)); cov=base.parse_cover(text)
print("SPEAKER",cov["speaker"]); 
for m in cov["members"]: print("  ",m["name"],"|",m["riding"])
class C: pass
c=C(); c.conn=conn
import types
turns=h.parse_day(text); res=h.resolver(c)
print("turns",len(turns),turns[0].keys())
for hint in (0,1):
    cnt=collections.Counter(); chair=0; ok=0
    for t in turns:
        if h._CHAIR.match(t["label"]): chair+=1; continue
        raw_=t.get("hint") if hint and t.get("hint") else t["label"]
        k,how=res.resolve(raw_,"2011-06-01",3)
        if k: ok+=1
        else: cnt[(t["label"],how)]+=1
    print("hint",hint,"chair",chair,"ok",ok); 
    for x in cnt.most_common(20): print("   ",x)
for r in conn.execute("select member_key,riding,start,end from prov_member_terms where legislature=3 order by 1"): print(tuple(r))
