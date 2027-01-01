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
const profiles = Array.from({length:7}, (_,i) => ({id:String(i),label:'Profil '+i,model:'demo'}));
const {eccForm, eccTask, eccChoices, eccAnswer, eccClear, eccRun, eccStatus} = nodes;
Object.defineProperty(eccForm,'elements',{get:()=>[...eccChoices.children, eccTask, eccClear, eccRun]});
let payload;
async function fetch(url, options) {
  assert.equal(url, '/api/local/ecc');
  if (!options) return {ok:true,json:async()=>profiles};
  payload = JSON.parse(options.body);
  return {ok:true,json:async()=>({model:'demo',answer:'<img src=x>'})};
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
    assert.deepEqual(payload,{model:'demo',profile:String(i),task:'test'});
    assert.equal(eccAnswer.textContent,'<img src=x>');
    assert.ok(eccStatus.textContent.includes('demo'));
    assert.equal(eccRun.disabled,false);
    eccClear.onclick();
    assert.equal(eccTask.value,'');
    assert.equal(eccAnswer.textContent,'');
  }
  console.log('7 profils testés');
});
