# Counts the Clerk's roll calls in each stored Hansard text, read-only. Usage: python3 -I count.py <txt dir> <site-packages> <repo>
import re,glob,os,sys
TXT,SITE,REPO=sys.argv[1:4]
sys.path[:0]=[REPO]; sys.path.append(SITE)
from src.ingest import prov_pe as pe
CLERK=re.compile(r"(?m)^[ \t]*(?:Deputy |Acting |Assistant )?Clerk(?: Assistant)?(?: and Clerk of Committees)?[ \t]*(?:\([^)]*\))?:[ \t]*")
LABEL=re.compile(r"(?m)^[ \t]*(?:(?:Some|An) Hon\. Members?|Speaker|Madam Speaker|Deputy Speaker|Chair|Premier(?: [A-Z]\w+)?|Leader of the [A-Z]\w+(?: \w+)?|(?:Hon\. )?(?:Mr|Mrs|Ms|Dr)\. [A-Z][\w'’\-]+(?: [A-Z][\w'’\-]+)?|(?:Deputy |Acting )?Clerk[^:\n]{0,40})(?: \([^)]*\))?:")
BELL=re.compile(r"\[(?:The )?[Bb]ells? (?:were|was) rung\.?\]|ring\s+the\s+bells?",re.I)
ASK=re.compile(r"(?:please\s+)?(?:rise|stand)\b|voting\s+(?:against|for|in favour)",re.I)
HON=re.compile(r"\bhon\.\s+(?:Member|Minister|Premier|Leader|Government|Opposition|Deputy|Speaker|Attorney|Whip|Third|Official)",re.I)
def rolls(t):
    out=[]
    for m in CLERK.finditer(t):
        e=LABEL.search(t,m.end()); body=t[m.end():e.start() if e else m.end()+3000][:4000]
        body=re.sub(r"\n=====PAGE.*?\n.*HANSARD[^\n]*\n"," ",body)
        # a roll: opens with the members, straight after the Speaker's call to rise
        before=t[max(0,m.start()-500):m.start()]
        b=re.sub(r"\s+"," ",body).strip()
        n=len(HON.findall(b))
        if re.match(r"(?i)(?:the\s+)?hon\.",b) and (n>=3 or (n>=1 and ASK.search(before[-300:]))) and "moves," not in b[:200]:
            out.append((m.start(),m.end()+len(body),n,b))
    return out
tot={}
w=open(os.path.join(os.path.dirname(TXT.rstrip("/")),"rolls.tsv"),"w")
w.write("date\tdivisions_in_text\tclerk_roll_calls\tparse_votes\tsides_names\tbells\tfirst_roll_call_300\n")
for f in sorted(glob.glob(TXT+"/*.txt")):
    d=os.path.basename(f)[:10]; t=open(f).read(); rs=rolls(t); g=[]
    for r in rs:
        # a second side follows within a Speaker's one sentence
        if g and r[0]-g[-1][-1][1]<700 and not BELL.search(t[g[-1][-1][1]:r[0]]): g[-1].append(r)
        else: g.append([r])
    bells=len(re.findall(r"(?i)\[[^\]]*bells?[^\]]*\]",t))
    pv=len(pe.parse_votes(t))
    sides=";".join("+".join(str(x[2]) for x in k) for k in g)
    w.write("\t".join(map(str,[d,len(g),len(rs),pv,sides,bells,rs[0][3][:300] if rs else ""]))+"\n")
    for p in ("2010-14" if d<"2015" else "2020-22",):
        a=tot.setdefault(p,[0,0,0,0,0]); a[0]+=1; a[1]+=len(g); a[2]+=pv; a[3]+=bool(g); a[4]+=bells
    if g or bells: print(d,len(g),sides,"bells",bells,"parse",pv)
    if len(g)!=bells: print("    CHECK",[re.sub(r"\s+"," ",t[k[0][0]-250:k[0][0]+120]) for k in g] , [re.sub(r"\s+"," ",t[m.start()-150:m.end()+700]) for m in re.finditer(r"(?i)\[[^\]]*bells?[^\]]*\]",t)])
print(tot)
