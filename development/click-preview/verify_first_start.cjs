const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const html = fs.readFileSync(process.argv[2], 'utf8');
const assets = path.resolve(process.argv[3]);
const {loadPyodide} = require(path.join(assets, 'pyodide.js'));
const scripts = [...html.matchAll(/<script\b[^>]*>([\s\S]*?)<\/script>/g)];
const source = scripts.find(m => m[0].startsWith('<script id="python-source"'))[1];
const ui = scripts.find(m => m[1].startsWith('"use strict";\n/* Original vector pieces'))[1];
const ids = new Map();
let focused, initialize;
class Element {
    constructor() {
        this.children = [];
        this.attributes = {};
        this.dataset = {};
        this.classList = new Set();
        this.classList.remove = key => this.classList.delete(key);
        this.classList.toggle = (key, on) => on ? this.classList.add(key) : this.classList.delete(key);
    }
    removeAttribute(k) {delete this.attributes[k];}
    getBoundingClientRect(){return this.rect||{};}
    setAttribute(k, v) {this.attributes[k] = v;}
    append(...args) {this.children.push(...args);}
    replaceChildren(...args) {this.children = args;}
    get childElementCount() {return this.children.length;}
    focus() {focused = this;}
    querySelector(s) {
        assert.equal(s,'.mode-badge');
        return this.badge ||= new Element();
    }
    click() {if (!this.disabled) this.onclick();}
}
const at = id => {
    if (!ids.has(id)) ids.set(id, new Element());
    return ids.get(id);
};
const document = {
    getElementById:at,
    createElement:()=>new Element(),
    createElementNS:()=>new Element(),
    createDocumentFragment:()=>new Element(),
    addEventListener:(event, f)=>{assert.equal(event, 'DOMContentLoaded'); initialize=f;},
};
at('python-source').textContent=source;
at('difficulty').value='Standard';
assert.match(html, /CLICK<br>“FIRST START<br>NEW GAME”/);
assert.match(html, /id="computerLabel">FIRST START NEW GAME</);
assert.match(html, /id="board"[^>]+ inert/);
let resize;
const window={addEventListener(name,fn){assert.equal(name,'resize');resize=fn;}};
at('computerLabel').textContent='FIRST START NEW GAME';
at('firstStartPrompt').hidden=at('firstStartArrow').hidden=false;
at('board').setAttribute('inert','');
at('gameLayout').rect={left:20,top:80,width:1000};
at('firstStartPrompt').rect={left:20,top:200,right:640,bottom:820,width:620};
at('computer').rect={left:680,top:260,width:200,height:50};

const square = c => at('board').children.find(e=>e.attributes['aria-label'].startsWith(c+','));
(async()=>{
    const pyo=await loadPyodide({indexURL:assets+'/'});
    vm.runInNewContext(ui, {document,console,loadPyodide:async()=>pyo,gorbyRuntimeURL:assets+'/',setTimeout,window});
    await initialize();
    assert.equal(at('turn').textContent,'Ready to start');
    assert.equal(at('firstStartPrompt').hidden,false);
    assert.match(at('firstArrowLine').attributes.d, /L 651 205 L/);
    at('computer').rect={left:20,top:920,width:200,height:50};
    resize();
    assert.match(at('firstArrowLine').attributes.d, /L 100 831 L/);
    assert.equal(at('board').children.length,64);
    assert.equal(at('board').children.filter(e=>/, (White|Black) (King|Queen|Rook|Bishop|Knight|Pawn)/.test(e.attributes['aria-label'])).length,32);
    assert.equal(at('computer').disabled,false);
    at('computer').click();
    assert.equal(at('firstStartPrompt').hidden,true);
    assert.equal(at('firstStartArrow').hidden,true);
    assert.equal(at('board').attributes.inert,undefined);
    assert.equal(at('computerLabel').textContent,'New game vs. computer');
    assert.equal(at('turn').textContent,'White to move');
    square('i6').click();
    assert.match(square('i8').attributes['aria-label'],/legal destination/);
    square('i8').click();
    assert.match(at('lastMove').textContent,/White Pawn i6 → i8/);
    let tries=40;
    while(!/Black Pawn/.test(at('lastMove').textContent) && tries--) await new Promise(r=>setTimeout(r,50));
    assert.match(at('lastMove').textContent,/Black Pawn e11 → e9/);
    assert.equal(at('turn').textContent,'White to move');
    assert.equal(at('log').children[0].children.length,2);
    // A new page can also dismiss the prompt by choosing local play.
    ids.clear();
    at('python-source').textContent=source;
    at('difficulty').value='Standard';
    at('firstStartPrompt').hidden=at('firstStartArrow').hidden=false;
    at('board').setAttribute('inert','');
    vm.runInNewContext(ui,{document,console,loadPyodide:async()=>pyo,gorbyRuntimeURL:assets+'/',setTimeout,window});
    // The same runtime has already created /gorby; remove it before fresh startup.
    for(const name of Object.keys(JSON.parse(source))) pyo.FS.unlink('/gorby/'+name);
    pyo.FS.rmdir('/gorby');
    await initialize();
    at('local').click();
    assert.equal(at('firstStartPrompt').hidden,true);
    assert.equal(at('gameMode').textContent,'Current game: Two players');
    square('i6').click(); square('i8').click();
    assert.equal(at('turn').textContent,'Black to move');
    assert.equal(at('log').children[0].children.length,1);
    console.log('Arrow tracks desktop and stacked layouts, dismisses for both modes, and both accept a first move.');
})().catch(e=>{console.error(e);process.exitCode=1;});
