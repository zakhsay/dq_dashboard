// Découpage des documents Markdown du corpus par section (nœud Code de W1).
// Chaque section devient un élément portant ses métadonnées (source, titre, domaine, version, date, section) ;
// le découpeur récursif de n8n découpe ensuite les sections longues (~500 tokens, chevauchement 50).
// Le texte de chaque section est préfixé par « titre du document — chemin de section » pour que chaque morceau
// reste compréhensible isolément. Testé hors n8n : node n8n/code/test_decouper_sections.js

function lireEnTete(texte) {
  const meta = {};
  const m = texte.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n/);
  if (!m) return { meta, corps: texte };
  for (const ligne of m[1].split(/\r?\n/)) {
    const kv = ligne.match(/^(\w+)\s*:\s*(.*)$/);
    if (kv) meta[kv[1]] = kv[2].trim();
  }
  return { meta, corps: texte.slice(m[0].length) };
}

function decouperSections(texte, source) {
  const { meta, corps } = lireEnTete(texte);
  let titre = meta.titre || source;
  const chemin = [];          // [titre H2, titre H3]
  let contenu = [];
  const sections = [];
  const emettre = () => {
    const c = contenu.join('\n').trim();
    if (c) {
      const section = chemin.filter(Boolean).join(' > ') || 'Introduction';
      sections.push({
        texte: `${titre} — ${section}\n\n${c}`,
        source, titre, section,
        domaine: meta.domaine || '', version: meta.version || '', date: meta.date || '',
      });
    }
    contenu = [];
  };
  for (const ligne of corps.split(/\r?\n/)) {
    const h = ligne.match(/^(#{1,3})\s+(.*)$/);
    if (!h) { contenu.push(ligne); continue; }
    emettre();
    const niveau = h[1].length;
    if (niveau === 1) { titre = h[2].trim(); chemin.length = 0; }
    else if (niveau === 2) { chemin[0] = h[2].trim(); chemin.length = 1; }
    else { chemin[1] = h[2].trim(); }
  }
  emettre();
  return sections;
}

// ---- Exécution dans n8n (le code est enveloppé par n8n dans une fonction asynchrone) ----
const sortie = [];
const items = $input.all();
for (let i = 0; i < items.length; i++) {
  const binaire = items[i].binary.data;
  const texte = (await this.helpers.getBinaryDataBuffer(i, 'data')).toString('utf8');
  for (const s of decouperSections(texte, binaire.fileName)) sortie.push({ json: s });
}
return sortie;
