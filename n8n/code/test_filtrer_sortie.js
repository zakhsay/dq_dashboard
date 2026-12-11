// Tests du garde-fou de sortie de W2 : node n8n/code/test_filtrer_sortie.js
const { filtrerSortie } = require('./filtrer_sortie.js');
const cas = require('./cas_filtrer_sortie.json');
let echecs = 0;
for (const c of cas) {
  const r = filtrerSortie(c.reponse);
  const ok = r.filtre === c.filtre && (!c.motif || r.motif === c.motif);
  if (!ok) { echecs++; console.log('ÉCHEC', JSON.stringify(c.reponse), '->', JSON.stringify(r)); }
}
console.log(`${cas.length - echecs}/${cas.length} cas conformes`);
process.exit(echecs ? 1 : 0);
