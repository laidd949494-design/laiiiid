from flask import Flask, request, jsonify, render_template_string
import random
import string
import threading

app = Flask(__name__)
LOCK = threading.Lock()

QUESTIONS = [
    {"category": "Science", "q": "What planet is known as the Red Planet?",
     "options": ["Venus", "Mars", "Jupiter", "Mercury"], "answer": 1},
    {"category": "Science", "q": "What gas do plants absorb from the atmosphere?",
     "options": ["Oxygen", "Nitrogen", "Carbon dioxide", "Hydrogen"], "answer": 2},

    {"category": "Geography", "q": "What is the largest ocean on Earth?",
     "options": ["Atlantic", "Indian", "Arctic", "Pacific"], "answer": 3},
    {"category": "Geography", "q": "What is the capital of Japan?",
     "options": ["Seoul", "Tokyo", "Beijing", "Bangkok"], "answer": 1},
    {"category": "History", "q": "The ancient pyramids of Giza are in which country?",
     "options": ["Greece", "Mexico", "Egypt", "Italy"], "answer": 2},
    {"category": "Technology", "q": "What does CPU stand for?",
     "options": ["Central Processing Unit", "Computer Power Utility",
                 "Central Program Upload", "Control Process User"], "answer": 0},
    {"category": "Sports", "q": "How many players does a football team have on the field?",
     "options": ["9", "10", "11", "12"], "answer": 2},
    {"category": "General", "q": "How many sides does a hexagon have?",
     "options": ["5", "6", "7", "8"], "answer": 1},
]

ROOMS = {}

PAGE = r"""
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Quiz World</title>
<style>
*{box-sizing:border-box} body{margin:0;background:#101a35;color:#fff;font-family:Arial,sans-serif}
.wrap{max-width:650px;margin:auto;padding:18px}.top{display:flex;justify-content:space-between;align-items:center}
.logo{font-size:25px;font-weight:800;color:#7eb6ff}.pill{background:#193866;padding:8px 12px;border-radius:20px;color:#9bd5ff}
.card{background:#192747;border:1px solid #2c416d;border-radius:18px;padding:20px;margin-top:18px}
h1{font-size:30px;margin:12px 0 6px}h2{margin-top:0}.muted{color:#b7c5df}
button,select,input{width:100%;padding:14px;border-radius:12px;border:0;font-size:16px;margin-top:10px}
button{background:#3978ef;color:white;font-weight:bold;cursor:pointer}
button.secondary{background:#2a3b60}button:disabled{opacity:.5}
input,select{background:#fff;color:#17213b}
.option{background:#26395f;text-align:left;border:1px solid #425982}
.option.selected{background:#315eae;border-color:#9bc2ff}
.row{display:flex;gap:10px}.row>*{flex:1}.hidden{display:none}
#feedback{min-height:26px;font-weight:bold;margin-top:12px}
.small{font-size:13px;color:#b7c5df}.score{font-size:22px;color:#9bd5ff;font-weight:bold}
</style>
</head>
<body><div class="wrap">
<div class="top"><div class="logo">🌍 QUIZ WORLD</div><span class="pill">ONLINE READY</span></div>
<div class="card" id="home">
<h1>Test your knowledge!</h1><p class="muted">Choose how you want to play.</p>
<button onclick="showSolo()">🎯 Solo Mode</button>
<button class="secondary" onclick="showOnline()">🌐 Online Multiplayer</button>
<p class="small">First version • Questions in English • More languages can be added later.</p>
</div>

<div class="card hidden" id="solo">
<h2>🎯 Solo Mode</h2>
<label class="muted">Choose a category</label>
<select id="category"><option value="All">All categories</option>
<option>Science</option><option>Geography</option><option>History</option>
<option>Technology</option><option>Sports</option><option>General</option></select>
<button onclick="startSolo()">Start quiz</button>
<div id="soloGame" class="hidden">
<p class="muted" id="progress"></p><div class="score" id="soloScore">Score: 0</div>
<h2 id="soloQuestion"></h2><div id="soloOptions"></div>
<div id="feedback"></div><button id="nextBtn" onclick="nextSolo()" disabled>Next question →</button>
</div>
<button class="secondary" onclick="goHome()">Back</button>
</div>

<div class="card hidden" id="online">
<h2>🌐 Online Multiplayer</h2>
<p class="muted">Create a room or join a friend using a room code.</p>
<input id="playerName" maxlength="18" placeholder="Your player name">
<button onclick="createRoom()">Create a room</button>
<div class="row"><input id="roomCode" placeholder="Room code" maxlength="6">
<button onclick="joinRoom()">Join</button></div>
<div id="roomPanel" class="hidden">
<p id="roomInfo" class="score"></p><div id="players"></div>
<button id="startRoomBtn" onclick="startRoom()">Start match (host)</button>
<div id="onlineGame" class="hidden">
<p class="muted" id="onlineProgress"></p><h2 id="onlineQuestion"></h2>
<div id="onlineOptions"></div><div id="onlineFeedback"></div>
<button id="nextOnlineBtn" class="hidden" onclick="nextOnline()">Next question (host)</button>
</div>
</div>
<button class="secondary" onclick="goHome()">Back</button>
</div>
</div>
<script>
let soloQuestions=[],soloIndex=0,soloScore=0,soloLocked=false;
let room="",playerId="",isHost=false,pollTimer=null,onlineLocked=false;
const $=id=>document.getElementById(id);
function show(id){["home","solo","online"].forEach(x=>$(x).classList.add("hidden"));$(id).classList.remove("hidden")}
function goHome(){if(pollTimer)clearInterval(pollTimer);show("home")}
function showSolo(){show("solo")}
function showOnline(){show("online")}
async function startSolo(){
 const c=$("category").value;
 const r=await fetch("/api/questions?category="+encodeURIComponent(c));soloQuestions=await r.json();
 soloIndex=0;soloScore=0;$("soloGame").classList.remove("hidden");renderSolo();
}
function renderSolo(){
 soloLocked=false;let q=soloQuestions[soloIndex];
 $("progress").textContent=`Question ${soloIndex+1} of ${soloQuestions.length}`;
 $("soloScore").textContent="Score: "+soloScore;$("soloQuestion").textContent=q.q;
 $("soloOptions").innerHTML="";$("feedback").textContent="";$("nextBtn").disabled=true;
 q.options.forEach((o,i)=>{let b=document.createElement("button");b.className="option";b.textContent=o;b.onclick=()=>answerSolo(i);$("soloOptions").appendChild(b)});
}
function answerSolo(i){
 if(soloLocked)return;soloLocked=true;let q=soloQuestions[soloIndex],buttons=$("soloOptions").children;
 [...buttons].forEach((b,j)=>{b.disabled=true;if(j===q.answer)b.classList.add("selected")});
 if(i===q.answer){soloScore+=10;$("feedback").textContent="Correct! +10 points";}
 else $("feedback").textContent="Not quite. Correct answer: "+q.options[q.answer];
 $("soloScore").textContent="Score: "+soloScore;$("nextBtn").disabled=false;
}
function nextSolo(){
 soloIndex++;if(soloIndex>=soloQuestions.length){$("soloQuestion").textContent="Quiz completed!";$("soloOptions").innerHTML="";
 $("feedback").textContent="Final score: "+soloScore+" / "+(soloQuestions.length*10);$("nextBtn").disabled=true;return}
 renderSolo();
}
function newPlayerId(){return "p"+Math.random().toString(36).slice(2,11)}
async function post(url,data){let r=await fetch(url,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});let d=await r.json();if(!r.ok)throw new Error(d.error||"Request failed");return d}
async function createRoom(){
 try{playerId=newPlayerId();let d=await post("/api/room/create",{name:$("playerName").value||"Player",player_id:playerId});
 room=d.code;isHost=true;showRoom();startPolling()}catch(e){alert(e.message)}
}
async function joinRoom(){
 try{playerId=newPlayerId();room=$("roomCode").value.trim().toUpperCase();let d=await post("/api/room/join",{code:room,name:$("playerName").value||"Player",player_id:playerId});
 isHost=false;showRoom();startPolling()}catch(e){alert(e.message)}
}
function showRoom(){$("roomPanel").classList.remove("hidden");$("roomInfo").textContent="Room: "+room;$("startRoomBtn").classList.toggle("hidden",!isHost)}
function startPolling(){if(pollTimer)clearInterval(pollTimer);refreshRoom();pollTimer=setInterval(refreshRoom,1500)}
async function refreshRoom(){
 if(!room)return;try{let r=await fetch(`/api/room/${room}?player_id=${playerId}`);let d=await r.json();if(!r.ok)throw new Error(d.error);
 $("players").innerHTML="<b>Players</b><br>"+d.players.map(p=>`${p.name} — ${p.score} pts`).join("<br>");
 if(d.status==="waiting"){$("onlineGame").classList.add("hidden");$("startRoomBtn").classList.toggle("hidden",!isHost);return}
 $("startRoomBtn").classList.add("hidden");$("onlineGame").classList.remove("hidden");
 if(d.status==="finished"){$("onlineQuestion").textContent="Match finished!";$("onlineOptions").innerHTML="";
 $("onlineFeedback").textContent="Final scores are shown above."; $("nextOnlineBtn").classList.add("hidden");return}
 $("onlineProgress").textContent=`Question ${d.index+1} of ${d.total}`;
 $("onlineQuestion").textContent=d.question.q;
 $("onlineOptions").innerHTML="";
 d.question.options.forEach((o,i)=>{let b=document.createElement("button");b.className="option";b.textContent=o;b.disabled=d.answered||d.revealed;b.onclick=()=>sendAnswer(i);$("onlineOptions").appendChild(b)});
 if(d.revealed){$("onlineFeedback").textContent="Correct answer: "+d.question.options[d.correct];$("nextOnlineBtn").classList.toggle("hidden",!isHost)}
 else {$("onlineFeedback").textContent=d.answered?"Answer submitted. Waiting for other players…":"Choose your answer."; $("nextOnlineBtn").classList.add("hidden")}
 }catch(e){$("onlineFeedback").textContent=e.message}
}
async function startRoom(){try{await post("/api/room/start",{code:room,player_id:playerId});refreshRoom()}catch(e){alert(e.message)}}
async function sendAnswer(i){try{await post("/api/room/answer",{code:room,player_id:playerId,answer:i});refreshRoom()}catch(e){alert(e.message)}}
async function nextOnline(){try{await post("/api/room/next",{code:room,player_id:playerId});refreshRoom()}catch(e){alert(e.message)}}
</script></body></html>
"""

def public_question(q):
    return {"category": q["category"], "q": q["q"], "options": q["options"]}

@app.route("/")
def home():
    return render_template_string(PAGE)

@app.get("/api/questions")
def get_questions():
    category = request.args.get("category", "All")
    qs = [q for q in QUESTIONS if category == "All" or q["category"] == category]
    return jsonify([dict(q, answer=q["answer"]) for q in qs])

@app.post("/api/room/create")
def create_room():
    data = request.get_json(force=True)
    pid = data.get("player_id", "")
    name = (data.get("name") or "Player")[:18]
    if not pid:
        return jsonify(error="Missing player ID"), 400
    with LOCK:
        code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=5))
        while code in ROOMS:
            code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=5))
        ROOMS[code] = {
            "host": pid, "players": {pid: {"name": name, "score": 0}},
            "status": "waiting", "questions": random.sample(QUESTIONS, len(QUESTIONS)),
            "index": 0, "answers": {}, "revealed": False
        }
    return jsonify(code=code)

@app.post("/api/room/join")
def join_room():
    data = request.get_json(force=True)
    code = (data.get("code") or "").upper()
    pid = data.get("player_id", "")
    name = (data.get("name") or "Player")[:18]
    with LOCK:
        room = ROOMS.get(code)
        if not room:
            return jsonify(error="Room not found"), 404
        if room["status"] != "waiting":
            return jsonify(error="This match has already started"), 400
        if pid not in room["players"]:
            room["players"][pid] = {"name": name, "score": 0}
    return jsonify(ok=True)

@app.post("/api/room/start")
def start_room():
    data = request.get_json(force=True)
    with LOCK:
        room = ROOMS.get((data.get("code") or "").upper())
        if not room:
            return jsonify(error="Room not found"), 404
        if data.get("player_id") != room["host"]:
            return jsonify(error="Only the host can start"), 403
        if len(room["players"]) < 2:
            return jsonify(error="Invite at least one more player"), 400
        room["status"] = "playing"
    return jsonify(ok=True)

@app.get("/api/room/<code>")
def room_state(code):
    pid = request.args.get("player_id", "")
    with LOCK:
        room = ROOMS.get(code.upper())
        if not room:
            return jsonify(error="Room not found"), 404
        q = room["questions"][room["index"]] if room["status"] == "playing" else None
        return jsonify(
            status=room["status"], index=room["index"], total=len(room["questions"]),
            players=[{"name": p["name"], "score": p["score"]} for p in room["players"].values()],
            answered=pid in room["answers"], revealed=room["revealed"],
            question=public_question(q) if q else None,
            correct=q["answer"] if q and room["revealed"] else None
        )

@app.post("/api/room/answer")
def room_answer():
    data = request.get_json(force=True)
    with LOCK:
        room = ROOMS.get((data.get("code") or "").upper())
        if not room or room["status"] != "playing":
            return jsonify(error="Match is not active"), 400
        pid = data.get("player_id")
        if pid not in room["players"]:
            return jsonify(error="Player not in this room"), 403
        if pid in room["answers"] or room["revealed"]:
            return jsonify(error="You have already answered"), 400
        q = room["questions"][room["index"]]
        try:
            answer = int(data.get("answer"))
        except (TypeError, ValueError):
            return jsonify(error="Invalid answer"), 400
        if answer < 0 or answer >= len(q["options"]):
            return jsonify(error="Invalid answer"), 400
        room["answers"][pid] = answer
        if answer == q["answer"]:
            room["players"][pid]["score"] += 10
        if len(room["answers"]) == len(room["players"]):
            room["revealed"] = True
    return jsonify(ok=True)

@app.post("/api/room/next")
def room_next():
    data = request.get_json(force=True)
    with LOCK:
        room = ROOMS.get((data.get("code") or "").upper())
        if not room:
            return jsonify(error="Room not found"), 404
        if data.get("player_id") != room["host"]:
            return jsonify(error="Only the host can continue"), 403
        if not room["revealed"]:
            return jsonify(error="Wait until everyone has answered"), 400
        room["index"] += 1
        if room["index"] >= len(room["questions"]):
            room["status"] = "finished"
        else:
            room["answers"] = {}
            room["revealed"] = False
    return jsonify(ok=True)

if __name__ == "__main__":
    # Accessible on your phone and, on the same Wi-Fi, other devices on your network.
    app.run(host="0.0.0.0", port=5000, debug=False)
