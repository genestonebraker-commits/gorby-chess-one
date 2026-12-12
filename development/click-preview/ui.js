"use strict";
const get = id => document.getElementById(id);
const board = get("board"), hint = get("hint"), actions = get("actions"), choices = get("choices");
const files = "abcdefgh", sharedFiles = "efghijkl";
let sculpted=true;
const cells = {}, kinds = {K:"King",Q:"Queen",R:"Rook",B:"Bishop",N:"Knight",P:"Pawn"};
const glyphs = {K:"♚",Q:"♛",R:"♜",B:"♝",N:"♞",P:"♟"};
let game, state, from, kingMode, moves = [], destination = "", vsComputer = false, computerBusy = false;
const boardLabel = cell => sharedFiles[files.indexOf(cell[0])] + (Number(cell[1]) + 4);
const side = white => white ? "White" : "Black";
const isWhite = piece => piece === piece.toUpperCase();
const active = () => state && ["in play","check"].includes(state.status);
const shownMoves = () => kingMode ? moves.filter(m => m.action === kingMode) : moves;
const defaultHint = () => "Select one of your pieces. Dots mark legal destinations.";
function button(text, run, pressed = null) {
  const node = document.createElement("button");
  node.className = "control"; node.type = "button"; node.textContent = text;
  if (pressed !== null) node.setAttribute("aria-pressed", String(pressed));
  node.onclick = run;
  return node;
}
const powerColors = {Rook:"red", Bishop:"yellow", Knight:"blue"};
const powerOrder = ["Rook","Bishop","Knight"];
const powerLetters = {Rook:"R", Bishop:"B", Knight:"N"};
function kingMarkers(powers) {
  const strip=document.createElement("span");
  strip.className="king-markers"; strip.setAttribute("aria-hidden","true");
  for (const value of powerOrder) {
    const marker=document.createElement("span");
    marker.className="king-marker "+value+(powers.includes(value)?" present":" absent");
    marker.textContent=powerLetters[value];
    strip.append(marker);
  }
  return strip;
}
function setPowers(id, white, powers) {
  const node = get(id), title = document.createElement("strong");
  title.textContent = side(white) + " king";
  node.replaceChildren(title);
  if (!powers.length) node.append("No acquired powers");
  for (const value of powerOrder.filter(value => powers.includes(value))) {
    const tag = document.createElement("span"), ring = document.createElement("span");
    tag.className = "power "+value; tag.setAttribute("aria-label",value+" power, "+powerColors[value]+" ring");
    ring.className = "ring"; ring.setAttribute("aria-hidden","true");
    tag.append(ring,value); node.append(tag);
  }
}
function squareFlag(word, extra = "") {
  const flag = document.createElement("span");
  flag.className = "square-flag "+extra; flag.setAttribute("aria-hidden","true");
  flag.textContent = word;
  return flag;
}
const powerNote = ({side,change,power}) => side+" king "+change+" "+power+" power.";
function moveText(entry) {
  return entry.side+" "+kinds[entry.piece]+" "+entry.shownStart
    +(entry.capture?" takes "+kinds[entry.capture.toUpperCase()]+" on ":" → ")+entry.shownEnd
    +(entry.king_action==="castle"?", castles":entry.king_action && entry.king_action!=="king"?", with "+entry.king_action+" power":"")
    +(entry.promotion?", promotes to "+kinds[entry.promotion]:"")
    +(entry.shownRestore?", restores at "+entry.shownRestore:"");
}
function updateCaptures() {
  for(const actor of ["White","Black"]) {
    const box=get("captured"+actor), counts={};
    for(const record of state.history) {
      if(record.side===actor && record.capture) {
        const kind=record.capture.toUpperCase();
        counts[kind]=(counts[kind]||0)+1;
      }
    }
    box.replaceChildren();
    for(const kind of "QRBNP") {
      const n=counts[kind];
      if(!n) continue;
      const chip=document.createElement("span"), pict=document.createElement("span");
      chip.className="capture-chip"; chip.dataset.kind=kind; chip.dataset.count=n;
      pict.className="capture-glyph"; pict.setAttribute("aria-hidden","true"); pict.textContent=glyphs[kind];
      chip.append(pict,kinds[kind]+" ×"+n); box.append(chip);
    }
    if(!box.childElementCount) box.append("None yet");
  }
}
function renderHistory() {
  updateCaptures();
  const log=get("log"), items=document.createDocumentFragment();
  for(let i=state.history.length-1;i>=0;i--) {
    const entry=state.history[i], li=document.createElement("li");
    li.value=i+1; li.textContent=moveText(entry);
    const notes=entry.powerChanges.map(powerNote);
    if(entry.checkedKings.length)
      notes.push(entry.checkedKings.map(king=>king.side+" king in check").join("; ")+".");
    if(notes.length) {
      const detail=document.createElement("small"); detail.textContent=notes.join(" "); li.append(detail);
    }
    items.append(li);
  }
  log.replaceChildren(items); log.scrollTop=0;
  get("emptyLog").hidden=state.history.length>0;
  const recent=state.history.findLastIndex(entry=>entry.powerChanges.length>0);
  get("powerNotice").textContent=recent<0?"":"Power update · move "+(recent+1)+": "+state.history[recent].powerChanges.map(powerNote).join(" ");
}
for (let rank=8; rank>=1; rank--) for (let file=0; file<8; file++) {
  const cell = files[file]+rank;
  const node = document.createElement("button");
  node.type="button"; node.className="sq "+((file+rank)%2===1?"dark":"light");
  node.setAttribute("aria-label",boardLabel(cell)); node.tabIndex=cell==="a1"?0:-1;
  node.onclick = () => {focusCell(cell); clickSquare(cell);};
  node.onkeydown = event => {
    const offsets={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,1],ArrowDown:[0,-1]};
    if (!offsets[event.key]) return;
    event.preventDefault();
    const [dx,dy]=offsets[event.key], x=file+dx, y=rank+dy;
    if (x>=0 && x<8 && y>=1 && y<=8) focusCell(files[x]+y);
  };
  cells[cell]=node; board.append(node);
}
function focusCell(cell) {
  for(const node of Object.values(cells)) node.tabIndex=-1;
  cells[cell].tabIndex=0; cells[cell].focus();
}
function render() {
  if (!state) return;
  const last = state.history.at(-1), checked = new Set(state.checkedKings.map(king => king.square));
  const targets = new Set(shownMoves().map(move => move.end));
  for(const [cell,node] of Object.entries(cells)) {
    const piece=state.board[cell]; node.replaceChildren();
    const king=piece?.toUpperCase()==="K";
    const kingPowers=king?(isWhite(piece)?state.whitePowers:state.blackPowers):[];
    node.classList.toggle("has-king",king);
    node.setAttribute("aria-pressed",String(cell===from));
    node.classList.toggle("legal",targets.has(cell));
    const lastFrom=cell===last?.start, lastTo=cell===last?.end, inCheck=checked.has(cell);
    node.classList.toggle("last-from",lastFrom);
    node.classList.toggle("last-to",lastTo);
    node.classList.toggle("in-check",inCheck);
    node.setAttribute("aria-label",boardLabel(cell)+(piece ? ", "+side(isWhite(piece))+" "+kinds[piece.toUpperCase()] : ", empty")+(targets.has(cell)?", legal destination":"")+(lastFrom?", last move from":"")+(lastTo?", last move to":"")+(inCheck?", in check":"")+(king?(kingPowers.length?", acquired powers: "+kingPowers.join(", "):", no acquired powers"):""));
    if(piece) {
      const white=isWhite(piece);
      const kind=piece.toUpperCase(), portrait=document.createElement("span"), tag=document.createElement("span");
      const symbol=sculpted?sculptedSymbol(kind):document.createElement("span");
      portrait.className="piece "+(white?"white":"black")+(sculpted?" sculpted":"");
      portrait.setAttribute("aria-hidden","true");
      if(!sculpted) {symbol.className="piece-symbol"; symbol.textContent=glyphs[kind];}
      tag.className="piece-side"; tag.textContent=white?"W":"B";
      portrait.append(symbol,tag); node.append(portrait);
    }
    if (cell[0]==="a" || cell[1]==="1") {
      const mark=document.createElement("span"); mark.className="mark"; mark.setAttribute("aria-hidden","true");
      const label=boardLabel(cell);
      mark.textContent=cell==="a1"?label:cell[0]==="a"?label.slice(1):label[0];
      node.append(mark);
    }
    if(lastFrom || lastTo) node.append(squareFlag(lastFrom?"FROM":"TO",inCheck?"move-low":""));
    if(inCheck) node.append(squareFlag("CHECK","danger"));
    if(king) node.append(kingMarkers(kingPowers));
  }
  let title = side(state.white)+" to move";
  if (state.status==="checkmate") title=side(!state.white)+" wins by checkmate";
  else if (!active()) title="Play paused · "+side(state.white)+" to move";
  else if (vsComputer && !state.white) title="Black to move · computer";
  if(get("turn").textContent!==title) get("turn").textContent=title;
  const mode=get("gameMode");
  const modeText=vsComputer?"Current game: "+state.difficulty+" computer":"Current game: Two players";
  if(mode.textContent!==modeText) mode.textContent=modeText;
  const warning=get("checkAlert");
  const alert=state.checkedKings.length ?
    (state.status==="checkmate"?"CHECKMATE":"CHECK")+" · "+state.checkedKings.map(king => king.side+" king on "+boardLabel(king.square)).join(" and ") : "";
  warning.hidden=!alert;
  if(warning.textContent!==alert) warning.textContent=alert;
  setPowers("whitePowers",true,state.whitePowers);
  setPowers("blackPowers",false,state.blackPowers);
  const lastMove=last?"Last move: "+moveText(last):"Last move: none yet.";
  get("lastMove").textContent=lastMove;

}
function clearSelection() {
  from=""; kingMode=""; moves=[]; destination=""; actions.replaceChildren(); choices.replaceChildren();
}
function refreshMessage() {
  if (!active()) {
    hint.textContent=state.status==="checkmate"?"Checkmate. Start a new game when you’re ready.":state.status==="preview limit"?"No playable move under the rules implemented in this preview.":"No legal move. Draw handling is not finalized in this preview.";
  } else if(state.interrupt) hint.textContent="Answer check now; the other side’s remaining moves follow.";
  else if(state.replies>1) hint.textContent=side(state.white)+" has "+state.replies+" moves remaining in this sequence.";
  else hint.textContent=defaultHint();
}
function kingMoveHint() {
  const canSwitch = new Set(moves.map(move => move.action)).size > 1;
  const current = kingMode === "Castle" ? "Showing castling moves." :
    "Showing " + kingMode + " moves.";
  return current + (canSwitch ?
    " Choose another option under Play controls to see its moves." :
    " Choose a marked square.");
}
function showKingControls() {
  const modes=["King",...(state.white?state.whitePowers:state.blackPowers).sort((a,b)=>["Bishop","Knight","Rook"].indexOf(a)-["Bishop","Knight","Rook"].indexOf(b))];
  if(moves.some(m=>m.action==="Castle")) modes.push("Castle");
  const available = modes.filter(mode=>moves.some(m=>m.action===mode));
  kingMode=available[0]||modes[0];
  const controls=modes.map(mode=>{
    const node=button(mode,()=>{
      kingMode=mode; destination=""; choices.replaceChildren();
      controls.forEach(item=>item.setAttribute("aria-pressed",String(item.textContent===mode)));
      hint.textContent=kingMoveHint();
      render();
    },mode===kingMode);
    node.disabled=!available.includes(mode);
    return node;
  });
  actions.replaceChildren(...controls);
}
function clickSquare(cell) {
  if (!active() || computerBusy || (vsComputer && !state.white)) return;
  const tile=state.board[cell], matching=shownMoves().filter(move=>move.end===cell);
  if(matching.length===1) return commit(matching[0].id);
  if(matching.length>1) {
    destination=cell; hint.textContent="Choose how to finish this move.";
    choices.replaceChildren(...matching.map(move=>button(
      move.restoreName?"Restore at "+move.restoreName:move.promotion?"Promote to "+kinds[move.promotion]:"Capture without restoring",
      ()=>commit(move.id))));
    choices.firstElementChild?.focus(); render(); return;
  }
  if(tile && isWhite(tile)===state.white) {
    clearSelection(); from=cell; moves=JSON.parse(game.choices(cell));
    if(tile.toUpperCase()==="K") showKingControls();
    hint.textContent=moves.length?(kingMode?kingMoveHint():"Choose a marked destination."):"No legal destinations for this piece in the preview.";
    render(); return;
  }
  hint.textContent=kingMode&&moves.length?kingMoveHint():"Choose a marked square, or select one of your own pieces.";
}
function commit(id) {
  try {
    const prior=from;
    state=JSON.parse(game.choose(id));
    const last=state.history.at(-1);
    clearSelection(); refreshMessage(); render(); renderHistory();
    if(prior && last) focusCell(last.end);
    queueComputer();
  } catch(error) { console.error(error); hint.textContent="That move couldn’t be applied. Select a piece to try again."; }
}
let gameNumber=0;
function queueComputer() {
  if(!vsComputer || !active() || state.white || computerBusy) return;
  computerBusy=true; render();
  const current=gameNumber;
  setTimeout(()=>{
    if(current!==gameNumber) return;
    try {
      const length=state.history.length;
      state=JSON.parse(game.computer());
      computerBusy=false; refreshMessage(); render(); renderHistory();
      if(state.history.length>length) queueComputer();
    } catch(error) {computerBusy=false; console.error(error); hint.textContent="The computer stopped. You can start a fresh game.";}
  },150);
}
function reset(computer) {
  gameNumber++; computerBusy=false; vsComputer=computer;
  for(const [id,selected] of [["computer",computer],["local",!computer]]) {
    const control=get(id);
    control.classList.toggle("primary",selected);
    control.querySelector(".mode-badge").hidden=!selected;
  }
  state=JSON.parse(game.reset(computer?get("difficulty").value:"Standard")); clearSelection(); refreshMessage(); render(); renderHistory();
}
let showingFirstStart = true;
function pointToStart() {
  if (!showingFirstStart) return;
  const layout = get("gameLayout").getBoundingClientRect();
  const prompt = get("firstStartPrompt").getBoundingClientRect();
  const target = get("computer").getBoundingClientRect();
  if (!layout.width || !prompt.width || !target.width) return;
  const right = target.left > prompt.right;
  const x = (right ? prompt.right - 36 : prompt.left + prompt.width / 2) - layout.left;
  const y = (right ? Math.max(prompt.top + 28, Math.min(target.top + target.height / 2, prompt.bottom - 28)) : prompt.bottom - 24) - layout.top;
  const tx = (right ? target.left - 9 : target.left + target.width / 2) - layout.left;
  const ty = (right ? target.top + target.height / 2 : target.top - 9) - layout.top;
  const arrowHead = right ? `M ${tx-18} ${ty-11} L ${tx} ${ty} L ${tx-18} ${ty+11}` :
    `M ${tx-11} ${ty-18} L ${tx} ${ty} L ${tx+11} ${ty-18}`;
  const mid = (y + ty) / 2;
  const shaft = right ? `M ${x} ${y} L ${tx} ${ty}` :
    `M ${x} ${y} C ${x} ${mid} ${tx} ${mid} ${tx} ${ty}`;
  for (const id of ["firstArrowOutline","firstArrowLine"]) get(id).setAttribute("d",shaft+" "+arrowHead);
}
function startGame(computer) {
  reset(computer);
  if (!showingFirstStart) return;
  showingFirstStart = false;
  get("firstStartPrompt").hidden = true;
  get("firstStartArrow").hidden = true;
  board.removeAttribute("inert");
  get("computer").classList.remove("first-start-target");
  get("computer").removeAttribute("aria-describedby");
  get("computerLabel").textContent = "New game vs. computer";
}
document.addEventListener("DOMContentLoaded",async()=>{
  try {
    const python=await loadPyodide({indexURL:"https://cdn.jsdelivr.net/pyodide/v0.28.1/full/"});
    const modules=JSON.parse(get("python-source").textContent);
    python.FS.mkdir("/gorby");
    for(const [name,code] of Object.entries(modules)) python.FS.writeFile("/gorby/"+name,code);
    python.runPython("import sys\nsys.path.insert(0, '/gorby')\nfrom browser_bridge import Game\ngame = Game()");
    game=python.globals.get("game");
    for(const [id,on] of [["sculptedPieces",true],["flatPieces",false]]) {
      get(id).disabled=false;
      get(id).onclick=()=>{
        sculpted=on;
        get("sculptedPieces").setAttribute("aria-pressed",String(on));
        get("flatPieces").setAttribute("aria-pressed",String(!on));
        render();
      };
    }
    get("local").disabled=false; get("computer").disabled=false; get("difficulty").disabled=false;
    get("local").onclick=()=>startGame(false); get("computer").onclick=()=>startGame(true);
    reset(false);
    get("local").classList.remove("primary");
    get("local").querySelector(".mode-badge").hidden=true;
    get("turn").textContent="Ready to start";
    get("gameMode").textContent="No game started";
    pointToStart();
  } catch(error) {
    console.error(error); get("turn").textContent="Game couldn’t start";
    hint.textContent="This playtest needs the Python browser runtime. Check your internet connection, then reopen the file.";
  }
});

window.addEventListener("resize",pointToStart);
if (typeof ResizeObserver === "function") new ResizeObserver(pointToStart).observe(get("gameLayout"));
