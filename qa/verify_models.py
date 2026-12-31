"""Phase 1: independent statistical checks using Python statistics and SciPy."""
import json, math, pathlib, statistics, threading, http.server, socketserver
from scipy import stats
from playwright.sync_api import sync_playwright
from scope import selected_topics, report_dir
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=report_dir(ROOT); OUT.mkdir(parents=True,exist_ok=True)
topics=selected_topics(ROOT)
expected_files={p.name for p in ROOT.glob("*.html") if p.name!="index.html"}
if topics is not None:
    expected_files={name for name in expected_files if pathlib.Path(name).stem in topics}
if not expected_files:
    raise SystemExit("Empty model selection")
def wanted(file):
    return file in expected_files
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
def mean_controls(page):
    def press(label):
        page.get_by_role("button",name=label,exact=True).click(timeout=3000)
    def stats():
        return page.locator("#stats").inner_text()
    for label in ["95명","편차 표시","편차합 확인","제곱합 실험","현재값 기록"]:
        press(label)
    assert page.get_by_role("button",name="포물선 공개").is_disabled()
    press("103명")
    press("현재값 기록")
    press("포물선 공개")
    assert "최소 대비 +160" in stats()
    page.locator("#controls input[type=number]").fill("99")
    assert "최소 대비 +0" in stats()
    press("초기화")
    assert "제곱합" not in stats()
    press("2 평균과 중앙값")
    assert page.locator("#values span").all_text_contents()==list(map(str,[78,84,91,95,99,100,103,106,110,124]))
    press("124 → 300")
    assert page.locator("#values .last").inner_text()=="300"
    press("평균으로")
    assert "평균 116.6" in stats() and "중앙값 99.5" in stats()
    press("7명 사례")
    press("180 → 50,000")
    press("평균으로")
    assert "a = 7,247.143" in stats()
    press("3 가중평균")
    press("120 강조")
    press("두 배")
    assert "가중평균 110" in stats()
    assert not page.get_by_role("button",name="모두 0",exact=True).count()
    for field in page.locator("#controls input[type=number]").all():
        field.fill("0")
    assert "정의되지 않음" in stats()
    press("4 분산과 표준편차")
    for label in ["편차 표시","정사각형 보기","분산 계산","제곱근 계산"]:
        press(label)
    assert "10 ÷ 5 = 2" in page.locator("#compare .chosen").inner_text()
    press("표본 (n−1)")
    assert "10 ÷ 4 = 2.5" in page.locator("#compare .chosen").inner_text()
    def sample():
        return list(map(float,page.locator("#values span").all_text_contents()))
    previous=sample()
    for _ in range(4):
        press("무작위 추출")
        xs=sample()
        assert xs!=previous and len(set(xs))==5 and min(xs)>=8 and max(xs)<=12 and sum(xs)==50
        previous=xs
        for i,ref in enumerate([statistics.pvariance(xs),statistics.variance(xs)]):
            row=page.locator("#compare tr").nth(i+1).locator("td").all_text_contents()
            close(float(row[1].split("=")[1]),ref,0.00051,"draw variance")
            close(float(row[2]),math.sqrt(ref),0.00051,"draw sd")
    press("5 평균이 같아도 다르다")
    assert sample()==xs
    press("무작위 추출")
    assert sample()!=xs
    press("기본 자료")
    assert "B 분산 32" in stats()
    for k in [2,3]:
        press(f"{k}배")
        assert f"B 분산 {2*k*k} " in stats()
    press("0배")
    assert "B 분산 0 / 표준편차 0" in stats()
    return "prediction, reset, outlier, weights, variance, spread"

def mean_discovery(page):
    r=page.evaluate("""()=>{
      const xs=VISITOR_DATA
      return [xs.length, mean(xs), ...[95,99,103].flatMap(a=>[sumDev(xs,a),sumSqDev(xs,a)]),
              varianceOf([2,4,6]),varianceOf([2,4,6],true),varianceOf([7,7,7]),
              weightedMean(POS2,[1,1,1,1,6]),weightedMean(POS2,[2,2,2,2,12]),
              ...[99,99.5,100].map(a=>sumAbsDev(xs,a)),weightedMean(POS2,[0,0,0,0,0])]
    }""")
    assert r[-1] is None
    for actual,ref in zip(r[:-1],[10,99,40,1718,0,1558,-40,1718,8/3,4,0,110,110,96,96,96]):
        close(actual,ref,1e-9,"mean discovery")
    return r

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
    prob=page.evaluate("([id,p,a,b])=>probability({id,p},a,b)",[id,p,a,b])
    close(prob,expected,2e-5,"interval probability")
    return {"prob":prob}

def distribution_controls(page):
    def enter(key,value):
        el=page.locator(f'[id="{key}"]')
        el.fill(str(value))
        el.press("Tab")
    def result():
        return page.inner_text("#readout")
    assert page.input_value('[id="0_sigmaR"]')=="1"
    assert "68.27%" in result()
    enter("b",2)
    enter("a",0)
    assert "47.72%" in result() and "법칙" not in result()
    enter("a",-2)
    assert "95.45%" in result() and "95% 법칙" in result()
    for bad in [0,-1]:
        enter("0_sigma",bad)
        assert page.evaluate("single.normal.p.sigma")==1
    enter("0_sigma",0.8)
    enter("a",-0.8)
    enter("b",0.8)
    page.get_by_text("기준 곡선 저장").click()
    enter("0_sigma",1.8)
    assert "34.33%" in result() and "68.27%" in result()
    page.select_option("#mode","2")
    enter("0_mu",3)
    assert "95.45%" in result()
    page.select_option("#mode","1")
    assert "68.27%" in result()
    page.click("#tab-compare")
    assert result().count("법칙")==1
    enter("1_mu",0)
    assert result().count("법칙")==2
    page.select_option("#dist1","binomial")
    assert page.locator("#chart svg").count()==2
    page.click("#cdf")
    assert page.locator("#chart svg").count()==1
    page.click("#tab-binomial")
    assert "80.33%" in result() and "법칙" not in result()
    page.select_option("#extra","f")
    page.locator('#bounds input[type=checkbox]').check()
    assert "100.00%" in result()
    return {"intervals":"fixed, standardized, shifted, mixed, infinite"}

def shape_case(page):
    import statistics
    for xs in [[0,0,0,4], [20,30,30,40,40,40,50,50,50,60,60,70],
               [20,20,20,20,30,30,30,40,40,50,70,100]]:
        result=page.evaluate("xs=>transform(xs)",xs)
        mu,sd=statistics.mean(xs),statistics.pstdev(xs)
        close(result["mu"],mu,1e-12,"mean")
        close(result["sd"],sd,1e-12,"population SD")
        z=result["z"]
        close(statistics.mean(z),0,1e-12,"z mean")
        close(statistics.pstdev(z),1,1e-12,"z SD")
        close(result["skew"],stats.skew(xs),1e-12,"skew")
        for x,v in zip(xs,z):
            close(v,(x-mu)/sd,1e-12,"point")
            assert xs.count(x)==z.count(v)
    page.click("#tab-shape")
    page.select_option("#sample",index=1)
    page.click("#steps button:nth-child(2)")
    assert "10.83" in page.inner_text("#calc")
    page.click("#steps button:last-child")
    assert "2/12" in page.inner_text("#rank")
    assert "32.07%" in page.inner_text("#model")
    assert "[0.04, 0.90] 안에 3개" in page.inner_text("#after")
    assert page.locator(".strip .chosen").count()==2
    page.select_option("#sample",index=2)
    assert page.is_disabled("#steps button:last-child")
    assert page.evaluate("transform([4,4]).z===null")
    page.click("#reset")
    assert page.evaluate("step===0 && st.tab==='cmp' && st.n===25 && D().xA===82")
    return result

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
def lln_ui_regression(browser):
    """Replay a fixed initial 60 draws in both versions; decode actual plotted paths."""
    import subprocess
    baseline=subprocess.check_output(["git","show","f4e38a795dfbddfd3876039c9fadb1de8e407565:law-of-large-numbers.html"],cwd=ROOT,text=True)
    fixed=[1]*26+[0]*34
    rows=[]
    # Capture the actual canvas path passed to stroke(), not a duplicate model.
    init="""(() => {
      let i=0; Math.random=()=>i++%60<26?.1:.9;
      const P=CanvasRenderingContext2D.prototype;
      for(const k of ['beginPath','moveTo','lineTo','clearRect','stroke']){
        const original=P[k];
        P[k]=function(...a){
          if(k==='clearRect') this.canvas._paths=[];
          if(k==='beginPath') this._points=[];
          if(k==='moveTo'||k==='lineTo') (this._points ||= []).push(a);
          if(k==='stroke'&&this._points&&this.canvas._paths) this.canvas._paths.push(this._points.slice());
          return original.apply(this,a);
        };
      }
    })()"""
    for old in [True,False]:
      version="before" if old else "after"
      for w,h in [(1366,768),(1440,900),(760,850),(390,844)]:
        page=browser.new_page(viewport={"width":900 if w==760 else w,"height":h},device_scale_factor=1)
        errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
        page.add_init_script(init)
        if old:
          page.route("**/lln-baseline.html",lambda route:route.fulfill(body=baseline,content_type="text/html"))
        source=URL+("/lln-baseline.html" if old else "/law-of-large-numbers.html")
        try:
          if w==760:
            page.goto(URL,wait_until="domcontentloaded")
            page.set_content("""<style>body{margin:0}</style><script>window.msg=[];addEventListener('message',e=>{if(e.origin===location.origin&&e.source===document.querySelector('iframe').contentWindow&&e.data?.type==='econviz-height'){msg.push(e.data.h);document.querySelector('iframe').style.height=e.data.h+'px'}})</script><iframe width="760" height="850" style="border:0"></iframe>""")
            page.locator("iframe").evaluate("(e,u)=>e.src=u",source)
            frame=page.frame_locator("iframe")
            frame.locator("#s-r").wait_for()
            f=page.frames[-1]
          else:
            page.goto(source,wait_until="domcontentloaded");f=page
          f.wait_for_function("document.querySelector('#s-n')?.textContent==='60'")
          # Allow the font, layout and iframe-height handshake to settle.
          page.wait_for_timeout(500)
          assert f.inner_text("#s-h")=="26"
          close(float(f.inner_text("#s-r")),26/60,.000051,"initial cumulative ratio")
          close(float(f.inner_text("#s-d")),-4,0,"initial count difference")
          actual=f.evaluate("""()=>['c2','c3','c4'].map(id=>{
            const e=document.getElementById(id),d=e.getContext('2d').getTransform().a;
            return {w:e.width/d,h:e.height/d,paths:e._paths.filter(a=>a.length===60)};
          })""")
          cumulative=0;counts=[]
          for v in fixed:
            cumulative+=v;counts.append(cumulative)
          mx=max(10,max(abs(v-(i+1)*.5) for i,v in enumerate(counts)),1.1*math.sqrt(60*.25))*1.12
          for k,ch in enumerate(actual):
            assert len(ch["paths"])==1, str([k,len(ch["paths"])])
            L,R,T,B=(60,ch["w"]-16,16,ch["h"]-27) if old else (66,ch["w"]-10,38,ch["h"]-25)
            for i,(x,y) in enumerate(ch["paths"][0]):
              n=i+1;count=counts[i]
              value=(B-y)/(B-T)
              expected=(count/n if k==0 else (.5+(count/n-.5)) if k==1 else .5+(count-n*.5)/(2*mx))
              close(value,expected,1e-9,"normalized graph ordinate")
              close((x-L)/(R-L),math.log10(n)/math.log10(60),1e-9,"log axis")
          for mode in ["compact","detail"]:
            if mode=="detail":
              f.click("#compact-toggle");page.wait_for_timeout(300)
            row=f.evaluate("""()=>{const rect=id=>{let r=document.getElementById(id).getBoundingClientRect();return [Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height),Math.round(r.bottom)]};return {height:Math.ceil(document.body.getBoundingClientRect().bottom),width:document.documentElement.scrollWidth,play:rect('play'),c1:rect('c1'),c2:rect('c2'),c3:rect('c3'),c4:rect('c4'),controls:document.querySelectorAll('button,input').length}}""")
            rows.append(dict(version=version,viewport=w,mode=mode,**row))
            if not old:
              assert row["width"]<=w+3,str(row)
              if mode=="compact" and w>=760:
                assert row["play"][4]<=h and row["c2"][4]<=h,str(row)
            page.screenshot(path=str(OUT/f"lln-{version}-{w}-{mode}.png"),full_page=True)
          f.click("#compact-toggle")
          if w==760:
            assert page.evaluate("msg.length>0"),"height message missing"
          if not old:
            for case,p in enumerate([.5,6,1/6,.03,.42]):
              f.locator("#caseseg button").nth(case).click()
              f.click("#reset")
              f.evaluate("()=>{let i=0;Math.random=()=>[.01,.21,.41,.61,.81][i++%5]}")
              f.click("#one");f.click("#b100");f.click("#b500");f.click("#b1000")
              assert int(f.inner_text("#s-n").replace(",",""))==1601
              seq=[.01,.21,.41,.61,.81];vals=[(2+2*int(x*5)) if case==1 else int(x<p) for x in seq]
              expected=sum(vals)*320+vals[0]
              close(float(f.inner_text("#s-h").replace(",","")),expected,0,"all batch controls")
              close(float(f.inner_text("#s-r")),expected/1601,.00051,"batch mean")
              f.click("#reset")
              for speed in range(3):
                f.locator("#spd button").nth(speed).click()
                f.click("#play");page.wait_for_timeout(60);f.click("#play")
                n=int(f.inner_text("#s-n").replace(",",""));assert n>0
                page.wait_for_timeout(70);assert int(f.inner_text("#s-n").replace(",",""))==n
                f.click("#play");page.wait_for_timeout(50);f.click("#reset")
                page.wait_for_timeout(80);assert f.inner_text("#s-n")=="0" and "▶" in f.inner_text("#play")
              if case==1:page.screenshot(path=str(OUT/f"lln-life-{w}.png"),full_page=True)
          assert not errors,str(errors)
        finally:page.close()
    (OUT/"lln-before-after.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf-8")
    return {"ratio":26/60,"count_error":-4,"ratio_error":-1/15,"layouts":rows}

def clt_compare(page):
    snap=lambda: page.evaluate("cltSnapshot()")
    page.evaluate("""() => {
        let seed=912;
        window.draws=[];
        Math.random=()=>{seed=seed*16807%2147483647;draws.push(seed/2147483647);return draws.at(-1)};
    }""")
    for selector in ["#init","#tab-box","#b-five"]:
        page.click(selector)
    assert page.inner_text("#s-sd")=="—"
    values=[2,4,6,8,10]
    assert snap()["mu"]==6
    close(snap()["sd"]**2,8,1e-12,"population variance")
    page.click("#one")
    page.wait_for_function("cltSnapshot().means.length===1")
    first=snap()
    assert page.inner_text("#s-sd")=="—"
    close(first["means"][0],statistics.mean(first["last"]["v"]),1e-12,"one point")
    page.click("#ten")
    ten=snap()
    page.click("#thousand")
    end=snap()
    assert len(ten["means"])==10 and end["means"][:10]==ten["means"]
    assert end["se"]==ten["se"] and sum(end["counts"])==1000
    raw=[values[int(x*5)] for x in page.evaluate("draws.splice(0)")]
    assert len(raw)==10000
    assert end["means"]==[statistics.mean(raw[i:i+10]) for i in range(0,len(raw),10)]
    page.click("#compare")
    page.click("#ten")
    before=snap()["rows"]
    page.click("#thousand")
    rows=snap()["rows"]
    raw=[values[int(x*5)] for x in page.evaluate("draws")]
    for j,n in enumerate([1,5,30]):
        row=rows[j]
        close(row["se"],math.sqrt(8/n),1e-12,"SE")
        assert row["means"][:10]==before[j]["means"]
        assert row["se"]==before[j]["se"]
        cut=sum([1,5,30][:j])
        data=raw[10*cut:10*(cut+n)]+raw[360+990*cut:360+990*(cut+n)]
        ref=[statistics.mean(data[i:i+n]) for i in range(0,len(data),n)]
        assert ref==row["means"]
        counts=[0]*25
        for i in range(0,len(data),n):
            counts[(sum(data[i:i+n])-n)*5//(2*n)]+=1
        assert row["freq"]==counts
        label=page.locator("#charts article").nth(j).inner_text()
        close(float(label.split("표준편차 ")[1].split()[0]),statistics.stdev(ref),.000051,"empirical SD")
    page.click("#single")
    assert snap()["means"]==end["means"]
    page.locator("#npre button").nth(1).click()
    assert not snap()["means"]
    page.click("#tab-dist")
    page.click("#compare")
    for idx in [0,6]:
        page.locator("#popseg button").nth(idx).click()
        assert all(not r["means"] for r in snap()["rows"])
        page.click("#thousand")
        for r in snap()["rows"]:
            assert sum(r["freq"])==sum(0<=x<=[30000,26000][idx==6] for x in r["means"])
            close(r["last"]["m"],statistics.mean(r["last"]["v"]),1e-9,"skewed mean")
    return {"SE":[r["se"] for r in rows],"K":1000}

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

def ci_critical(page,n,lv,known):
    actual=page.evaluate("([n,lv,k])=>VIEWS.box.critical(lv,n,k)",[n,lv,known])
    ref=(stats.norm if known else stats.t(n-1)).ppf((1+lv/100)/2)
    close(actual,ref,2e-6,"critical")
    return {"critical":actual}
def ci_coverage(page):
    page.evaluate("showView('box')")
    page.evaluate("""()=>{let i=0;Math.random=()=>[0,.999][i++%2]}""")
    page.locator("#b-new").click()
    page.locator("#n").evaluate("e=>{e.value=2;e.dispatchEvent(new Event('change'))}")
    page.locator("#sgseg button").nth(0).click()
    for _ in range(13):page.locator("#burst").click()
    page.locator("#b-open").click()
    assert page.locator("#s-cnt").inner_text()=="650"
    assert page.locator("#s-hit").inner_text()=="650"
    assert page.locator("#s-rate").inner_text()=="100.0%"
    # All draws identical: zero-width t interval has mu at both endpoints.
    page.evaluate("Math.random=()=>0.5")
    page.locator("#b-new").click()
    page.locator("#burst").click()
    page.locator("#b-open").click()
    assert page.locator("#s-hit").inner_text()=="50"
    page.locator("#one").click()
    page.locator("#clearLab").click()
    page.wait_for_timeout(1050)
    assert page.locator("#s-cnt").inner_text()=="0"
    page.locator("#n").fill("10")
    page.evaluate("""()=>{let seed=55;Math.random=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296)}""")
    page.locator("#b-new").click()
    page.evaluate("()=>{for(let i=0;i<13;i++)document.querySelector('#burst').click()}")
    assert page.locator("#s-rate").inner_text()=="—"
    assert page.locator("#t-mu").inner_text()=="?"
    page.locator("#b-open").click()
    seed=55
    def uniform():
        nonlocal seed
        seed=(1664525*seed+1013904223)%(2**32)
        return seed/(2**32)
    box=[math.floor(8.5+34*uniform()) for _ in range(12)]
    samples=[[box[int(12*uniform())] for _ in range(10)] for _ in range(650)]
    for known in (True,False):
        page.locator("#sgseg button").nth(int(known)).click()
        for idx,level in enumerate((90,95,99)):
            page.locator("#lvseg button").nth(idx).click()
            c=(stats.norm if known else stats.t(9)).ppf((1+level/100)/2)
            hits=sum(abs(statistics.mean(v)-statistics.mean(box))<=c*
                     (statistics.pstdev(box) if known else statistics.stdev(v))/math.sqrt(10) for v in samples)
            assert page.locator("#s-hit").inner_text()==str(hits)
            assert page.locator("#s-cnt").inner_text()=="650"
    page.locator("#b-open").click()
    assert page.locator("#s-rate").inner_text()=="—"
    page.locator("#n").fill("25")
    assert page.locator("#s-cnt").inner_text()=="0"
    for lv,known,half in [(90,True,4.935),(95,True,5.880),(99,True,7.727),(95,False,6.192)]:
        c=page.evaluate("([l,k])=>VIEWS.box.critical(l,25,k)",[lv,known])
        close(c*15/5,half,0.00051,"CI half width")
    return {"count":650,"hits":650,"recomputed":6}
def ht_set(page,k,v):
    page.locator('[data-i="'+k+'"]').evaluate("(e,v)=>{if(e.type==='checkbox')e.checked=v;else e.value=v;e.dispatchEvent(new Event('change'));e.dispatchEvent(new Event('input'))}",v)
def ht_read(page,k):
    return page.evaluate("k=>document.getElementById('app').__sim[k]",k)
def ht_coin(page,n,obs,two):
    page.locator('[data-tab="t1"]').click()
    page.locator(f'[data-seg="1n"] [data-v="{n}"]').click()
    ht_set(page,"1obs",obs)
    ht_set(page,"1two",two)
    r=ht_read(page,"s1")
    ref=stats.binom(n,.5)
    expected=ref.sf(obs-1) if obs>=n/2 else ref.cdf(obs)
    if two:expected=min(1,2*expected)
    close(r["exact"],expected,1e-8,"binomial tail")
    return r
def ht_steps(page):
    page.click('[data-tab="t2"]')
    page.click('[data-pre="bat"]')
    for i in range(6):
        page.click(f'[data-step="{i}"]')
        assert page.is_visible('[data-o="2p"]') == (i>=3)
    for n in (100,400,900,100):
        ht_set(page,"2n",n)
        assert float(page.input_value('[data-i="mean"]')) == 80
        assert abs(ht_read(page,"s2")["p"]-stats.norm.sf(5*math.sqrt(n)/30))<1e-7
    ht_set(page,"mean",79.98)
    assert abs(ht_read(page,"s2")["p"]-stats.norm.sf(1.66))<1e-7
    for key,bad in [("2sd",0),("2n",1)]:
        ht_set(page,key,bad)
        assert ht_read(page,"s2")["se"]==3
    page.click('[data-pre="life"]')
    assert abs(ht_read(page,"s2")["p"]-2*stats.t.sf(3,24))<1e-7

def ht_mean(page,known,n,direction,alpha):
    page.locator('[data-tab="t2"]').click()
    page.locator('[data-pre="bat"]').click()
    ht_set(page,"2known",known)
    ht_set(page,"2n",n)
    page.locator(f'[data-seg="2dir"] [data-v="{direction}"]').click()
    page.locator(f'[data-seg="2alpha"] [data-v="{alpha}"]').click()
    x=float(page.locator('[data-i="2x"]').input_value())
    r=ht_read(page,"s2")
    se=30/math.sqrt(n);z=(x-75)/se
    dist=stats.norm if known else stats.t(n-1)
    p=dist.sf(z) if direction=="right" else dist.cdf(z) if direction=="left" else 2*dist.sf(abs(z))
    c=dist.ppf(1-alpha/(2 if direction=="two" else 1))
    for k,v in [("se",se),("st",z),("p",p),("crit",c),("lo",x-dist.ppf(1-alpha/2)*se),("hi",x+dist.ppf(1-alpha/2)*se)]:
        close(r[k],v,2e-5,k)
    assert r["rej"]==(p<=alpha)
    return r
def ht_two(page,s1,s2,n,n2,mode):
    page.locator('[data-tab="t3"]').click()
    page.locator(f'[data-seg="3var"] [data-v="{mode}"]').click()
    ht_set(page,"3s1",s1);ht_set(page,"3s2",s2);ht_set(page,"3n",n);ht_set(page,"3n2",n2)
    r=ht_read(page,"s3")
    a=s1*s1/n;b=s2*s2/n2
    sp2=((n-1)*s1*s1+(n2-1)*s2*s2)/(n+n2-2)
    se=math.sqrt(sp2*(1/n+1/n2) if mode=="equal" else a+b)
    df=n+n2-2 if mode=="equal" else (a+b)**2/(a*a/(n-1)+b*b/(n2-1))
    t=10/se;c=stats.t.ppf(.975,df)
    for k,v in [("se",se),("df",df),("t",t),("p",2*stats.t.sf(t,df)),("lo",10-c*se),("hi",10+c*se)]:close(r[k],v,2e-6,k)
    assert r["variance"]==mode
    return r
def ht_power(page,n,alpha,mu):
    page.locator('[data-tab="t4"]').click()
    ht_set(page,"4n",n);ht_set(page,"4mu1",mu)
    page.locator(f'[data-seg="4alpha"] [data-v="{alpha}"]').click()
    r=ht_read(page,"s4")
    se=30/math.sqrt(n);c=75+stats.norm.ppf(1-alpha)*se
    for k,v in [("se",se),("crit",c),("beta",stats.norm.cdf((c-mu)/se)),("power",stats.norm.sf((c-mu)/se))]:close(r[k],v,2e-6,k)
    return r

def api(page,expr):
    return page.evaluate("()=>{const a=document.getElementById('app').__sim;return ("+expr+")}")
def ols_ref(X,y):
    import numpy as np
    X=np.asarray(X,float);y=np.asarray(y,float)
    b=np.linalg.lstsq(X,y,rcond=None)[0];e=y-X@b
    sse=float(e@e);cov=sse/(len(y)-X.shape[1])*np.linalg.inv(X.T@X)
    return b,e,sse,np.sqrt(np.diag(cov))
def reg_sample(page,n):
    page.locator('[data-tab="t1"]').click()
    page.locator(f'[data-seg="1n"] [data-v="{n}"]').click()
    api(page,"a.run1(1)")
    c=api(page,"a.S1.cur")
    b,e,sse,se=ols_ref([[1,x] for x in c["xs"]],c["ys"])
    t=stats.t.ppf(.975,n-2)
    for k,v in [("a",b[0]),("b",b[1]),("se",se[1]),("t",b[1]/se[1]),("lo",b[1]-t*se[1]),("hi",b[1]+t*se[1])]:close(c[k],v,2e-6,k)
    close(c["p"],2*stats.t.sf(abs(c["t"]),n-2),1e-8,"two-sided p")
    fixture=api(page,"a.inference(2,1,12)")
    close(fixture["p"],2*stats.t.sf(2,10),1e-8,"reference p")
    assert fixture["lo"]<0<fixture["hi"] and api(page,"a.inference(2,0,12)") is None
    page.locator('[data-seg="step"] [data-v="3"]').click()
    assert api(page,"a.S1.cur")==c
    if n==400:
        page.locator('[data-seg="1beta"] [data-v="0"]').click()
        page.locator('[data-run="1000"]').click()
        page.locator("#save").click()
        page.locator('[data-v="narrow"]').click()
        page.locator('[data-run="1000"]').click()
        assert page.locator("#previous").is_visible() and api(page,"a.S1.reps")==1000
        close(api(page,"a.seTheory()"),316*math.sqrt(12/400)/15,1e-8,"narrow")
        page.evaluate("""() => {const rand=Math.random;try{Math.random=()=>0.5;document.getElementById('app').__sim.run1(1)}finally{Math.random=rand}}""")
        assert api(page,"a.S1.reps")==0
    return {"n":n,"slope":c["b"],"se":c["se"]}
def reg_dummy(page,key):
    api(page,f"a.preset('{key}')")
    d=api(page,"a.data()");r=api(page,"a.S2")
    X=[[1,x]+([z] if key!="one" else [])+([z*x] if key=="int" else []) for x,z in zip(d["x"],d["d"])]
    b,e,sse,se=ols_ref(X,d["y"])
    for k,v in zip(["b0","b1","b3","b4"],b):close(r[k],v,1e-8,k)
    close(api(page,"a.sse2()"),sse,1e-6,"SSE")
    return {"SSE":sse}
def residual_case(page,x,y):
    page.locator('[data-tab="t2"]').click()
    ht_set(page,"2x",x);ht_set(page,"2y",y)
    d=api(page,"a.data()");xs=d["x"]+[x];ys=d["y"]+[y]
    b,e,sse,se=ols_ref([[1,z] for z in xs],ys)
    h=1/len(xs)+(x-statistics.mean(xs))**2/sum((z-statistics.mean(xs))**2 for z in xs)
    r=api(page,"a.calc2()")
    for k,v in [("a",b[0]),("b",b[1]),("se",se[1]),("h",h),("z",e[-1]/math.sqrt(sse/(len(xs)-2)*(1-h))),("r2",1-sse/sum((z-statistics.mean(ys))**2 for z in ys))]:close(r[k],v,1e-7,k)
    return {"leverage":h,"standardized_residual":r["z"]}
def influence_case(page):
    toy=api(page,"a.ols([0,1,2],[0,4,2])")
    assert (toy["b"],toy["a"],toy["res"])==(1,1,[-1,2,-1])
    middle=api(page,"a.refit([0,1,2],[0,4,2],1)")
    assert (middle["b"],middle["a"])==(1,0)
    for x in ("[1,2]","[1,1,2]"):
        assert api(page,f"a.refit({x},[1,2,3].slice(0,{x}.length),{x}.length-1).error")
    page.click('[data-pt=out]')
    original=api(page,"a.calc2()")
    assert max(range(101),key=lambda i:abs(original["res"][i]))==100
    slopes=[]
    for i in [100,49]:
        page.select_option('#id2',index=i)
        page.click('#omit')
        assert page.locator(f'[data-pane=t2] canvas[data-id="{i+1}"]').count()==2
        state=api(page,"a.S2")
        xs,ys=[state[k][:i]+state[k][i+1:] for k in ("xs","ys")]
        b,e,_,_=ols_ref([[1,z] for z in xs],ys)
        fit=api(page,"a.calc2()")
        for u,v in zip([fit["a"],fit["b"]]+fit["res"],[*b,*e],strict=True):
            close(u,v,1e-7,"exclusion")
        slopes.append(fit["b"])
        page.click('#restore')
        assert api(page,"a.calc2()")==original
    page.click('[data-pt=lev]')
    page.fill('#ny','1700')
    close(api(page,"a.calc2().b"),9.8936170212766,1e-7,"move")
    page.click('#omit')
    close(api(page,"a.calc2().b"),15,1e-7,"omit")
    page.click('#omit')
    close(api(page,"a.calc2().b"),9.8936170212766,1e-7,"include")
    return {"omitted_slopes":slopes}

def estimator_case(page):
    page.click('[data-tab=t4]')
    page.click('[data-run4="100"]')
    c=api(page,"a.S4.cur")
    x,y=c["xs"],c["ys"]
    points=sorted(zip(x,y),key=lambda p:p[0])
    def slope(p,q):
        return (q[1]-p[1])/(q[0]-p[0])
    means=[list(map(statistics.mean,zip(*group))) for group in (points[:50],points[50:])]
    for alt,v in [('mean',slope(*means)),('ends',slope(points[0],points[-1]))]:
        page.click(f'[data-seg="4alt"] [data-v="{alt}"]')
        close(c['bm' if alt=='mean' else 'be'],v,1e-7,alt)
        close(float(page.inner_text('[data-o="4b2"]').replace('−','-')),v,.005001,alt)
    close(c["f"]["b"],stats.linregress(x,y).slope,1e-7,"OLS")
    return {"ols":c["f"]["b"],"means":c["bm"],"ends":c["be"]}

def collinear_case(page,rho):
    api(page,f"a.setRho({rho})");api(page,"a.run3(1)")
    c=api(page,"a.S3.cur")
    b,e,sse,se=ols_ref([[1,x,z] for x,z in zip(c["a"],c["s"])],c["y"])
    for k,v in [("ba",b[1]),("bs",b[2]),("sea",se[1]),("ses",se[2]),("vif",1/(1-statistics.correlation(c["a"],c["s"])**2))]:close(c[k],v,1e-6,k)
    return {"vif":c["vif"]}
def polynomial_case(page,d):
    import numpy as np
    s=api(page,"a.S1");r=s["res"][d-1]
    X=np.vander((np.array(s["xt"])-30)/30,d+1,increasing=True)
    V=np.vander((np.array(s["xv"])-30)/30,d+1,increasing=True)
    b=np.linalg.lstsq(X,s["yt"],rcond=None)[0]
    for k,v in [("tr",np.sqrt(np.mean((X@b-s["yt"])**2))),("va",np.sqrt(np.mean((V@b-s["yv"])**2)))]:close(r[k],v,1e-5,k)
    return {"train":r["tr"],"validation":r["va"]}
def validation_case(page,k):
    import numpy as np
    d=api(page,"a.data()");s=api(page,"a.S2");r=s["res"][k]
    X=np.array([[1,x,z,w,w*x]+s["J"][i][:k] for i,(x,z,w) in enumerate(zip(d["x"],d["a"],d["d"]))]);y=np.array(d["y"])
    tr=s["tr"];va=s["va"];b=np.linalg.lstsq(X[tr],y[tr],rcond=None)[0]
    for key,idx in [("tr",tr),("va",va)]:close(r[key],np.sqrt(np.mean((X[idx]@b-y[idx])**2)),1e-5,key)
    return {"train":r["tr"],"validation":r["va"]}
def validation_edges(page):
    close(api(page,"a.rmse([[1],[1]],[3,4],[0])"),math.sqrt(12.5),1e-12,"RMSE")
    assert api(page,"a.pct(0,0)")=="해당 없음"
    for scores,t in [([.2,.4,.6,.8],.5),([.2,.4,.6,.8],.4),([.4]*4,.4),([.4]*4,.41)]:
        actual=[0,1,0,1]
        flags=list(zip(actual,[int(x>=t) for x in scores]))
        expected={key:flags.count(pair) for key,pair in zip(["TP","TN","FP","FN"],[(1,1),(0,0),(0,1),(1,0)])}
        expr=f"a.counts([0,1,2,3],{scores},{t},[0,1,0,1].map(c=>({{c}})))"
        assert api(page,expr)==expected
        assert api(page,f"a.loss({expr},1,5)")==sum(5 if y else 1 for y,z in flags if y!=z)
    snapshot="[a.S1.xt,a.S1.yt,a.S1.xv,a.S1.yv,a.S2.tr,a.S2.va,a.S2.J,a.data()]"
    original=api(page,snapshot)
    for i in range(1,5):
        page.locator(f'[data-tab="t{i}"]').click()
        page.locator('input[type=range]:visible').last.press("End")
        assert api(page,snapshot)==original
    assert "해당 없음" in page.locator('[data-o="4pr"]').inner_text()
    page.locator("#reset").click()
    assert api(page,"[a.S1.d,a.S2.k,a.S3.dep,a.S4.thr,a.S4.fp,a.S4.fn]")==[1,0,1,.5,3,50]
    assert api(page,snapshot)==original
    for depth in range(1,7):
        for split,key in [("train","tr"),("valid","va")]:
            d=original[-1]
            tree=api(page,f"a.S3.res[{depth-1}].tree")
            def correct(i):
                node=tree
                while not node["leaf"]:
                    x=d["raw"][i]["xy"[node["f"]]]
                    node=node["left" if x<=node["thr"] else "right"]
                return (2*node["pos"]>=node["n"])==d["raw"][i]["c"]
            close(api(page,f"a.S3.res[{depth-1}].{key}"),sum(map(correct,d[split]))/len(d[split]),1e-12,key)
    return "RMSE, ties, loss, sample stability, reset and six tree depths"

def classification_case(page,t):
    d=api(page,"a.data()");c=dict(TP=0,FP=0,FN=0,TN=0)
    for i in d["valid"]:
        actual=d["raw"][i]["c"];pred=d["scores"][i]>=t
        c[("T" if actual==pred else "F")+("P" if pred else "N")]+=1
    r=api(page,f"a.conf({t})");assert r==c,(r,c)
    return c
def threshold_cost(page,fp,fn):
    api(page,"a.show('t4')");api(page,f"a.cost({fp},{fn})")
    d=api(page,"a.data()")
    costs=[]
    for k in range(1,100):
        t=k/100
        costs.append(sum(fp if not d["raw"][i]["c"] and d["scores"][i]>=t else fn if d["raw"][i]["c"] and d["scores"][i]<t else 0 for i in d["valid"]))
    best=[k/100 for k,v in enumerate(costs,1) if v==min(costs)]
    shown=page.locator('[data-o="4best"]').inner_text()
    actual=[]
    for part in shown.split(" / "):
        bounds=[float(x) for x in part.split(" ~ ")]
        actual.extend(k/100 for k in range(round(bounds[0]*100),round(bounds[-1]*100)+1))
    assert actual==best,(actual,best)
    close(float(page.locator('[data-o="4min"]').inner_text().replace(",","")),min(costs),0,"minimum cost")
    return {"best":best,"cost":min(costs)}

try:
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,args=["--no-sandbox"])
        file="growth-compounding.html"
        if wanted(file):
            def growth_checks():
                page,errors=load(browser,file,"typeof model==='function' && !!document.querySelector('polyline')")
                for rs in [[10,-10],[25,-20],[-20,25],[0,0],[-50,100],[-51,100],[-100],[4.25,-8,13]]:
                    for k in [1,2]:
                        actual=page.evaluate("([r,k])=>model(r,k)",[rs,k])
                        if min(rs)*k < -100:
                            assert actual is None
                            continue
                        for i,value in enumerate(actual["values"]):
                            target=100*math.prod(1+k*r/100 for r in rs[:i])
                            close(value,target,1e-9,"asset")
                        close(actual["mean"],statistics.mean(rs)*k,1e-9,"arithmetic")
                        geo=100*math.expm1(statistics.mean(math.log1p(k*r/100) for r in rs)) if target else -100
                        close(actual["geo"],geo,1e-9,"geometric")
                assert page.evaluate("model([])===null")
                for w,h in [(1366,768),(1440,900),(760,850),(390,844)]:
                    page.set_viewport_size({"width":w,"height":h})
                    def click(selector):
                        page.locator(selector).click()
                    def fill(i,r):
                        page.locator("#days input").nth(i).fill(str(r))
                    assert "-0.5013%" in page.inner_text("#metrics")
                    click("#add")
                    fill(2,"")
                    assert not page.inner_text("#metrics"), (page.evaluate("rates"),errors,page.inner_text("#metrics"))
                    click("#remove")
                    click("nav button:nth-child(2)")
                    for d,expected in [(0,"100"),(25,"93.75")]:
                        page.fill("#amount",str(d))
                        page.press("#amount","Enter")
                        assert page.input_value("#spread")==str(d) and expected in page.inner_text("#metrics")
                    click("nav button:nth-child(3)")
                    assert page.locator("tbody tr:last-child td").all_inner_texts()[-2:]==["99","96"]
                    assert "-2%" in page.inner_text("#metrics")
                    page.screenshot(path=OUT/f"growth-daily-{w}.png",full_page=True)
                    fill(0,-50)
                    fill(1,100)
                    assert "전액 손실" in page.inner_text("#warning")
                    fill(0,-51)
                    assert "범위 밖" in page.inner_text("#warning")
                    fill(0,-100)
                    assert "기초자산 전액 손실" in page.inner_text("#warning")
                    click("nav button:nth-child(4)")
                    page.screenshot(path=OUT/f"growth-paths-{w}.png",full_page=True)
                    for first in ["150","60"]:
                        assert page.locator("tbody tr:first-child td:last-child").inner_text()==first
                        assert page.locator("tbody tr:last-child td").all_inner_texts()[-2:]==["100","90"]
                        click("#flip")
                    for key in ["detail","large","large","detail","reset"]:
                        click(f'[data-ui="{key}"]')
                    assert page.input_value("#amount")=="10" and page.locator("#days input").first.input_value()=="10"
                    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                page.close()
                return no_errors(errors)
            check(file,"Compound paths, daily reset, loss boundaries and four layouts",growth_checks)
        file="difference-in-differences.html"
        if wanted(file):
            page,errors=load(browser,file,"typeof model==='function' && !!document.querySelector('#g')")
            def did_checks():
                # Independent reference from the change in the between-group gap.
                cases=[[a,b,c,d,g] for a,c in [(300,260),(100,80)]
                       for b in [a-40,a+11,a+40,a+80] for d in [c-20,c+20,c+60]
                       for g in [-40,-13,0,10,40]]
                rows=page.evaluate("cases=>cases.map(args=>model(...args))",cases)
                for (a,b,c,d,g),row in zip(cases,rows):
                    diff=(b-d)-(a-c)
                    assert row==dict(train=b-a,other=d-c,post=b-d,estimate=d+a-c,did=diff,
                                     untrained=d+a-c+g,effect=diff-g,bias=g),row
                return {"exact":len(rows)}
            check(file,"DID gap identity and bias",did_checks)
            def did_ui():
                def enter(k,v):
                    field=page.locator('#'+k+'n')
                    field.fill(str(v))
                    field.press("Enter")
                    assert page.input_value('#'+k)==str(v)
                def values():
                    return page.locator('#stats b').all_text_contents()
                page.click('#next')
                assert values()==['+60','+20','+80']
                page.click('#next')
                assert values()==['+80','320','+40']
                for v,expected in [(320,'0'),(310,'−10'),(360,'+40')]:
                    enter('t',v)
                    assert values()[-1]==expected
                page.click('#next')
                assert page.is_disabled('#t') and page.is_disabled('#cn')
                for g,e in [(0,'+40'),(10,'+30'),(-10,'+50')]:
                    enter('g',g)
                    assert values()==['+40',e,('+' if g>0 else '')+str(g).replace('-','−')]
                page.click('[data-ui=reset]')
                page.select_option('#sample',index=1)
                page.click('#next')
                assert values()==['+40','+20','+40']
                page.click('#next')
                assert values()==['+40','120','+20']
                page.click('#next')
                enter('g',10)
                assert values()==['+20','+10','+10']
                page.click('[data-ui=reset]')
                assert values()==['+60'] and page.input_value('#g')=='0'
                return no_errors(errors)
            check(file,"DID lesson, controls and reset",did_ui)
            page.close()
        file="causal-inference.html"
        if wanted(file):
            page,errors=load(browser,file,"typeof evaluate==='function' && !!document.querySelector('#extras table')")
            def causal_checks():
                from itertools import combinations
                names="ABCDEFGH"
                y0=[240,280,320,360,480,520,560,600]
                ids=["".join(c) for c in combinations(names,4)]
                for het in (False,True):
                    sims=page.evaluate("([ids,h])=>ids.map(s=>evaluate(s,h))",[ids,het])
                    effects=[60]*4+[100]*4 if het else [80]*8
                    for group,m in zip(ids,sims):
                        a=[i for i in range(8) if names[i] in group]
                        obs=[v+(effects[i] if i in a else 0) for i,v in enumerate(y0)]
                        assert [r['y'] for r in m['rows']]==obs
                        d=sum(v*(1 if i in a else -1) for i,v in enumerate(obs))/4
                        att=sum(effects[i] for i in a)/4
                        assert (m['d'],m['att'],m['bias'],m['ate'])==(d,att,d-att,80)
                    assert statistics.mean(m['d'] for m in sims)==80
                assert page.evaluate("()=>[0,1,2].map(selected)")==['DFGH','ABCE','ADEH']
                assert page.evaluate("()=>adjust(evaluate('DFGH',true).rows).value")==170
                for c in (300,700,500):
                    z=page.evaluate("c=>decompose([{t:true,y1:600,y0:500},{t:false,y0:c}])",c)
                    assert [z['d'],z['att'],z['bias']]==[600-c,100,500-c]
                assert page.evaluate("()=>[true,false].every(t=>decompose([{t}])===null)")
                return "140 allocations, exact"
            check(file,"potential outcomes and decomposition",causal_checks)
            def causal_ui():
                page.click('#next')
                assert page.locator('#extras').inner_text().count('?')==16
                assert page.locator('#extras .data .seen').count()==8
                page.click('#reveal')
                assert '510' in page.inner_text('#stats')
                assert page.locator('#extras .data .hiddenVal').count()==8 and '△ 360' in page.inner_text('#extras')
                page.click('#next')
                assert '△ 510' in page.inner_text('#extras')
                assert page.evaluate("()=>people.every(r=>propensity(r,0)===-propensity(r,1))")
                page.select_option('#rule','1')
                assert '△ 330' in page.inner_text('#extras') and '● 510' in page.inner_text('#extras')
                assert '410 − 510 = −100' in page.inner_text('#note')
                page.select_option('#rule','0')
                page.select_option('#effect',index=1)
                page.click('#adjust')
                assert '170' in page.inner_text('#extras')
                page.select_option('#rule','1')
                assert '−110' in page.inner_text('#stats')
                page.click('nav button:last-child')
                page.click('#many')
                assert page.evaluate("()=>historyD.length===1000 && new Set(last).size===4 && historyD.at(-1)===evaluate(last,true).d")
                page.click('[data-ui=reset]')
                assert page.evaluate("()=>!historyD.length && !hetero && !openAnswer && step===0")
                no_errors(errors)
                return "reveal, adjustment, randomization, reset"
            check(file,"causal controls",causal_ui)
            page.close()
        file="sampling-bias.html"
        if wanted(file):
            page,errors=load(browser,file,"typeof draw==='function' && !!document.querySelector('#plot rect')")
            def verify_survey(k,n):
                d=page.evaluate("([k,n])=>draw(k,n,generator(492))",[k,n])
                a=d["got"]
                contact=d["contact"]
                cap=[[375000,375000,125000,125000],[125000]*4,[75000,75000,100000,100000],
                     [0,250000,125000,125000],[375000,375000,0,0]][k]
                assert sum(a)==n and all(0<=x<=y for x,y in zip(a,cap))
                if k==2:
                    assert sum(contact)>n
                    assert all(0<=c-x<=y for c,x,y in zip(contact,a,[300000,300000,25000,25000]))
                else:
                    assert a==contact
                import numpy as np
                vals=np.repeat([140,260,340,460],a)
                close(d["mean"],float(vals.mean()),1e-9,"raw mean")
                if k==4:
                    assert d["post"] is None and d["groups"][1] is None
                else:
                    close(d["post"],float((3*vals[vals<300].mean()+vals[vals>300].mean())/4),1e-9,"post")
                if n==1000000:
                    assert a==cap and d["mean"]==250
                return dict(counts=a,mean=d["mean"],post=d["post"])
            for k,n in [(0,100),(0,1000000),(1,5000),(2,5000),(2,350000),(3,5000),(4,5000)]:
                check(file,f"actual income records {k}/{n}",lambda k=k,n=n:verify_survey(k,n))
            def reference_survey():
                pop,sample,missing=page.evaluate("""()=>[[8,0,2,0],[5,0,5,0],[0,0,4,0]].map(a=>estimate(a,[100,100,300,300],.8))""")
                assert pop["mean"]==140 and sample["mean"]==200 and sample["post"]==140
                assert missing["post"] is None and missing["groups"][0] is None
                assert page.evaluate("""()=>{try{draw(2,350001,generator(1));return false}catch(e){return e instanceof RangeError}}""")
                return sample
            check(file,"80/20, missing A, capacity",reference_survey)
            def compare_survey():
                page.click("nav button:nth-child(3)")
                page.click("#many")
                for v,s in page.evaluate("series.map(v=>[v,stats(v)])"):
                    assert len(v)==300
                    close(s["bias"],statistics.mean(v)-250,1e-9,"bias")
                    close(s["sd"],statistics.stdev(v),1e-9,"sd")
                page.click("nav button:nth-child(4)")
                page.select_option("#scenario",index=2)
                assert "보정 불가" in page.inner_text("#metrics")
                page.click("[data-ui=reset]")
                assert page.evaluate("tab===0 && round===0 && !repeat && series[0].length===1")
                return no_errors(errors)
            check(file,"paired experiment and reset",compare_survey)
            page.close()
        file="least-squares.html"
        if wanted(file):
            page,errors=load(browser,file,"typeof fit==='function'")
            def verify_fit(xs,ys):
                import numpy as np
                actual=page.evaluate("p=>fit(...p)",[xs,ys])
                if len(set(xs))==1:
                    assert actual["b"] is None and actual["a"] is None
                    return "unidentified slope"
                design=np.column_stack([np.ones(len(xs)),xs])
                a,b=np.linalg.lstsq(design,ys,rcond=None)[0]
                e=ys-design@[a,b]
                sst=sum((v-statistics.mean(ys))**2 for v in ys)
                for name,value in dict(a=a,b=b,sst=sst,sse=e@e,explained=sst-e@e).items():
                    close(actual[name],value,1e-8,name)
                for u,v in zip(actual["e"],e,strict=True):
                    close(u,v,1e-9,"residual")
                close(sum(actual["e"]),0,1e-9,"sum e")
                close(np.dot(actual["e"],xs),0,1e-8,"sum xe")
                if sst:
                    close(actual["r2"],1-e@e/sst,1e-12,"R²")
                else:
                    assert actual["r2"] is None
                return actual
            for xs,ys in [([1,2,3],[2,2,5]),([2,2,2],[1,2,4]),([2,4,7],[5,5,5]),
                          ([1,4,7],[5,-1,-7]),([-7,0,1,19],[22,0,9,4]),
                          (list(range(5,41,5)),[1700,1960,1710,2140,1900,2300,2040,2250])]:
                check(file,f"OLS {xs} {ys}",lambda:verify_fit(xs,ys))

            def explore_lines():
                def enter(key,value):
                    page.fill("#"+key,str(value))
                    page.press("#"+key,"Enter")
                tabs=page.locator("nav button")
                def metrics():return page.inner_text("#metrics")
                def saved():return page.locator("#list button:enabled").all_inner_texts()
                assert "359,400" in metrics() and "M" in page.text_content("#scatter")
                for i in (1,2,3):
                    tabs.nth(i).click()
                    assert page.is_visible("#gate") and not page.is_visible("#split")
                    page.click("#gate button[value=back]")
                    assert "13.761905" not in page.inner_text("body")
                assert not saved() and not page.is_visible("#curve")
                page.uncheck("#boxes")
                assert not page.is_visible("#squares")
                page.check("#boxes")
                page.uncheck("#lines")
                assert page.locator('#scatter line[stroke="#b64c08"]').count()==0
                page.check("#lines")
                enter("bn",10)
                assert not saved() and page.input_value("#an")=="1775"
                assert "175,400" in metrics() and "15,625" in page.inner_text("#example")
                page.check("#showCurve")
                assert page.locator("#curve circle").count()==1
                for b in (10,10,14,16,13.8,-6):
                    enter("bn",b)
                    page.click("#save")
                    if b==10: assert len(saved())==1
                assert len(saved())==3 and all(v in row for v,row in zip(["160,542","160,600","165,800"],saved()))
                page.click("#mean")
                page.locator("#list button").nth(2).click()
                assert page.input_value("#bn")=="16"
                page.click("#reveal")
                assert page.input_value("#bn")=="13.8" and "1위 후보" in page.inner_text("#note")
                assert page.locator("#curve circle").count()==2
                assert "13.761905" in page.inner_text("#note") and "160,540.4762" in page.inner_text("#note")
                tabs.nth(1).click()
                assert "211.96" in metrics() and "141.66" in metrics() and "70.3" in metrics()
                for val in ("359,400","160,540.48","44,925","20,067.56","55.33%","33.17%"):
                    assert val in page.inner_text("#stats")
                for i,y in enumerate([1700,1960,1710,2140,1900,2300,2040,2250]):
                    page.locator("#shops button").nth(i).click()
                    err=y-(1690.357142857143+(i+1)*5*289/21)
                    assert f"{err:.2f}".rstrip("0").rstrip(".") in page.inner_text("#errors")
                    assert page.locator('#scatter circle[fill="#b64c08"],#olsPlot circle[fill="#b64c08"]').count()==2
                tabs.nth(2).click()
                assert "1,965.6만 원" in metrics() and "0.5533" in metrics()
                assert page.is_visible("#split") and not page.is_visible("#scale")
                tabs.nth(3).click()
                assert not page.is_visible("#split")
                import numpy as np
                xs=np.arange(5,41,5)
                ys=np.array([1700,1960,1710,2140,1900,2300,2040,2250])
                def geometry():
                    return page.evaluate("""Array.from(document.querySelectorAll('#scatter line,#scatter circle'),
                        e=>['cx','cy','x1','y1','x2','y2'].map(a=>e.getAttribute(a)))""")
                initial=geometry()
                for k in (1,10,0.01):
                    for q in (1,10,0.01):
                        page.select_option("#scale",str(k))
                        page.select_option("#yscale",str(q))
                        a,b=np.linalg.lstsq(np.column_stack([np.ones(8),xs*k]),ys*q,rcond=None)[0]
                        e=ys*q-(a+b*xs*k)
                        actual=page.evaluate("v=>converted(...v)",[k,q,20])
                        for key,value in dict(a=a,b=b,pred=a+b*20*k,sse=e@e,rmse=np.sqrt(e@e/8)).items():
                            close(actual[key],value,1e-7,key)
                        assert geometry()==initial
                        assert page.locator("#unitTable .changed").count()==int(q!=1)+int(k!=q)
                        cells=page.locator("#unitTable tbody tr td:last-child").all_text_contents()
                        for val,truth in zip(cells[1:4],(a,b,1-e@e/sum((ys*q-ys.mean()*q)**2))):
                            close(float(val.replace(",","")),truth,0.000051,"display")
                        assert "1,965.6만 원" in page.inner_text("#note")
                enter("xn",40)
                assert "0.4백만 원" in page.inner_text("#unitTable")
                tabs.nth(2).click()
                assert "359,400" in page.inner_text("#split")
                page.click('[data-ui="reset"]')
                assert page.input_value("#scale")==page.input_value("#yscale")=="1"
                assert page.input_value("#xn")=="20"
                assert not saved() and not page.is_checked("#showCurve")
                assert page.input_value("#bn")=="0" and page.input_value("#mode")=="auto"
                page.select_option("#mode","fixed")
                enter("an",2000)
                page.click("#reveal")
                assert "318,458.3333" in page.inner_text("#note") and "160,540.4762" in page.inner_text("#note")
                close(page.evaluate("minimum().b"),17/6,1e-12,"fixed minimum")
                for a,b in [(1400,-6),(2150,26)]:
                    enter("an",a)
                    enter("bn",b)
                    truth=sum((v-a-b*u)**2 for u,v in zip(range(5,41,5),[1700,1960,1710,2140,1900,2300,2040,2250]))
                    assert f"{truth:,}" in metrics()
                enter("an",1690)
                enter("bn",13.8)
                page.click("#save")
                page.click("#mean")
                page.locator("#list button").first.click()
                assert page.input_value("#mode")=="fixed" and float(page.input_value("#an"))==1690
                assert page.input_value("#bn")=="13.8" and "13.761905" not in page.inner_text("body")
                tabs.nth(1).click()
                page.click("#confirmOLS")
                page.wait_for_selector("#stats")
                tabs.nth(2).click()
                assert "160,540.48" in page.inner_text("#split")
                return no_errors(errors)
            check(file,"exploration, fixed minimum, boundaries, units and reset",explore_lines)
            page.close()
        file="correlation.html"
        if wanted(file):
            page,errors=load(browser,file,"typeof model==='function'")
            def verify_pairs(rows):
                result=page.evaluate("rows=>model(rows)",rows)
                n=len(rows)
                if n<2:
                    assert result["cov"] is None and result["r"] is None
                    return {"n":n}
                x,y=zip(*rows)
                # Pairwise differences avoid reusing the lab's centered sum formula.
                cov=sum((x[i]-x[j])*(y[i]-y[j]) for i in range(n) for j in range(i))/(n*(n-1))
                close(result["cov"],cov,1e-9,"covariance")
                if min(statistics.stdev(x),statistics.stdev(y))==0:
                    assert result["r"] is None
                else:
                    close(result["r"],float(stats.pearsonr(x,y)[0]),1e-12,"Pearson r")
                no_errors(errors)
                return {"cov":cov,"r":result["r"]}
            for name,rows in [
                ("linear",[[1,2],[2,4],[3,6]]),
                ("scale",[[1,200],[2,400],[3,600]]),
                ("negative",[[1,-2],[2,-4],[3,-6]]),
                ("quadratic",[[x,x*x] for x in range(-2,3)]),
                ("constant x",[[2,1],[2,7]]),("constant y",[[2,1],[4,1]]),
                ("single",[[2,1]]),("empty",[]),
                ("asymmetric",[[-3,4],[5,-9],[1,11],[4,60]])]:
                check(file,name,lambda rows=rows:verify_pairs(rows))
            def correlation_controls():
                a,b=page.evaluate("[original,other]")
                close(verify_pairs(a)["r"],verify_pairs(b)["r"],1e-12,"same raw r")
                assert a!=b
                page.locator("nav button").nth(1).click()
                page.fill("#y","60000")
                page.press("#y","Enter")
                for button in page.locator("#steps button").all():
                    button.click()
                rows=page.evaluate("rows")
                assert rows[4]==[5,60000]
                verify_pairs(rows)
                products=[(x-4.5)*(y-48750) for x,y in rows]
                assert page.evaluate("model(rows).parts.map(p=>p.product)")==products
                assert "46,428.5714" in page.inner_text("#metrics")
                page.click("[data-ui=reset]")
                page.locator("nav button").nth(2).click()
                page.locator("#currency button").last.click()
                assert page.inner_text("#more").count("0.7381")==2
                assert "4.4286" in page.inner_text("#more")
                return no_errors(errors)
            check(file,"raw pairs, moved products and units",correlation_controls)
            page.close()
        file="data-distribution.html"
        if wanted(file):
            page,errors=load(browser,file,"typeof model==='function'")
            def histogram_case(a,start,w,k,p):
                result=page.evaluate("args=>model(...args)",[a,start,w,k,p])
                edges=[start+i*w for i in range(k+1)]
                reference=[sum(l<=x<r or (i==k-1 and x==r) for x in a)
                           for i,(l,r) in enumerate(zip(edges,edges[1:]))]
                bins=result["bins"]
                assert [b["f"] for b in bins]==reference and sum(reference)==len(a)
                for b,f in zip(bins,reference):
                    close(b["d"],f/(w*len(a)),1e-12,"density")
                close(sum(b["d"]*w for b in bins),1,1e-12,"area")
                close(result["mean"],statistics.mean(a),1e-12,"mean")
                assert result["median"]==statistics.median(a)
                steps=[[x,sum(v<=x for v in a)/len(a)] for x in sorted(set(a))]
                assert result["cdf"]==steps and steps[-1][1]==1
                assert result["q"]==next(x for x,y in steps if y>=p/100)
                no_errors(errors)
                return reference
            sample=[-8,-6,-5,-4,-3,-2,-1,0,1,2,3,4,5,6,8]
            for args in [([0,1,2,3,4],0,2,2,50),([-2,-2,-2],-4,2,4,100),
                         ([-4,-2,-2,0,4],-4,2,4,1),(sample,-20,5,8,75),
                         (sample,-20,10,4,50),(sample[:-1]+[16],-16,4,10,95),
                         ([-16]+sample[1:],-16,8,5,10)]:
                check(file,str(args),lambda args=args:histogram_case(*args))
            page.close()
        file="mean-variability.html"
        if wanted(file):
            page,errors=load(browser,file,"typeof mean==='function' && !!document.querySelector('#root')")
            for data,w in [([8,9,10,11,12],[1]*5),([2,6,10,14,18],[1,2,3,4,5]),([1,2,3,50000],[1,1,1,2]),([-5,-5,0,10],[4,2,1,1]),([7,7,7,7],[1,3,2,5])]:
                check(file,f"descriptive {data}",lambda data=data,w=w:descriptive(page,data,w))
            # Keep the six-report contract used by the scoped workflow.
            def mean_lab_checks():
                numeric = mean_discovery(page)
                interaction = mean_controls(page)
                no_errors(errors)
                return dict(numeric=numeric, interaction=interaction, browser_errors=[])
            check(file,"mean discovery, controls and browser errors",mean_lab_checks)
            page.close()
        file="probability-distributions.html"
        if wanted(file):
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
            check(file,"interval controls",lambda:distribution_controls(page))
            for id,p,a,b,expected in [
                ("normal",{"mu":0,"sigma":1},-1,1,stats.norm.cdf(1)-stats.norm.cdf(-1)),
                ("binomial",{"n":10,"p":.3},2,5,stats.binom.cdf(5,10,.3)-stats.binom.cdf(1,10,.3)),
                ("chisq",{"k":1},.01,1,stats.chi2.cdf(1,1)-stats.chi2.cdf(.01,1)),
                ("beta",{"a":.5,"b":.5},.1,.9,stats.beta.cdf(.9,.5,.5)-stats.beta.cdf(.1,.5,.5)),
                ("f",{"d1":1,"d2":1},0,5,stats.f.cdf(5,1,1))]:
                check(file,f"{id} interval {a}..{b}",lambda id=id,p=p,a=a,b=b,expected=expected:interval_case(page,id,p,a,b,expected))
            check(file,"browser errors",lambda:no_errors(errors))
            page.close()
        file="standardization.html"
        if wanted(file):
            page,errors=load(browser,file,"typeof D==='function' && typeof st!=='undefined'")
            check(file,"shape, ties, intervals and zero SD",lambda:shape_case(page))
            for avg,n,v in [(False,25,[70,12,82,55,20,75]),(False,25,[70,5,78,55,25,88]),(True,25,[70,12,82,55,20,75]),(True,100,[70,10,68,55,20,59])]:
                check(file,f"z score avg={avg} n={n} {v}",lambda avg=avg,n=n,v=v:standard_case(page,avg,n,v))
            for z in [0,1,1.96,2,3,3.5]:
                check(file,f"central area z={z}",lambda z=z:area_case(page,z))
            check(file,"browser errors",lambda:no_errors(errors))
            page.close()
        file="law-of-large-numbers.html"
        if wanted(file):
            page,errors=load(browser,file,"document.querySelectorAll('#caseseg button').length===5")
            for case,p,seq in [(0,.5,[.1,.2,.8,.9]),(0,.1,[.01,.02,.03,.9]),(1,0,[.01,.21,.41,.61,.81]),(3,.03,[.01,.02,.5,.9])]:
                check(file,f"deterministic draws {case}/{p}",lambda case=case,p=p,seq=seq:lln_case(page,case,p,seq))
            check(file,"browser errors",lambda:no_errors(errors))
            page.close()
            check(file,"UI-only replay, canvas coordinate and control regression",lambda:lln_ui_regression(browser))
        file="central-limit-theorem.html"
        if wanted(file):
            page,errors=load(browser,file,"document.querySelectorAll('#popseg button').length===9")
            for vals,n in [([2,4,6,8,10],2),([1,3,5,7,9],5),([0,0,0,1,1],10),([7,7,7,7,7],2000)]:
                check(file,f"box {vals} n={n}",lambda vals=vals,n=n:clt_box(page,vals,n))
            check(file,"K accumulation, raw means and common bins",lambda:clt_compare(page))
            check(file,"browser errors",lambda:no_errors(errors))
            page.close()
        file="confidence-interval.html"
        if wanted(file):
            page,errors=load(browser,file,"!!window.VIEWS?.box?.critical")
            for n,lv,known in [(2,99,False),(5,90,False),(10,95,False),(41,99,False),(100,95,False),(2000,99,False),(10,90,True),(10,95,True),(10,99,True)]:
                check(file,f"critical n={n} lv={lv} known={known}",lambda n=n,lv=lv,known=known:ci_critical(page,n,lv,known))
            check(file,"cumulative coverage 650",lambda:ci_coverage(page))
            check(file,"browser errors",lambda:no_errors(errors))
            page.close()
        file="hypothesis-testing.html"
        if wanted(file):
            page,errors=load(browser,file,"!!document.getElementById('app').__sim")
            for n,o,two in [(100,60,False),(100,40,True),(20,10,True),(400,260,False)]:
                check(file,f"coin {n}/{o}/{two}",lambda n=n,o=o,two=two:ht_coin(page,n,o,two))
            check(file,"stages and exact mean",lambda:ht_steps(page))
            for k,n,d,a in [(True,100,"right",.05),(True,25,"left",.01),(False,2,"two",.01),(False,10,"two",.05),(False,100,"right",.1)]:
                check(file,f"mean {k}/{n}/{d}/{a}",lambda k=k,n=n,d=d,a=a:ht_mean(page,k,n,d,a))
            for mode in ["equal","welch"]:
                for s1,s2,n,n2 in [(20,20,50,50),(10,30,25,25),(5,40,10,10),(10,30,25,100),(30,10,100,25)]:
                    check(file,f"{mode} {s1}/{s2}/{n}/{n2}",lambda s1=s1,s2=s2,n=n,n2=n2,mode=mode:ht_two(page,s1,s2,n,n2,mode))
            for n,a,m in [(100,.05,81),(100,.01,81),(400,.05,81),(400,.05,78),(25,.1,90)]:
                check(file,f"power {n}/{a}/{m}",lambda n=n,a=a,m=m:ht_power(page,n,a,m))
            check(file,"browser errors",lambda:no_errors(errors))
            page.close()
        file="regression-coefficient.html"
        if wanted(file):
            page,errors=load(browser,file,"!!document.getElementById('app').__sim")
            for n in [25,100,400]:check(file,f"OLS sample {n}",lambda n=n:reg_sample(page,n))
            for k in ["one","par","int"]:check(file,f"dummy {k}",lambda k=k:reg_dummy(page,k))
            check(file,"browser errors",lambda:no_errors(errors))
            page.close()
        file="residual-diagnostics.html"
        if wanted(file):
            page,errors=load(browser,file,"!!document.getElementById('app').__sim")
            for x,y in [(20,3200),(120,3500),(120,1700)]:check(file,f"residual {x}/{y}",lambda x=x,y=y:residual_case(page,x,y))
            check(file,"influence",lambda:influence_case(page))
            check(file,"estimators",lambda:estimator_case(page))
            page.click('[data-tab=t3]')
            for rho in [0,.8,.95,.99]:check(file,f"VIF {rho}",lambda rho=rho:collinear_case(page,rho))
            check(file,"browser errors",lambda:no_errors(errors))
            page.close()
        file="validation-classification.html"
        if wanted(file):
            page,errors=load(browser,file,"!!document.getElementById('app').__sim")
            check(file,"validation edges",lambda:validation_edges(page))
            for d in [1,2,5,9]:check(file,f"polynomial {d}",lambda d=d:polynomial_case(page,d))
            for k in [0,10,30]:check(file,f"validation {k}",lambda k=k:validation_case(page,k))
            for t in [.01,.2,.5,.8,.99]:check(file,f"confusion {t}",lambda t=t:classification_case(page,t))
            for fp,fn in [(3,50),(50,3),(1,1),(60,60)]:check(file,f"cost {fp}/{fn}",lambda fp=fp,fn=fn:threshold_cost(page,fp,fn))
            check(file,"browser errors",lambda:no_errors(errors))
            page.close()
        browser.close()
finally:
    server.shutdown()
    (OUT/"model-report.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(results,ensure_ascii=False,indent=2))
    failed=sum(r["status"]=="fail" for r in results)
    print(f"MODEL QA: {len(results)} cases, {failed} failed.")
actual_files={r["file"] for r in results}
if actual_files!=expected_files:
    print("MODEL COVERAGE MISMATCH", sorted(expected_files-actual_files), sorted(actual_files-expected_files))
raise SystemExit(bool(failed) or not results or actual_files!=expected_files or (topics is None and len(results)!=161))
