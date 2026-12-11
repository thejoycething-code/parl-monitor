import sys,os,re,glob
sys.path[:0]=[sys.argv[1],sys.argv[2]]
from src.ingest import prov_nl as nl, prov_sk as sk, prov_qc as qc
from src.prov_fetch import pdf_text
os.makedirs("out",exist_ok=True)
for f in sorted(glob.glob("nl-*.htm")):
    raw=open(f,"rb").read(); t=nl.hansard_text(raw.decode("cp1252","replace") if b"charset=windows-1252" in raw.lower() else raw.decode("utf-8","replace"))
    cs=nl._calls(t); print(f,len(t),[(c[1],c[0].start()) for c in cs], [(d.get("yeas"),d.get("nays")) for d in nl.parse_hansard(t)[0]])
    marks=sorted({c[0].start() for c in cs}); spans=[]
    if not marks: marks=[m.start() for m in re.finditer(r"(?i)bells|division",t)]
    for m in marks:
        if spans and m-spans[-1][0]<2000: spans[-1][1]=m
        else: spans.append([m,m])
    o=open("out/"+f[:-4]+".txt","w")
    for a,b in spans:
        s=max(0,min(a-1200,len(t)-4000)); o.write("===== characters %d to %d of %d\n%s\n\n"%(s,s+4000 if b-a<1500 else b+2800,len(t),t[s:(s+4000 if b-a<1500 else b+2800)]))
    print(spans)
t=pdf_text(open("sk.pdf","rb").read());open("out/sk-2024-03-28-pdf_text.txt","w").write(t);print(len(t))
os.system("pdftotext -layout sk.pdf out/sk-2024-03-28-pdftotext-layout.txt")
raw=open("qc.pdf","rb").read()
body,frags,plain=qc.split_pv(raw)
b=[v for v in qc.parse_pv_body(body)];print([v.get("number") for v in b])
full=body+"\n=====ANNEX plain\n"+(plain or "")
o=open("out/qc-2010-05-12-vote-87.txt","w")
for m in re.finditer(r"Vote n\s*[°o]\s*87\b",full): s=max(0,m.start()-1200);o.write("===== %d of %d (annex starts at %d)\n%s\n\n"%(s,len(full),len(body),full[s:s+(6000 if s>len(body)-1200 else 4000)]))
o.write("\n===== annex as laid out: one visual line per row, cells split by |\n")
hit=False;lines=[]
for i,p in enumerate(frags):
    for y,it in qc._lines(p): lines.append("p%d "%i+" | ".join("%d:%s"%(x,c) for x,c in qc._cells(it)))
k=next((i for i,l in enumerate(lines) if re.search(r"n\s*°\s*87\b",l)),None);print("k",k,len(lines))
if k is not None:o.write("\n".join(lines[max(0,k-12):k+75]))
