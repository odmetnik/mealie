"""Regression test for the generated statistics dashboard. Requires Node.js."""
import json
import shutil
import subprocess
import unittest
from build_private_preview import build

@unittest.skipUnless(shutil.which("node"), "Node.js is required")
class StatisticsTest(unittest.TestCase):
    def test_statistics(self):
        rows = [
            {"source_id":"a","recipe":{"name":"A","recipeCategory":["Salata","Salate"],"recipeIngredient":["x"],"recipeInstructions":["y"],"inLanguage":"hr"},"source":"test","license":"test","image_url":"https://example.org/a.jpg"},
            {"source_id":"a","recipe":{"name":"B","recipeCategory":["Desert"],"recipeIngredient":[],"recipeInstructions":[],"inLanguage":"hr-HR"}}
        ]
        html = build(rows)
        self.assertIn('id="stats"', html)
        data = html.split('id="data">',1)[1].split('</script>',1)[0]
        js = html.split('</script><script>',1)[1].split('</script>',1)[0]
        js = js[js.index("const arr="):js.index("let page=0;const size=24;")]
        harness = """
const rows=DATA;
const nodes=new Map();
function node(tag){return {tag,children:[],style:{},append(...x){this.children.push(...x)},replaceChildren(...x){this.children=x},setAttribute(){},showModal(){this.open=true},close(){this.open=false}}}
const document={createElement:node};
const $=id=>{if(!nodes.has(id))nodes.set(id,node(id));return nodes.get(id)};
let page=1, rendered=false;
function render(){rendered=true}
""".replace("DATA",data)
        checks = """
const assert=require('node:assert/strict');
$('stats').onclick();
const b=$('planBody'), grid=b.children[1];
const values=Object.fromEntries(grid.children.map(c=>[c.children[1].textContent,c.children[0].textContent]));
assert.equal(values['Ukupno recepata'],'2');
assert.equal(values['Jedinstveni ID-ovi'],'1');
assert.equal(values['Ponovljeni ID-ovi'],'1');
assert.equal(values['Kategorije'],'2');
assert.equal(values['Kandidati fotografija (prepoznata polja)'],'1');
assert.equal(values['Potvrđene fotografije'],'0');
assert.equal(values['Oznaka hrvatskog jezika'],'2');
assert.equal(values['Nedostaje naziv, sastojci ili priprema'],'1');
const sal=b.children.find(x=>x.children?.[0]?.textContent==='Salate · 1');
assert.ok(sal);
sal.children[0].onclick();
assert.equal($('cat').value,'Salate');
assert.equal(page,0);
assert.ok(rendered);
"""
        subprocess.run(["node","-e",harness+js+checks],check=True)

if __name__ == "__main__":
    unittest.main()
