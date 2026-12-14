"""Phase 1: independent statistical checks using Python statistics and SciPy."""
import json, math, pathlib, statistics, threading, http.server, socketserver
from scipy import stats
from playwright.sync_api import sync_playwright
OUT=pathlib.Path("qa-results"); OUT.mkdir(exist_ok=True)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=socketserver.TCPServer(("127.0.0.1",0),Quiet)
threading.Thread(target=server.serve_forever,daemon=True).start()
URL=f"http://127.0.0.1:{server.server_address[1]}"
results=[]
def check(file,case,fn):
    try:
        results.append(dict(file=file,case=case,status="pass",observations=fn()))
    except Exception as e:
        results.append(dict(file=file,case=case,status="fail",error=str(e) or type(e).__name__))
def close(actual,expected,tol,label):
    assert actual is not None and math.isfinite(actual) and abs(actual-expected)<=tol, f"{label}: actual={actual}, reference={expected}, tolerance={tol}"
def load(browser,file,ready):
    page=browser.new_page(viewport={"width":1366,"height":768})
    errors=[]
    page.on("pageerror",lambda exc:errors.append(str(exc)))
    page.goto(URL+"/"+file,wait_until="domcontentloaded",timeout=20000)
    page.wait_for_function(ready,timeout=15000)
    return page,errors
def no_errors(errors):
    assert not errors,str(errors)
    return {"errors":errors}
def descriptive(page,data,weights):
    r=page.evaluate("""([x,w])=>{let m=mean(x);return {mean:m,median:median(x),weighted:weightedMean(x,w),dev:sumDev(x,m),ss:sumSqDev(x,m),sd:sampleStdev(x),abs:sumAbsDev(x,m)}}""",[data,weights])
    m=statistics.mean(data)
    refs=dict(mean=m,median=statistics.median(data),weighted=sum(x*w for x,w in zip(data,weights))/sum(weights),dev=0,ss=sum((x-m)**2 for x in data),sd=statistics.stdev(data),abs=sum(abs(x-m) for x in data))
    for k,v in refs.items():close(r[k],v,1e-8*max(1,abs(v)),k)
    return r
def distribution(page,id,params,points,reference):
    r=page.evaluate("""([id,p,x])=>{const d=DISTS[id];return x.map(v=>({x:v,density:(d.type==='d'?d.pmf:d.pdf)(v,p),cdf:d.cdf(v,p)}))}""",[id,params,points])
    problems=[]
    for z in r:
        x=z["x"]
        for k,expected,tol in [("density",reference.pmf(x) if id in ("binomial","poisson") else reference.pdf(x),2e-6),("cdf",reference.cdf(x),2e-5)]:
            if z[k] is None or abs(z[k]-expected)>tol:
                problems.append(dict(x=x,quantity=k,actual=z[k],reference=float(expected),tolerance=tol))
    assert not problems,json.dumps(problems)
    return r
def interval_case(page,id,p,a,b,expected):
    r=page.evaluate("""([id,p,a,b])=>{const d=DISTS[id],r=d.xr(p);return {prob:calcProb(d,p,r[0],r[1],a,b),ends:endInfo(d,r[0],r[1],a,b)}}""",[id,p,a,b])
    close(r["prob"],expected,2e-5,"interval probability")
    return r
def standard_case(page,avg,n,values):
    page.locator("#tab-cmp").click()
    page.locator("#m-avg" if avg else "#m-one").click()
    for k,v in zip(["muA","sdA","xA","muB","sdB","xB","nn"],[*values,n]):
        page.locator("#"+k).evaluate("(el,v)=>{el.value=v;el.dispatchEvent(new Event('input',{bubbles:true}))}",v)
    d=page.evaluate("D()")
    k=math.sqrt(n) if avg else 1
    for j,letter in [(0,"A"),(3,"B")]:
        se=values[j+1]/k
        z=(values[j+2]-values[j])/se
        close(d["se"+letter],se,1e-9,"SE")
        close(d["z"+letter],z,1e-9,"z")
        close(float(page.locator("#v"+str(1 if letter=="A" else 2)).inner_text().replace("−","-")),z,.0051,"display z")
    return d
def area_case(page,z):
    page.locator("#tab-area").click()
    page.locator("#zr").evaluate("(el,v)=>{el.value=v;el.dispatchEvent(new Event('input',{bubbles:true}))}",z)
    middle=stats.norm.cdf(z)-stats.norm.cdf(-z)
    tail=stats.norm.sf(z)
    for selector,expected in [("#v2",middle),("#v3",tail)]:
        actual=float(page.locator(selector).inner_text().replace("%",""))/100
        close(actual,expected,.000051,selector)
    return {"z":z,"middle":middle,"tail":tail}
def lln_case(page,case,p,sequence):
    page.locator("#caseseg button").nth(case).click()
    if case!=1:
        page.locator("#p").evaluate("(e,p)=>{e.value=p;e.dispatchEvent(new Event('input'))}",p)
    page.locator("#reset").click()
    page.evaluate("""seq=>{let i=0;Math.random=()=>seq[i++%seq.length]}""",sequence)
    page.locator("#b100").click()
    values=[2+2*int(x*5) if case==1 else int(x<p) for x in sequence]
    expected=sum(values)*(100//len(sequence))
    mu=6 if case==1 else p
    for sel,v,tol in [("#s-n",100,0),("#s-h",expected,0),("#s-r",expected/100,.00051),("#s-d",expected-100*mu,.051)]:
        close(float(page.locator(sel).inner_text().replace(",","")),v,tol,sel)
    return {"n":100,"sum":expected,"mean":expected/100,"sum_error":expected-100*mu}
def clt_box(page,values,n):
    page.locator("#tab-box").click()
    page.locator("#b-five").click()
    for i,v in enumerate(values):
        page.locator("#bx"+str(i)).evaluate("(e,v)=>{e.value=v;e.dispatchEvent(new Event('change'))}",v)
    page.locator("#n").evaluate("(e,n)=>{e.value=n;e.dispatchEvent(new Event('change'))}",n)
    mu=statistics.mean(values)
    se=statistics.pstdev(values)/math.sqrt(n)
    txt=page.locator("#s-sd-t").inner_text()
    close(float(txt.rsplit("=",1)[1].strip().replace(",","")),se,.0051,"theoretical SE")
    page.evaluate("Math.random=()=>0.01")
    page.locator("#b100").click()
    close(float(page.locator("#s-mean").inner_text().replace(",","")),values[0],.0051,"sample means")
    close(float(page.locator("#s-sd").inner_text().replace(",","")),0,.0051,"sample means SD")
    assert page.locator("#s-cnt").inner_text()=="100"
    return {"mu":mu,"SE":se,"sample_mean":values[0]}

try:
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,args=["--no-sandbox"])
        file="mean-variability.html"
        page,errors=load(browser,file,"typeof mean==='function' && !!document.querySelector('#root')")
        for data,w in [([8,9,10,11,12],[1]*5),([2,6,10,14,18],[1,2,3,4,5]),([1,2,3,50000],[1,1,1,2]),([-5,-5,0,10],[4,2,1,1]),([7,7,7,7],[1,3,2,5])]:
            check(file,f"descriptive {data}",lambda data=data,w=w:descriptive(page,data,w))
        check(file,"browser errors",lambda:no_errors(errors))
        page.close()
        file="probability-distributions.html"
        page,errors=load(browser,file,"typeof DISTS!=='undefined'")
        cases=[
            ("normal",{"mu":10,"sigma":3},[1,7,10,13,19],stats.norm(10,3)),
            ("t",{"df":1},[-4,-1,0,1,4],stats.t(1)),
            ("t",{"df":5},[-4,-1,0,1,4],stats.t(5)),
            ("chisq",{"k":1},[.01,.1,1,3,10],stats.chi2(1)),
            ("chisq",{"k":5},[.1,1,5,10,20],stats.chi2(5)),
            ("f",{"d1":1,"d2":1},[.0001,.01,.1,1,5],stats.f(1,1)),
            ("f",{"d1":5,"d2":10},[.01,.1,1,3,5],stats.f(5,10)),
            ("exponential",{"lambda":2},[0,.1,.5,1,3],stats.expon(scale=.5)),
            ("beta",{"a":.5,"b":.5},[.0001,.01,.25,.5,.99,.9999],stats.beta(.5,.5)),
            ("beta",{"a":2,"b":3},[.01,.25,.5,.75,.99],stats.beta(2,3)),
            ("binomial",{"n":10,"p":.3},[0,1,3,5,10],stats.binom(10,.3)),
            ("binomial",{"n":50,"p":.95},[0,25,45,49,50],stats.binom(50,.95)),
            ("poisson",{"lambda":3},[0,1,3,5,15],stats.poisson(3)),
            ("poisson",{"lambda":20},[0,10,20,30,50],stats.poisson(20))]
        for id,params,points,ref in cases:
            check(file,f"{id} {params}",lambda id=id,params=params,points=points,ref=ref:distribution(page,id,params,points,ref))
        for id,p,a,b,expected in [
            ("normal",{"mu":0,"sigma":1},-1,1,stats.norm.cdf(1)-stats.norm.cdf(-1)),
            ("binomial",{"n":10,"p":.3},2,5,stats.binom.cdf(5,10,.3)-stats.binom.cdf(1,10,.3)),
            ("chisq",{"k":1},.01,1,stats.chi2.cdf(1,1)-stats.chi2.cdf(.01,1)),
            ("beta",{"a":.5,"b":.5},.1,.9,stats.beta.cdf(.9,.5,.5)-stats.beta.cdf(.1,.5,.5)),
            ("f",{"d1":1,"d2":1},0,5,1.0)]:
            check(file,f"{id} interval {a}..{b}",lambda id=id,p=p,a=a,b=b,expected=expected:interval_case(page,id,p,a,b,expected))
        check(file,"browser errors",lambda:no_errors(errors))
        page.close()
        file="standardization.html"
        page,errors=load(browser,file,"typeof D==='function' && typeof st!=='undefined'")
        for avg,n,v in [(False,25,[70,12,82,55,20,75]),(False,25,[70,5,78,55,25,88]),(True,25,[70,12,82,55,20,75]),(True,100,[70,10,68,55,20,59])]:
            check(file,f"z score avg={avg} n={n} {v}",lambda avg=avg,n=n,v=v:standard_case(page,avg,n,v))
        for z in [0,1,1.96,2,3,3.5]:
            check(file,f"central area z={z}",lambda z=z:area_case(page,z))
        check(file,"browser errors",lambda:no_errors(errors))
        page.close()
        file="law-of-large-numbers.html"
        page,errors=load(browser,file,"document.querySelectorAll('#caseseg button').length===5")
        for case,p,seq in [(0,.5,[.1,.2,.8,.9]),(0,.1,[.01,.02,.03,.9]),(1,0,[.01,.21,.41,.61,.81]),(3,.03,[.01,.02,.5,.9])]:
            check(file,f"deterministic draws {case}/{p}",lambda case=case,p=p,seq=seq:lln_case(page,case,p,seq))
        check(file,"browser errors",lambda:no_errors(errors))
        page.close()
        file="central-limit-theorem.html"
        page,errors=load(browser,file,"document.querySelectorAll('#popseg button').length===9")
        for vals,n in [([2,4,6,8,10],2),([1,3,5,7,9],5),([0,0,0,1,1],10),([7,7,7,7,7],2000)]:
            check(file,f"box {vals} n={n}",lambda vals=vals,n=n:clt_box(page,vals,n))
        check(file,"browser errors",lambda:no_errors(errors))
        page.close()
        browser.close()
finally:
    server.shutdown()
    (OUT/"model-report.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(results,ensure_ascii=False,indent=2))
    failed=sum(r["status"]=="fail" for r in results)
    print(f"MODEL QA: {len(results)} cases, {failed} failed.")
raise SystemExit(bool(failed) or len(results)!=47)
