"""外部史学编辑签字页（HTML）。页面本身不登录；签字需要 HISTORY_REVIEW_TOKEN。"""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter(tags=["review-page"])

_PAGE = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>《人间》外部史学审校</title>
<style>
body{margin:0;background:#14100b;color:#2d261d;font-family:"Songti SC","Noto Serif CJK SC",serif}
.wrap{max-width:860px;margin:26px auto;padding:0 14px}
.scroll{background:linear-gradient(160deg,#f6efe2,#e8dcc6);border:1px solid #b99a62;box-shadow:0 24px 80px rgba(0,0,0,.5);padding:28px 24px}
.kicker{letter-spacing:.3em;color:#a07a45;font-size:12px;text-align:center}
h1{font-size:26px;text-align:center;letter-spacing:.14em;margin:8px 0 4px}
.meta{text-align:center;color:#6f6252;font-size:12px;margin-bottom:16px}
.card{border:1px solid rgba(160,122,69,.35);padding:12px 14px;margin:12px 0;background:rgba(255,255,255,.25)}
label{display:block;font-size:12px;color:#6f6252;margin:10px 0 4px}
input,textarea{width:100%;box-sizing:border-box;font:inherit;font-size:14px;padding:8px 10px;border:1px solid rgba(160,122,69,.45);background:#faf6ed;color:#2d261d}
textarea{min-height:110px}
button{font:inherit;padding:9px 18px;border:1px solid #a07a45;background:#8d3b2e;color:#fff;cursor:pointer;letter-spacing:.12em}
button:disabled{opacity:.5;cursor:not-allowed}
.row{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.note{font-size:12px;color:#6f6252;line-height:1.8}
.ok{color:#3f6b3a}.bad{color:#8d3b2e}
a{color:#8d3b2e}
</style></head><body><main class="wrap"><section class="scroll">
<div class="kicker">人 间 · 外 部 史 学</div><h1>开放世界史学审校</h1>
<div class="meta" id="status">读取状态中……</div>
<div class="card">
<div class="row"><a href="/v1/world/history-review.csv" target="_blank">下载 151 节点 CSV</a><a href="/v1/world/history-review/packet" target="_blank">查看审校包</a><a href="/v1/world/history-review/status" target="_blank">状态 JSON</a></div>
<p class="note">请逐条核对地名、起讫年、史源、说明与异说；确认没有真实墓葬、未公开文物、盗掘或现代政治映射。6 条已知 caveat 必须在 CSV/审校包中确认。</p>
</div>
<div class="card" id="caveatCard">
<h2 style="font-size:17px;margin:0 0 8px">已知 caveat</h2>
<div id="caveats" class="note">读取中……</div>
</div>
<div class="card">
<h2 style="font-size:17px;margin:0 0 8px">签字</h2>
<label>审校人姓名</label><input id="name" maxlength="80" placeholder="真实姓名或署名">
<label>机构 / 身份（可空）</label><input id="org" maxlength="120" placeholder="独立史学编辑 / 机构">
<label>审校说明（可空）</label><textarea id="notes" maxlength="4000" placeholder="修改意见、存疑条目、参考史源"></textarea>
<label>审校令牌</label><input id="token" type="password" placeholder="HISTORY_REVIEW_TOKEN">
<label class="row"><input id="ack" type="checkbox" style="width:auto"> 我已确认 6 条已知 caveat，并完成逐条审阅</label>
<div class="row" style="margin-top:12px"><button id="sign">提交签字</button><span id="msg" class="note"></span></div>
</div>
<p class="note">签字会写入 <code>history_reviews</code>，并把 <code>externalSigned</code> 置为 true。没有真实外部审校时请勿提交。</p>
</main>
<script>
const statusEl=document.getElementById("status"), msg=document.getElementById("msg");
const esc=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
fetch("/v1/world/history-review/packet").then(r=>r.json()).then(d=>{
  const box=document.getElementById("caveats");
  box.innerHTML = (d.caveats||[]).map(c=>'<p><b>'+esc(c.regionId)+'</b>：'+esc(c.note||'')+'</p>').join("") || "无";
}).catch(()=>{document.getElementById("caveats").textContent="caveat 读取失败";});
fetch("/v1/world/history-review/status").then(r=>r.json()).then(d=>{
  if(!d.signoffEnabled){
    statusEl.innerHTML = '内部复核：' + d.reviewed + '/' + d.total + ' · 外部签字：<b class="bad">未启用</b>（管理员尚未配置 HISTORY_REVIEW_TOKEN）';
    const btn=document.getElementById("sign"); if(btn){btn.disabled=true;btn.textContent="签字未启用";}
    return;
  }
  statusEl.innerHTML = d.externalSigned
    ? '外部签字：<b class="ok">已完成</b> · ' + esc(d.signedBy||'') + ' · ' + esc(d.signedAt||'')
    : '内部复核：' + d.reviewed + '/' + d.total + ' · 外部签字：<b class="bad">未完成</b>';
}).catch(()=>{statusEl.textContent='状态读取失败';});
document.getElementById("sign").addEventListener("click", async ()=>{
  const token=document.getElementById("token").value.trim();
  const name=document.getElementById("name").value.trim();
  if(!token||!name){msg.textContent='请填写姓名与审校令牌';return;}
  if(!document.getElementById("ack").checked){msg.textContent='请先确认 caveat';return;}
  msg.textContent='提交中……';
  try{
    const r=await fetch("/v1/world/history-review/signoff",{method:"POST",headers:{"Content-Type":"application/json","X-History-Review-Token":token},body:JSON.stringify({reviewerName:name,reviewerOrg:document.getElementById("org").value.trim(),notes:document.getElementById("notes").value.trim(),caveatsAck:true})});
    const d=await r.json();
    if(!r.ok){msg.textContent=d.detail||d.message||('失败 '+r.status);return;}
    msg.textContent='签字成功：'+d.reviewer;
    statusEl.innerHTML='外部签字：<b class="ok">已完成</b> · '+esc(d.reviewer);
  }catch(e){msg.textContent='提交失败：'+e;}
});
</script></body></html>"""


@router.get("/history-review", response_class=HTMLResponse)
async def review_page() -> HTMLResponse:
    return HTMLResponse(_PAGE)
