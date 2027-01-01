// Exécuter avec node tests/ecc_ui.cjs. DOM et API simulés.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const html = fs.readFileSync(__dirname + '/../web/control.html', 'utf8');
const code = html.split('<script>').find(s => s.startsWith('\n(() => {') && s.includes('eccChoices')).split('</script>')[0];
class Element {
  children = [];
  append(node) { this.children.push(node); }
  replaceChildren() { this.children = []; }
  setAttribute(name, value) { this[name] = value; }
  focus() {}
  set innerHTML(_) { throw Error('HTML non autorisé'); }
}
const nodes = Object.fromEntries([...html.matchAll(/id="(ecc\w+)"/g)].map(m => [m[1], new Element()]));
const ids = ['planner','architect','code-reviewer','python-reviewer','tdd-guide','doc-updater','build-error-resolver'];
const profiles = ids.map(id => ({id,label:id,model:'demo'}));
const {eccForm, eccTask, eccChoices, eccAnswer, eccClear, eccRun, eccStatus} = nodes;
Object.defineProperty(eccForm,'elements',{get:()=>[...eccChoices.children, eccTask, eccClear, eccRun]});
let payload, calls = [], mode = '';
async function fetch(url, options) {
  assert.equal(url, '/api/local/ecc');
  if (!options) return {ok:true,json:async()=>profiles};
  payload = JSON.parse(options.body);
  calls.push(payload);
  if (mode === 'stop') nodes.eccStop.onclick();
  if (mode === 'error' && calls.length === 2) return {ok:false,json:async()=>({erreur:'Refus'})};
  return {ok:true,json:async()=>({model:mode === 'changed' ? 'other':'demo',profile:payload.profile,
    answer:'<img src=x>' + '🚂'.repeat(2100)})};
}
vm.runInNewContext(code, {document:{getElementById:id=>nodes[id],createElement:()=>new Element()},fetch});
setImmediate(async () => {
  assert.equal(eccChoices.children.length,7);
  for (const [i, button] of eccChoices.children.entries()) {
    button.onclick();
    assert.equal(button['aria-pressed'],'true');
    eccTask.value = 'test';
    const result = eccForm.onsubmit({preventDefault(){}});
    assert.ok(eccRun.disabled);
    await result;
    assert.deepEqual(payload,{model:'demo',profile:ids[i],task:'test'});
    assert.ok(eccAnswer.textContent.includes('<img src=x>'));
    assert.ok(eccStatus.textContent.includes('demo'));
    assert.equal(eccRun.disabled,false);
    eccClear.onclick();
    assert.equal(eccTask.value,'');
    assert.equal(eccAnswer.textContent,'');
  }
  const expected = [[0,1,4],[3,2,4],[6,4,5]];
  assert.equal(nodes.eccRoutes.children.length,3);
  for (const [i, button] of nodes.eccRoutes.children.entries()) {
    calls = [];
    button.onclick();
    eccTask.value = 'objectif';
    await eccForm.onsubmit({preventDefault(){}});
    assert.deepEqual(calls.map(x=>x.profile),expected[i].map(index=>ids[index]));
    assert.equal(calls[2].previous.length,2);
    assert.ok(calls.every(c=>c.task==='objectif'));
    for (const entry of calls[2].previous) {
      assert.equal(Array.from(entry.text).length,2000);
      assert.equal(entry.shortened,true);
    }
    assert.equal(nodes.eccSave.disabled,false);
  }
  for (mode of ['stop','error','changed']) {
    calls = [];
    await eccForm.onsubmit({preventDefault(){}});
    assert.equal(calls.length,mode==='error'?2:1);
    assert.equal(nodes.eccSave.disabled,mode==='changed');
    assert.equal(eccRun.disabled,false);
    assert.ok(eccStatus.textContent.includes({stop:'Arrêt',error:'Refus',changed:'incohérente'}[mode]));
  }
  console.log('7 profils, 3 parcours, arrêt, erreur et modèle incohérent validés');
});
