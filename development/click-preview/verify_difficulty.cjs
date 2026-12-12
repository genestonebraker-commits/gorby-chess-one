/* Verify the three choices and the in-game rules through the actual launch page. */
const {chromium} = require('playwright');
const {pathToFileURL} = require('node:url');
const assert = require('node:assert/strict');

(async () => {
  const opts = process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH ?
    {executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH, args:['--no-sandbox']} : {};
  const browser = await chromium.launch(opts);
  try {
    const page = await browser.newPage({offline:true,viewport:{width:1280,height:820}});
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto(pathToFileURL(process.argv[2]).href);
    const level = page.getByLabel('New computer game difficulty:');
    const current = page.locator('#gameMode');
    const moves = page.locator('#log li');
    const square = name => page.locator('#board .sq[aria-label^="' + name + ',"]');
    const rules = page.locator('#rules');
    const computer = page.locator('#computer'), local = page.locator('#local');
    const activeMode = async (active, other) => {
      assert.match(await active.getAttribute('class'), /\bprimary\b/);
      assert.doesNotMatch(await other.getAttribute('class'), /\bprimary\b/);
      const badge = active.locator('.mode-badge');
      assert.equal(await badge.textContent(), 'Active');
      assert.equal(await badge.isVisible(), true);
      assert.equal(await other.locator('.mode-badge').isVisible(), false);
      assert.notEqual(await active.evaluate(n=>getComputedStyle(n).backgroundColor),
                      await other.evaluate(n=>getComputedStyle(n).backgroundColor));
    };
    await page.locator('#computer:enabled').waitFor();
    await activeMode(local, computer);
    assert.equal(await current.textContent(), 'Current game: Two players');
    assert.equal(await level.inputValue(), 'Standard');
    const responses = {};
    for (const difficulty of ['Easy', 'Standard', 'Hard']) {
      await level.selectOption(difficulty);
      await page.getByRole('button',{name:'New game vs. computer'}).click();
      assert.equal(await current.textContent(), 'Current game: ' + difficulty + ' computer');
      await activeMode(computer, local);
      assert.equal(await moves.count(), 0);
      await square('i6').click();
      await square('i8').click();
      await moves.nth(1).waitFor({timeout:15000});
      responses[difficulty] = await moves.first().textContent();
      const board = await page.locator('#board .sq').evaluateAll(nodes => nodes.map(n => n.getAttribute('aria-label')));
      await page.locator('#rules summary').click();
      assert.equal(await rules.getAttribute('open'), '');
      assert.match(await rules.textContent(), /King powers|Castling/);
      assert.equal(await moves.count(), 2);
      assert.deepEqual(await page.locator('#board .sq').evaluateAll(nodes => nodes.map(n => n.getAttribute('aria-label'))), board);
      await page.locator('#rules summary').press('Enter');
      assert.equal(await rules.getAttribute('open'), null);
    }
    assert.match(responses.Standard, /Black Pawn e11 → e9/);
    assert.ok(new Set(Object.values(responses)).size >= 2);
    await level.selectOption('Easy');
    assert.match(await current.textContent(), /Hard/);
    assert.equal(await moves.count(), 2);
    await page.getByRole('button',{name:'New two-player game'}).click();
    assert.equal(await current.textContent(), 'Current game: Two players');
    assert.equal(await moves.count(), 0);
    await activeMode(local, computer);
    await square('i6').click();
    await square('i8').click();
    assert.equal(await page.locator('#turn').textContent(), 'Black to move');
    await square('i11').click();
    await square('i9').click();
    assert.equal(await page.locator('#turn').textContent(), 'White to move');
    assert.equal(await moves.count(), 2);
    assert.match(await moves.first().textContent(), /Black Pawn i11 → i9/);
    await activeMode(local, computer);
    assert.deepEqual(errors, []);
    console.log(responses, 'Rules opened and closed without changing the game.');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
