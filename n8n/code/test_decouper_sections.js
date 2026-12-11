// node n8n/code/test_decouper_sections.js : imprime le nombre de sections par document (JSON) pour comparaison
const fs = require('fs');
const path = require('path');
// Seule la partie fonctionnelle (avant l'exécution n8n) est évaluée hors n8n
const source = fs.readFileSync(path.join(__dirname, 'decouper_sections.js'), 'utf8').split('// ---- Exécution dans n8n')[0];
const decouperSections = new Function(`${source}\nreturn decouperSections;`)();
const dossier = path.join(__dirname, '..', '..', 'rag_docs');
const res = {};
for (const f of fs.readdirSync(dossier).filter((f) => f.endsWith('.md')).sort()) {
  const s = decouperSections(fs.readFileSync(path.join(dossier, f), 'utf8'), f);
  res[f] = { sections: s.length, premiere: s[0].section, domaine: s[0].domaine, caracteres_max: Math.max(...s.map((x) => x.texte.length)) };
}
console.log(JSON.stringify(res, null, 1));
