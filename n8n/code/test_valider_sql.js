// Tests du validateur SQL de W2 : node n8n/code/test_valider_sql.js
const { validerRequete } = require('./valider_sql.js');
const cas = require('./cas_valider_sql.json');
let echecs = 0;
for (const c of cas) {
  const r = validerRequete(c.requete);
  const ok = r.ok === c.ok && (!c.contient || (r.requete || '').includes(c.contient));
  if (!ok) { echecs++; console.log('ÉCHEC', JSON.stringify(c.requete), '->', JSON.stringify(r)); }
}
console.log(`${cas.length - echecs}/${cas.length} cas conformes`);
process.exit(echecs ? 1 : 0);
