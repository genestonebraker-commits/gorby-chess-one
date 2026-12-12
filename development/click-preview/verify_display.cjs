/* Offline acceptance test. Run with PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH set
   for a custom Chromium, and a generated engine replay case JSON file. */
const {chromium}=require('playwright'), {pathToFileURL}=require('node:url');
const assert=require('node:assert/strict'), fs=require('node:fs');
const [html,cases]=process.argv.slice(2);
const saved=JSON.parse(fs.readFileSync(cases));
const caps=s=>s[0].toUpperCase()+s.slice(1);
(async()=>{
 const options=process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH?{executablePath:process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH,args:['--no-sandbox']}:{};
 const browser=await chromium.launch(options);
 try {
  const p=await browser.newPage({offline:true,viewport:{width:1280,height:820},reducedMotion:'reduce'});
  const errors=[], network=[];
  p.on('pageerror',e=>errors.push(e.message));
  p.on('request',r=>{if(/^https?:/.test(r.url()))network.push(r.url())});
  await p.goto(pathToFileURL(html).href,{waitUntil:'domcontentloaded'});
  const sq=name=>p.locator('#board .sq[aria-label^="'+name+',"]');
  const txt=id=>p.locator(id).textContent();
  const allSquaresEven=()=>p.locator('#board .sq').evaluateAll(nodes=>{
   const rects=nodes.map(n=>n.getBoundingClientRect());
   return rects.every(r=>Math.abs(r.width-r.height)<1&&Math.abs(r.width-rects[0].width)<1);
  });
  await p.getByText('White to move',{exact:true}).waitFor({timeout:12000});
  assert.equal(await p.locator('#board .sq .white,#board .sq .black').count(),32);
  assert.equal(await p.locator('#board .last-from,#board .last-to,#board .in-check').count(),0);
  assert.equal(await p.locator('#checkAlert').isVisible(),false);
  assert.match(await txt('#whitePowers'),/White kingNo acquired powers/);
  assert.match(await txt('#blackPowers'),/Black kingNo acquired powers/);
  assert.equal(await p.locator('.sq.has-king .king-marker.absent').count(),6);
  const knightStyles=()=>p.locator('.sq[aria-label*=" Knight"] .piece').evaluateAll(nodes=>nodes.map(n=>({
   label:n.querySelector('.piece-side').textContent,
   symbol:n.querySelector('.piece-symbol')?.textContent||n.querySelector('.sculpted-symbol').dataset.kind,
   radius:getComputedStyle(n).borderRadius,
   ink:getComputedStyle(n).color,
   plate:getComputedStyle(n).backgroundColor,
  })).sort((a,b)=>a.label.localeCompare(b.label)));
  assert.equal(await p.locator('.sculpted-symbol').count(),32);
  assert.equal(await allSquaresEven(),true);
  assert.equal(await p.locator('#capturedWhite').textContent(),'None yet');
  assert.equal(await p.locator('#capturedBlack').textContent(),'None yet');
  await p.locator('#flatPieces').click();
  assert.equal(await p.locator('.sculpted-symbol').count(),0);
  const initialKnights=await knightStyles();
  assert.deepEqual(initialKnights.map(k=>k.label),['B','B','W','W']);
  assert.ok(initialKnights.every(k=>k.symbol==='♞'));
  assert.notEqual(initialKnights[0].radius,initialKnights[2].radius);
  assert.notEqual(initialKnights[0].plate,initialKnights[2].plate);
  assert.notEqual(initialKnights[0].ink,initialKnights[2].ink);
  await p.locator('#sculptedPieces').click();
  assert.deepEqual((await knightStyles()).map(k=>k.symbol),['N','N','N','N']);
  await p.locator('#computer').click();
  await sq('i6').click();
  await sq('i8').click();
  await p.locator('#log li').nth(1).waitFor({timeout:8000});
  assert.match(await txt('#lastMove'),/Black Pawn e11 → e9/);
  assert.equal(await p.locator('.last-from').getAttribute('aria-label').then(s=>s.split(',')[0]),'e11');
  assert.equal(await p.locator('.last-to').getAttribute('aria-label').then(s=>s.split(',')[0]),'e9');
  assert.equal(await txt('#turn'),'White to move');
  console.log('Computer reply, both endpoints and next turn verified offline.');
  await p.locator('#local').click();
  let seen=new Set(), checkedMoves=0, clearedChecks=0, previousCheck=false;
  const moves=saved['seed-9'], captures={White:{},Black:{}};
  let toggledMidGame=false;
  for (let i=0;i<moves.length;i++){
   const m=moves[i];
   await sq(m.start).click();
   if(m.action) await p.getByRole('button',{name:caps(m.action),exact:true}).click();
   assert.match(await sq(m.end).getAttribute('aria-label'),/legal destination/, 'move '+(i+1));
   await sq(m.end).click();
   if(await p.locator('#choices button').count()){
    const name=m.restore?'Restore at '+m.restore:m.promotion?'Promote to Queen':'Capture without restoring';
    await p.getByRole('button',{name,exact:true}).click();
   }
   if(m.capture){
    const found=captures[m.actor], kind=m.capture.toUpperCase();
    found[kind]=(found[kind]||0)+1;
   }
   const gotCapture=actor=>p.locator('#captured'+actor+' .capture-chip').evaluateAll(chips=>Object.fromEntries(
      chips.map(n=>[n.dataset.kind,Number(n.dataset.count)])));
   assert.deepEqual(await gotCapture('White'),captures.White);
   assert.deepEqual(await gotCapture('Black'),captures.Black);
   if(i===39){
    const before=await p.locator('#board .sq').evaluateAll(ns=>ns.map(n=>n.getAttribute('aria-label')));
    await p.locator('#flatPieces').click();
    assert.equal(await p.locator('.sculpted-symbol').count(),0);
    await p.locator('#sculptedPieces').click();
    assert.deepEqual(await p.locator('#board .sq').evaluateAll(ns=>ns.map(n=>n.getAttribute('aria-label'))),before);
    assert.deepEqual(await gotCapture('White'),captures.White);
    assert.deepEqual(await gotCapture('Black'),captures.Black);
    toggledMidGame=true;
   }
   const v=await p.evaluate(()=>{
    const byId=id=>document.getElementById(id);
    const loc=c=>[...document.querySelectorAll(c)].map(n=>n.getAttribute('aria-label').split(',')[0]);
    const powers=id=>[...byId(id).querySelectorAll('.power')].map(n=>[n.textContent,getComputedStyle(n).color]);
    const markers=side=>[...document.querySelectorAll('.sq.has-king[aria-label*="'+side+' King"] .king-marker')].map(n=>({
      label:n.textContent,on:n.classList.contains('present'),off:n.classList.contains('absent'),
      color:getComputedStyle(n).backgroundColor, slash:getComputedStyle(n,'::after').content
    }));
    const list=byId('log');
    return {from:loc('.sq.last-from'),to:loc('.sq.last-to'),checked:loc('.sq.in-check'),
      turn:byId('turn').textContent,check:byId('checkAlert').hidden?'':byId('checkAlert').textContent,
      white:powers('whitePowers'),black:powers('blackPowers'),whiteMarkers:markers('White'),blackMarkers:markers('Black'),notice:byId('powerNotice').textContent,
      historyLength:list.children.length,first:list.firstChild.textContent,firstNo:list.firstChild.value,
      move:byId('lastMove').textContent,
      sidesMatch:[...document.querySelectorAll('.sq .piece-side')].every(n=>{
        const l=n.closest('.sq').getAttribute('aria-label');
        return n.textContent===(l.includes(', White ')?'W':'B');
      })};
   });
   assert.equal(v.sidesMatch,true);
   assert.deepEqual(v.from,[m.start]); assert.deepEqual(v.to,[m.end]);
   assert.deepEqual(v.checked.sort(),m.checked.map(x=>x[1]).sort());
   assert.equal(v.historyLength,i+1);assert.equal(v.firstNo,i+1);
   assert.ok(v.move.includes(m.start)&&v.move.includes(m.end));
   if(m.status==='checkmate'){
    assert.equal(v.turn,(m.turn==='White'?'Black':'White')+' wins by checkmate');
    assert.match(v.check,/^CHECKMATE/);
   } else assert.equal(v.turn,m.turn+' to move');
   if(m.checked.length){
    checkedMoves++; assert.match(v.check,/^CHECK/);
    for(const [side,square] of m.checked){assert.ok(v.check.includes(side+' king on '+square));}
   } else { assert.equal(v.check,''); if(previousCheck)clearedChecks++; }
   previousCheck=!!m.checked.length;
   const colors={Rook:'rgb(255, 172, 178)',Bishop:'rgb(255, 226, 128)',Knight:'rgb(165, 202, 255)'};
   for(const [actual,expected] of [[v.white,m.powers[0]],[v.black,m.powers[1]]]){
    assert.deepEqual(actual.map(x=>x[0]).sort(),expected.sort());
    for(const [power,color] of actual) assert.equal(color,colors[power]);
   }
   for(const [actual,expected] of [[v.whiteMarkers,m.powers[0]],[v.blackMarkers,m.powers[1]]]){
    const keys=['Rook','Bishop','Knight'], colors=['rgb(255, 129, 140)','rgb(255, 223, 84)','rgb(140, 199, 255)'];
    assert.deepEqual(actual.map(x=>x.label),['R','B','N']);
    for(let j=0;j<keys.length;j++){
     const available=expected.includes(keys[j]), mark=actual[j];
     assert.equal(mark.on,available);
     assert.equal(mark.off,!available);
     assert.equal(mark.color,available?colors[j]:'rgb(48, 56, 54)');
     assert.equal(mark.slash,available?'none':'""');
    }
   }
   for(const [side,verb,power] of m.changes){
    const expected=side+' king '+verb+' '+power+' power.';
    assert.ok(v.notice.includes(expected),v.notice);
    assert.ok(v.first.includes(expected),v.first);
    seen.add(verb+' '+power);
   }
  }
  assert.equal(toggledMidGame,true);
  assert.ok(Object.keys(captures.White).length&&Object.keys(captures.Black).length);
  console.log('Both capture boxes matched every move, including after a mid-game style change.');
  assert.equal(seen.size,6);assert.ok(clearedChecks>0);
  assert.equal(await p.locator('#log li').last().getAttribute('value'),'1');
  console.log(moves.length+' real moves verified; '+checkedMoves+' checked positions, '+clearedChecks+' check clearances, and gains/losses of all three powers.');
  await p.locator('#local').click();
  assert.equal(await p.locator('#log li').count(),0);assert.equal(await txt('#powerNotice'),'');
  assert.equal(await p.locator('.last-from,.last-to,.in-check').count(),0);
  assert.equal(await txt('#turn'),'White to move');
  await p.setViewportSize({width:390,height:844});
  assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
  assert.equal(await p.locator('.sq.has-king .king-marker.absent').count(),6);
  assert.equal(await p.locator('.sq.has-king .king-markers').evaluateAll(strips=>strips.every(strip=>{
    const tile=strip.parentElement.getBoundingClientRect();
    return [...strip.children].every(b=>{const r=b.getBoundingClientRect();return r.width>=8&&r.left>=tile.left&&r.right<=tile.right&&r.bottom<=tile.bottom;});
  })),true);
  assert.equal(await p.locator('#capturedWhite').textContent(),'None yet');
  assert.equal(await p.locator('#capturedBlack').textContent(),'None yet');
  assert.equal(await p.locator('.sculpted-symbol').count(),32);
  assert.equal(await allSquaresEven(),true);
  await p.locator('#flatPieces').click();
  assert.deepEqual(await knightStyles(),initialKnights);
  await p.locator('#sculptedPieces').click();
  assert.equal(await p.locator('.sq .piece-side').evaluateAll(tags=>tags.every(n=>{
   const r=n.getBoundingClientRect(),tile=n.closest('.sq').getBoundingClientRect();
   return r.width>=9&&r.right<=tile.right&&r.bottom<=tile.bottom&&r.left>=tile.left;
  })),true);
  console.log('Knights have the same horse silhouette and distinct shape, contrast, and W/B labels at both viewport sizes.');
  console.log('Both kings’ markers matched actual powers every move; crossed-out markers fit on mobile.');
  assert.deepEqual(network,[]);assert.deepEqual(errors,[]);
  console.log('Reset, mobile width, and zero external requests verified.');
 } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
