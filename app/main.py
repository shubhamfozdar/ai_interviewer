from fastapi import FastAPI, WebSocket, Query
from fastapi.responses import HTMLResponse
import json, asyncio, tempfile, os, wave, numpy as np, re, threading

from app.interview.graph import interview_graph
from app.interview.scoring import score_interview
from app.models.state import InterviewState
from app.stt.speech_to_text import transcribe_audio
from app.ocr.screen_capture import capture_screen
from app.ocr.screen_ocr import extract_text
from app.tts.speaker import speak
from app.llm.groq_llm import llm
from dotenv import load_dotenv
load_dotenv()

app = FastAPI(title="AI Interviewer")

# ─────────────────────────────────────────────────────────────────────────────
# Embedded UI  (served at  GET /)
# ─────────────────────────────────────────────────────────────────────────────
HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1.0"/>
<title>AI Interviewer</title>
<link href="https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Mono:wght@300;400;500&display=swap" rel="stylesheet"/>
<style>
:root{--bg:#0a0a0f;--surface:#111118;--border:#1e1e2e;--accent:#00ff88;--accent2:#7c3aed;--red:#ff4466;--yellow:#ffd60a;--text:#e8e8f0;--muted:#5a5a7a;--card:#13131f}
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--text);font-family:'DM Mono',monospace;min-height:100vh;overflow-x:hidden}
body::before{content:'';position:fixed;inset:0;background-image:linear-gradient(rgba(0,255,136,.03) 1px,transparent 1px),linear-gradient(90deg,rgba(0,255,136,.03) 1px,transparent 1px);background-size:40px 40px;pointer-events:none;z-index:0}
.orb{position:fixed;border-radius:50%;filter:blur(120px);pointer-events:none;z-index:0}
.orb-1{width:500px;height:500px;background:rgba(0,255,136,.06);top:-150px;right:-100px}
.orb-2{width:400px;height:400px;background:rgba(124,58,237,.07);bottom:-100px;left:-100px}
.shell{position:relative;z-index:1;max-width:900px;margin:0 auto;padding:40px 24px 80px;display:flex;flex-direction:column;gap:24px}
header{display:flex;align-items:center;justify-content:space-between;padding-bottom:24px;border-bottom:1px solid var(--border)}
.logo{font-family:'Syne',sans-serif;font-size:22px;font-weight:800;letter-spacing:-.5px}
.logo span{color:var(--accent)}
.badge{font-size:10px;padding:4px 10px;border:1px solid var(--border);border-radius:100px;color:var(--muted);letter-spacing:1px;text-transform:uppercase}
.status-bar{display:flex;align-items:center;gap:12px;padding:12px 18px;background:var(--surface);border:1px solid var(--border);border-radius:10px;font-size:13px}
.status-dot{width:8px;height:8px;border-radius:50%;background:var(--muted);flex-shrink:0;transition:background .3s}
.status-dot.live{background:var(--accent);animation:pulse 1.2s infinite}
.status-dot.rec{background:var(--red);animation:pulse .8s infinite}
.status-dot.think{background:var(--yellow);animation:pulse 1s infinite}
.status-dot.done{background:var(--accent2)}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.3}}
#status-text{flex:1;color:var(--muted)}
.screen-row{display:flex;align-items:center;gap:14px;padding:16px 18px;background:var(--surface);border:1px solid var(--border);border-radius:10px}
.screen-row label.desc{font-size:13px;color:var(--muted);flex:1}
.screen-row label.desc strong{color:var(--text)}
.toggle{position:relative;width:44px;height:24px;cursor:pointer}
.toggle input{opacity:0;width:0;height:0}
.slider{position:absolute;inset:0;background:var(--border);border-radius:24px;transition:.3s}
.slider::before{content:'';position:absolute;width:18px;height:18px;left:3px;bottom:3px;background:var(--muted);border-radius:50%;transition:.3s}
.toggle input:checked+.slider{background:rgba(0,255,136,.2)}
.toggle input:checked+.slider::before{transform:translateX(20px);background:var(--accent)}
.card{background:var(--card);border:1px solid var(--border);border-radius:14px;overflow:hidden}
.card-header{padding:14px 20px;border-bottom:1px solid var(--border);font-size:11px;letter-spacing:1.5px;text-transform:uppercase;color:var(--muted);display:flex;align-items:center;gap:8px}
#mic-viz{display:none;align-items:flex-end;justify-content:center;gap:3px;height:36px;padding:12px 20px 0}
#mic-viz.active{display:flex}
.bar{width:3px;border-radius:2px;background:var(--accent);animation:bars .6s ease-in-out infinite alternate;transform-origin:bottom}
.bar:nth-child(1){animation-delay:0s;height:8px}.bar:nth-child(2){animation-delay:.05s;height:14px}.bar:nth-child(3){animation-delay:.1s;height:20px}
.bar:nth-child(4){animation-delay:.15s;height:28px}.bar:nth-child(5){animation-delay:.2s;height:36px}.bar:nth-child(6){animation-delay:.25s;height:28px}
.bar:nth-child(7){animation-delay:.3s;height:20px}.bar:nth-child(8){animation-delay:.35s;height:14px}.bar:nth-child(9){animation-delay:.4s;height:8px}
@keyframes bars{from{transform:scaleY(.3);opacity:.5}to{transform:scaleY(1);opacity:1}}
#transcript{padding:20px;min-height:320px;max-height:420px;overflow-y:auto;display:flex;flex-direction:column;gap:12px;scroll-behavior:smooth}
#transcript::-webkit-scrollbar{width:4px}
#transcript::-webkit-scrollbar-thumb{background:var(--border);border-radius:4px}
.msg{display:flex;gap:12px;animation:slideIn .25s ease}
@keyframes slideIn{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:translateY(0)}}
.msg-icon{width:28px;height:28px;border-radius:6px;display:flex;align-items:center;justify-content:center;font-size:13px;flex-shrink:0;margin-top:2px}
.msg-icon.ai{background:rgba(0,255,136,.12);color:var(--accent)}
.msg-icon.you{background:rgba(124,58,237,.15);color:#a78bfa}
.msg-icon.sys{background:rgba(255,214,10,.1);color:var(--yellow)}
.msg-icon.err{background:rgba(255,68,102,.12);color:var(--red)}
.msg-icon.score{background:rgba(124,58,237,.2);color:#c4b5fd}
.msg-body{flex:1;min-width:0}
.msg-label{font-size:10px;letter-spacing:1px;text-transform:uppercase;color:var(--muted);margin-bottom:4px}
.msg-text{font-size:14px;line-height:1.6;color:var(--text);word-break:break-word}
.msg-text.ai-q{color:#e0e0ff;font-size:15px;padding:10px 14px;background:rgba(0,255,136,.05);border-left:2px solid var(--accent);border-radius:0 8px 8px 0}
.msg-text.you-ans{padding:10px 14px;background:rgba(124,58,237,.08);border-left:2px solid #7c3aed;border-radius:0 8px 8px 0}
.progress-row{display:flex;align-items:center;gap:8px;padding:12px 20px;border-top:1px solid var(--border)}
.progress-label{font-size:11px;color:var(--muted);margin-right:4px}
.progress-dot{width:8px;height:8px;border-radius:50%;background:var(--border);transition:background .4s}
.progress-dot.done{background:var(--accent)}
.progress-dot.active{background:var(--yellow);animation:pulse 1s infinite}
#score-card{display:none}
#score-panel{display:none;flex-direction:column;gap:16px;padding:20px;animation:slideIn .4s ease}
#score-panel.visible{display:flex}
.score-grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.score-item{background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:14px 16px}
.score-item-label{font-size:10px;letter-spacing:1px;text-transform:uppercase;color:var(--muted);margin-bottom:8px}
.score-item-val{font-family:'Syne',sans-serif;font-size:32px;font-weight:800;color:var(--accent);line-height:1}
.score-item-val span{font-size:14px;color:var(--muted);font-family:'DM Mono';font-weight:400}
.score-bar-track{height:4px;background:var(--border);border-radius:4px;margin-top:8px}
.score-bar-fill{height:100%;border-radius:4px;background:linear-gradient(90deg,var(--accent2),var(--accent));transition:width 1s ease}
.score-section-title{font-size:10px;letter-spacing:1.5px;text-transform:uppercase;color:var(--muted);margin-bottom:10px;display:flex;align-items:center;gap:8px}
.score-section-title::after{content:'';flex:1;height:1px;background:var(--border)}
.score-list{display:flex;flex-direction:column;gap:6px}
.score-list-item{font-size:13px;line-height:1.5;color:var(--text);padding:8px 12px;background:var(--surface);border-radius:8px;border-left:2px solid var(--border)}
.score-list-item.strength{border-color:var(--accent)}
.score-list-item.weakness{border-color:var(--red)}
.score-list-item.suggestion{border-color:var(--yellow)}
.overall-box{padding:16px;background:rgba(0,255,136,.04);border:1px solid rgba(0,255,136,.15);border-radius:10px;font-size:14px;line-height:1.7}
#start-btn{width:100%;padding:16px;background:var(--accent);color:#000;border:none;border-radius:10px;font-family:'Syne',sans-serif;font-size:15px;font-weight:700;letter-spacing:.5px;cursor:pointer;transition:opacity .2s,transform .1s}
#start-btn:hover:not(:disabled){opacity:.9}
#start-btn:active:not(:disabled){transform:scale(.99)}
#start-btn:disabled{opacity:.4;cursor:not-allowed}
#end-btn{width:100%;padding:14px;background:transparent;color:var(--red);border:1px solid var(--red);border-radius:10px;font-family:'Syne',sans-serif;font-size:14px;font-weight:600;cursor:pointer;display:none;transition:background .2s;margin-top:8px}
#end-btn:hover{background:rgba(255,68,102,.1)}
#end-btn.visible{display:block}
.empty{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;padding:40px;color:var(--muted);text-align:center}
.empty-icon{font-size:36px;opacity:.4}
.empty-text{font-size:13px}
@media(max-width:600px){.score-grid{grid-template-columns:1fr}.shell{padding:20px 16px 60px}}
</style>
</head>
<body>
<div class="orb orb-1"></div><div class="orb orb-2"></div>
<div class="shell">
  <header>
    <div class="logo">AI<span>Interviewer</span></div>
    <div class="badge">Challenge 1 · Live</div>
  </header>
  <div class="status-bar">
    <div class="status-dot" id="status-dot"></div>
    <div id="status-text">Ready to start your interview</div>
  </div>
  <div class="screen-row" id="screen-row">
    <label class="desc"><strong>Screen Sharing</strong><br>Enable so the AI sees your screen and asks context-aware questions</label>
    <label class="toggle"><input type="checkbox" id="screen-toggle"/><span class="slider"></span></label>
  </div>
  <div class="card">
    <div class="card-header"><span>◈</span> Live Transcript</div>
    <div id="mic-viz"><div class="bar"></div><div class="bar"></div><div class="bar"></div><div class="bar"></div><div class="bar"></div><div class="bar"></div><div class="bar"></div><div class="bar"></div><div class="bar"></div></div>
    <div id="transcript"><div class="empty"><div class="empty-icon">🎙</div><div class="empty-text">Your interview conversation will appear here</div></div></div>
    <div class="progress-row">
      <span class="progress-label">Q</span>
      <div class="progress-dot" id="dot-1"></div><div class="progress-dot" id="dot-2"></div>
      <div class="progress-dot" id="dot-3"></div><div class="progress-dot" id="dot-4"></div>
      <div class="progress-dot" id="dot-5"></div>
    </div>
  </div>
  <div class="card" id="score-card">
    <div class="card-header"><span>◈</span> Evaluation Report</div>
    <div id="score-panel"></div>
  </div>
  <button id="start-btn" onclick="startInterview()">Start Interview</button>
  <button id="end-btn" onclick="endEarly()">End Interview Early</button>
</div>
<script>
let ws=null,mediaStream=null,audioCtx=null,processor=null,isRecording=false,questionCount=0;
const MAX_Q=5;

function setStatus(mode,text){
  document.getElementById('status-dot').className='status-dot '+mode;
  document.getElementById('status-text').textContent=text;
}
function setDot(n,state){const d=document.getElementById('dot-'+n);if(d)d.className='progress-dot '+state;}
function showMic(on){document.getElementById('mic-viz').classList.toggle('active',on);}
function esc(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}

function addMsg(type,label,text,cls=''){
  const el=document.getElementById('transcript');
  const empty=el.querySelector('.empty');if(empty)empty.remove();
  const icons={ai:'🤖',you:'🎤',sys:'⚙',err:'⚠',score:'📊'};
  const div=document.createElement('div');div.className='msg';
  div.innerHTML=`<div class="msg-icon ${type}">${icons[type]||'•'}</div>
    <div class="msg-body"><div class="msg-label">${esc(label)}</div>
    <div class="msg-text ${cls}">${esc(text)}</div></div>`;
  el.appendChild(div);el.scrollTop=el.scrollHeight;
}

function float32ToInt16(f){
  const i=new Int16Array(f.length);
  for(let x=0;x<f.length;x++){const s=Math.max(-1,Math.min(1,f[x]));i[x]=s<0?s*0x8000:s*0x7FFF;}
  return i;
}

async function startMic(){
  mediaStream=await navigator.mediaDevices.getUserMedia({audio:true,video:false});
  audioCtx=new AudioContext({sampleRate:16000});
  const src=audioCtx.createMediaStreamSource(mediaStream);
  processor=audioCtx.createScriptProcessor(8192,1,1);
  processor.onaudioprocess=e=>{
    if(!isRecording||!ws||ws.readyState!==WebSocket.OPEN)return;
    ws.send(float32ToInt16(e.inputBuffer.getChannelData(0)).buffer);
  };
  src.connect(processor);processor.connect(audioCtx.destination);
}

function stopMic(){
  try{if(processor){processor.disconnect();processor=null;}}catch(e){}
  try{if(audioCtx){audioCtx.close();audioCtx=null;}}catch(e){}
  try{if(mediaStream){mediaStream.getTracks().forEach(t=>t.stop());mediaStream=null;}}catch(e){}
}

function renderScore(score){
  const card=document.getElementById('score-card');
  const panel=document.getElementById('score-panel');
  card.style.display='block';panel.classList.add('visible');
  const scores=score.scores||{};
  const labels={technical_depth:'Technical Depth',clarity:'Clarity',originality:'Originality',implementation_understanding:'Implementation'};
  let h='<div class="score-grid">';
  for(const[k,l]of Object.entries(labels)){
    const v=scores[k]??'–';const pct=typeof v==='number'?v*10:0;
    h+=`<div class="score-item"><div class="score-item-label">${l}</div>
      <div class="score-item-val">${v}<span> /10</span></div>
      <div class="score-bar-track"><div class="score-bar-fill" style="width:${pct}%"></div></div></div>`;
  }
  h+='</div>';
  const secs=[{key:'strengths',label:'Strengths',cls:'strength'},{key:'weaknesses',label:'Weaknesses',cls:'weakness'},{key:'suggestions',label:'Suggestions',cls:'suggestion'}];
  for(const{key,label,cls}of secs){
    const items=score[key]||[];if(!items.length)continue;
    h+=`<div class="score-section"><div class="score-section-title">${label}</div><div class="score-list">`;
    for(const item of items)h+=`<div class="score-list-item ${cls}">${esc(item)}</div>`;
    h+='</div></div>';
  }
  if(score.overall_feedback)h+=`<div class="score-section"><div class="score-section-title">Overall Feedback</div><div class="overall-box">${esc(score.overall_feedback)}</div></div>`;
  panel.innerHTML=h;
  setTimeout(()=>panel.scrollIntoView({behavior:'smooth',block:'start'}),100);
}

function handleMsg(action,message){
  if(action==='start_recording'){
    isRecording=true;showMic(true);setStatus('rec','Listening — speak now...');
    addMsg('sys','System',message);
  } else if(action==='stop_recording'){
    isRecording=false;showMic(false);setStatus('think','Processing...');
    addMsg('sys','System',message);
  } else if(action==='score'){
    setStatus('done','Evaluation complete!');
    try{renderScore(JSON.parse(message));}catch{addMsg('score','Score',message);}
  } else {
    if(message.includes('Interviewer:')){
      const q=message.replace(/🤖\s*Interviewer:/,'').trim();
      questionCount++;
      for(let i=1;i<=MAX_Q;i++){
        if(i<questionCount)setDot(i,'done');
        else if(i===questionCount)setDot(i,'active');
      }
      addMsg('ai','Question '+questionCount,q,'ai-q');
      setStatus('live','Question '+questionCount+' of '+MAX_Q);
    } else if(message.startsWith('🧾 You said:')){
      addMsg('you','Your Answer',message.replace('🧾 You said:','').trim(),'you-ans');
      setStatus('think','Generating next question...');
    } else if(message.includes('⚠')||message.toLowerCase().includes('error')){
      addMsg('err','Warning',message);
    } else if(message.includes('🎉')||message.toLowerCase().includes('complete')){
      addMsg('sys','System',message);
      for(let i=1;i<=MAX_Q;i++)setDot(i,'done');
    } else {
      addMsg('sys','System',message);
      if(message.includes('Listening'))setStatus('rec','Listening...');
      else if(message.includes('Generating')||message.includes('Processing'))setStatus('think',message.replace(/[🧠⏹✅]/g,'').trim());
      else if(message.includes('🟢'))setStatus('live','Interview in progress');
    }
  }
}

async function startInterview(){
  const btn=document.getElementById('start-btn');
  const endBtn=document.getElementById('end-btn');
  const screenOn=document.getElementById('screen-toggle').checked;
  btn.disabled=true;btn.textContent='Connecting...';
  document.getElementById('screen-row').style.display='none';
  questionCount=0;
  for(let i=1;i<=MAX_Q;i++)setDot(i,'');

  try{await startMic();}
  catch(err){
    setStatus('idle','Mic permission denied');
    btn.disabled=false;btn.textContent='Start Interview';
    document.getElementById('screen-row').style.display='flex';
    return;
  }

  const wsUrl='ws://'+location.host+'/ws/interview?screen='+(screenOn?'yes':'no');
  ws=new WebSocket(wsUrl);

  ws.onopen=()=>{
    setStatus('live','Connected — waiting for interviewer...');
    endBtn.classList.add('visible');
    btn.textContent='Interview in Progress...';
  };
  ws.onmessage=e=>{
    if(typeof e.data!=='string')return;
    let action='info',message=e.data;
    try{const m=JSON.parse(e.data);action=m.action||'info';message=m.message||'';}catch{}
    handleMsg(action,message);
  };
  ws.onerror=()=>{setStatus('idle','Connection error — is the server running?');cleanup();};
  ws.onclose=()=>{
    isRecording=false;showMic(false);
    setStatus('done','Interview complete');
    endBtn.classList.remove('visible');
    btn.disabled=false;btn.textContent='Start New Interview';
    document.getElementById('screen-row').style.display='flex';
    stopMic();
  };
}

function endEarly(){
  if(ws&&ws.readyState===WebSocket.OPEN){
    addMsg('sys','You','Requested early end');
    isRecording=false;showMic(false);
    ws.close(1000,'user-ended');
  }
}
function cleanup(){
  stopMic();
  if(ws){try{ws.close();}catch{}ws=null;}
  document.getElementById('end-btn').classList.remove('visible');
  const btn=document.getElementById('start-btn');
  btn.disabled=false;btn.textContent='Start Interview';
  document.getElementById('screen-row').style.display='flex';
}
</script>
</body>
</html>"""

@app.get("/", response_class=HTMLResponse)
def index():
    return HTMLResponse(HTML)


# ─────────────────────────────────────────────────────────────────────────────
# Audio / VAD constants
# ─────────────────────────────────────────────────────────────────────────────
SAMPLE_RATE   = 16000
CHANNELS      = 1
SAMPWIDTH     = 2
CHUNK_SECONDS = 0.5

SILENCE_THRESHOLD  = 300
SILENCE_DURATION   = 5.0
MAX_RECORD_SECONDS = 120
SCREEN_INTERVAL    = 5
MAX_IDK            = 2


# ─────────────────────────────────────────────────────────────────────────────
# Screen monitor
# ─────────────────────────────────────────────────────────────────────────────
class ScreenMonitor:
    def __init__(self):
        self._ctx = ""; self._lock = threading.Lock()
        self._stop = threading.Event(); self._t = None

    def start(self):
        self._stop.clear()
        self._t = threading.Thread(target=self._run, daemon=True)
        self._t.start()

    def stop(self):
        self._stop.set()
        if self._t: self._t.join(timeout=3)

    @property
    def context(self):
        with self._lock: return self._ctx

    def _run(self):
        while not self._stop.is_set():
            try:
                img = capture_screen(); txt = extract_text(img)
                if txt and len(txt.strip()) > 10:
                    with self._lock: self._ctx = txt
                try: os.unlink(img)
                except: pass
            except Exception as e:
                print(f"[ScreenMonitor] {e}")
            for _ in range(SCREEN_INTERVAL * 10):
                if self._stop.is_set(): break
                threading.Event().wait(0.1)


# ─────────────────────────────────────────────────────────────────────────────
# Intent detection
# ─────────────────────────────────────────────────────────────────────────────
_IDK = re.compile(
    r"\b(i\s+don'?t\s+know|i\s+have\s+no\s+(idea|clue)|not\s+sure|"
    r"i'?m\s+not\s+sure|no\s+idea|can'?t\s+answer|"
    r"i\s+don'?t\s+have\s+an\s+answer|i\s+am\s+not\s+aware|"
    r"have\s+no\s+knowledge|i\s+don'?t\s+understand)\b", re.IGNORECASE)

_END = re.compile(
    r"\b(end\s+(the\s+)?interview|stop\s+(the\s+)?interview|please\s+end|"
    r"stop\s+now|i\s+want\s+to\s+(stop|quit|end)|finish\s+(the\s+)?interview|"
    r"no\s+(more\s+)?questions|that'?s\s+(all|enough)|i'?m\s+done)\b", re.IGNORECASE)

def is_idk(t):       return bool(_IDK.search(t))
def wants_to_end(t): return bool(_END.search(t))


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────
def ctrl(action, message=""):
    return json.dumps({"action": action, "message": message})

def save_wav(raw):
    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    with wave.open(tmp.name, "wb") as wf:
        wf.setnchannels(CHANNELS); wf.setsampwidth(SAMPWIDTH)
        wf.setframerate(SAMPLE_RATE); wf.writeframes(raw)
    return tmp.name

def rms(chunk):
    arr = np.frombuffer(chunk, dtype=np.int16).astype(np.float32)
    return float(np.sqrt(np.mean(arr**2))) if len(arr) else 0.0

async def collect_audio_vad(ws):
    chunks = []; silence = total = 0.0; started = False
    while total < MAX_RECORD_SECONDS:
        try:
            data = await asyncio.wait_for(ws.receive_bytes(), timeout=CHUNK_SECONDS+0.3)
        except asyncio.TimeoutError:
            data = b"\x00" * int(SAMPLE_RATE * SAMPWIDTH * CHUNK_SECONDS)
        chunks.append(data); total += CHUNK_SECONDS
        lvl = rms(data)
        if lvl > SILENCE_THRESHOLD:
            started = True; silence = 0.0
        elif started:
            silence += CHUNK_SECONDS
            if silence >= SILENCE_DURATION: break
    return b"".join(chunks)

def llm_followup(history, ctx=""):
    hist = "\n".join(f"Q:{h['question']}\nA:{h['answer']}" for h in history)
    scr  = f"\nSCREEN:\n{ctx}\n" if ctx else ""
    return llm.invoke(
        f"You are an expert technical interviewer.{scr}\nHistory:\n{hist}\n\n"
        "Ask ONE specific follow-up about the student's project. "
        "If screen content is shown, ground the question in it. "
        "Output only the question."
    ).content.strip()

def llm_simpler(q, ctx=""):
    scr = f"\nSCREEN:\n{ctx}\n" if ctx else ""
    return llm.invoke(
        f"Student couldn't answer: \"{q}\"{scr}\n"
        "Rephrase much simpler. Output only the new question."
    ).content.strip()

async def run_scoring(websocket, history, ctx):
    await websocket.send_text(ctrl("info", "✅ Generating your evaluation..."))
    state = {
        "extracted_content": ctx or "Live voice interview",
        "transcript": " ".join(h["answer"] for h in history),
        "questions":  [h["question"] for h in history],
        "answers":    [h["answer"]   for h in history],
        "score": {}
    }
    try:
        result = await asyncio.to_thread(interview_graph.invoke, state)
        raw    = await asyncio.to_thread(score_interview, result)
        try:    score = json.loads(raw)
        except: score = {"raw": raw}
        await websocket.send_text(ctrl("score", json.dumps(score)))
    except Exception as e:
        await websocket.send_text(ctrl("info", f"⚠️ Scoring error: {e}"))


# ─────────────────────────────────────────────────────────────────────────────
# REST endpoints
# ─────────────────────────────────────────────────────────────────────────────
@app.post("/interview")
def interview(state: InterviewState):
    sd = {"extracted_content": state.extracted_content, "transcript": state.transcript,
          "questions": state.questions, "answers": state.answers, "score": state.score}
    r = interview_graph.invoke(sd); raw = score_interview(r)
    try:    r["score"] = json.loads(raw)
    except: r["score"] = {"raw": raw}
    return r

@app.post("/interview/screen")
def interview_from_screen():
    img = capture_screen(); txt = extract_text(img)
    r   = interview_graph.invoke({"extracted_content": txt, "transcript": "",
                                   "questions": [], "answers": [], "score": {}})
    return {"extracted_text": txt, "questions": r["questions"]}


# ─────────────────────────────────────────────────────────────────────────────
# WebSocket interview
# ─────────────────────────────────────────────────────────────────────────────
@app.websocket("/ws/interview")
async def websocket_interview(websocket: WebSocket, screen: str = Query(default="no")):
    await websocket.accept()
    monitor = ScreenMonitor()

    if screen == "yes":
        await websocket.send_text(ctrl("info",
            f"🖥️ Screen sharing active — capturing every {SCREEN_INTERVAL}s."))
        monitor.start()
        await asyncio.sleep(SCREEN_INTERVAL + 0.5)
        ctx = monitor.context
        await websocket.send_text(ctrl("info",
            f"✅ Screen captured — {len(ctx)} chars." if ctx
            else "⚠️ No screen text yet — will keep trying."))

    await websocket.send_text(ctrl("info",
        "🟢 Interview starting! Speak freely — I stop after 5 seconds of silence."))

    MAX_TURNS = 5; history = []; ended = False
    opening   = "Please introduce yourself and describe the project you built."
    await asyncio.to_thread(speak, opening)
    await websocket.send_text(ctrl("info", f"🤖 Interviewer: {opening}"))

    try:
        turn = 0
        while turn < MAX_TURNS and not ended:
            ctx = monitor.context if screen == "yes" else ""
            current_q = opening if turn == 0 else history[-1]["question"]
            idk_count = 0

            while True:
                await websocket.send_text(ctrl("info",
                    "💬 Your turn — speak now. I stop after 5 s of silence."))
                await websocket.send_text(ctrl("start_recording", "🔴 Listening..."))

                raw = await collect_audio_vad(websocket)
                await websocket.send_text(ctrl("stop_recording", "⏹ Processing..."))

                if len(raw) < SAMPLE_RATE * SAMPWIDTH * 0.5:
                    await websocket.send_text(ctrl("info", "⚠️ No audio — please speak up.")); continue

                wav = save_wav(raw)
                try:    text = await asyncio.to_thread(transcribe_audio, wav)
                except Exception as e:
                    await websocket.send_text(ctrl("info", f"⚠️ Transcription error: {e}")); continue
                finally: os.unlink(wav)

                print(f"[T{turn+1}] {text!r}")
                if not text or len(text.strip()) < 3:
                    await websocket.send_text(ctrl("info", "⚠️ Didn't catch that — speak clearly.")); continue

                await websocket.send_text(ctrl("info", f"🧾 You said: {text}"))

                if wants_to_end(text):
                    msg = "👋 Ending the interview now. Scoring your responses..."
                    await asyncio.to_thread(speak, msg)
                    await websocket.send_text(ctrl("info", msg))
                    history.append({"question": current_q, "answer": text})
                    ended = True; break

                if is_idk(text):
                    idk_count += 1
                    history.append({"question": current_q, "answer": text})
                    ctx = monitor.context if screen == "yes" else ""
                    if idk_count <= MAX_IDK:
                        await websocket.send_text(ctrl("info",
                            f"💡 Let me rephrase that (attempt {idk_count}/{MAX_IDK})..."))
                        try:    sq = await asyncio.to_thread(llm_simpler, current_q, ctx)
                        except: sq = "Can you tell me anything about how you built this?"
                        await asyncio.to_thread(speak, sq)
                        await websocket.send_text(ctrl("info", f"🤖 Interviewer: {sq}"))
                        current_q = sq; continue
                    else:
                        skip = "That's okay — let's move on to the next topic."
                        await asyncio.to_thread(speak, skip)
                        await websocket.send_text(ctrl("info", f"➡️ {skip}")); break

                history.append({"question": current_q, "answer": text})
                if turn < MAX_TURNS - 1:
                    ctx = monitor.context if screen == "yes" else ""
                    await websocket.send_text(ctrl("info", "🧠 Generating next question..."))
                    try:    fq = await asyncio.to_thread(llm_followup, history, ctx)
                    except: fq = "What was the biggest technical challenge you faced?"
                    await asyncio.to_thread(speak, fq)
                    await websocket.send_text(ctrl("info", f"🤖 Interviewer: {fq}"))
                    history[-1]["question"] = fq
                break

            turn += 1

        monitor.stop()
        final_ctx = monitor.context if screen == "yes" else ""
        await run_scoring(websocket, history, final_ctx)
        closing = "Thank you for your time. The interview is now complete. Goodbye!"
        await asyncio.to_thread(speak, closing)
        await websocket.send_text(ctrl("info", f"🎉 {closing}"))
        await websocket.close()

    except Exception as e:
        print(f"[WS error] {e}")
        monitor.stop()
        try:
            await websocket.send_text(ctrl("info", f"❌ Server error: {e}"))
            await websocket.close()
        except: pass