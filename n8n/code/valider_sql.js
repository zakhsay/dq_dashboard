// Validation de la requête SQL générée par l'agent, avant exécution (nœud Code de W2).
// Règles : une seule instruction SELECT, sur V_DQ_KPI_AGENCE / V_DQ_REGLES uniquement, sans commentaire ni mot-clé
// d'écriture ou d'administration ; TOP 100 ajouté si absent (SQL Server ne connaît pas LIMIT : un LIMIT n final est
// converti en TOP n). Les droits du login dq_agent_ro restent la seconde barrière.
// Ce fichier est aussi testé hors n8n : node n8n/code/test_valider_sql.js

const VUES = ['V_DQ_KPI_AGENCE', 'V_DQ_REGLES'];
const MAX_LIGNES = 100;
const INTERDITS = [
  'INSERT', 'UPDATE', 'DELETE', 'MERGE', 'DROP', 'ALTER', 'CREATE', 'TRUNCATE', 'EXEC', 'EXECUTE', 'GRANT',
  'REVOKE', 'DENY', 'INTO', 'OPENROWSET', 'OPENQUERY', 'OPENDATASOURCE', 'BULK', 'SHUTDOWN', 'DBCC', 'WAITFOR',
  'BACKUP', 'RESTORE', 'KILL', 'DECLARE', 'SET', 'USE', 'UNION', 'INFORMATION_SCHEMA',
];

function refus(motif) {
  return { ok: false, motif };
}

function validerRequete(brute) {
  let sql = String(brute ?? '').trim().replace(/;+\s*$/, '').trim();
  if (!sql) return refus('requête vide');
  if (sql.length > 2000) return refus('requête trop longue');
  if (/--|\/\*|\*\//.test(sql)) return refus('les commentaires SQL ne sont pas autorisés');

  // Les chaînes littérales sont neutralisées avant l'analyse des mots-clés et des objets
  const sansLitteraux = sql.replace(/N?'(?:[^']|'')*'/g, "''");
  if (/'/.test(sansLitteraux.replace(/''/g, ''))) return refus('chaîne de caractères non fermée');
  if (sansLitteraux.includes(';')) return refus('une seule instruction est autorisée');
  if (!/^SELECT\b/i.test(sansLitteraux)) return refus('seules les requêtes SELECT sont autorisées');

  for (const mot of INTERDITS) {
    if (new RegExp(`\\b${mot}\\b`, 'i').test(sansLitteraux)) return refus(`mot-clé interdit : ${mot}`);
  }
  if (/@@|\bsys\.|\bxp_|\bsp_/i.test(sansLitteraux)) return refus('objet système interdit');

  // Toute table du schéma (REF_*, DQ_*, DIM_*) est interdite, même hors FROM (jointure par virgule, sous-requête)
  const objet = sansLitteraux.match(/(?<![\w])(REF_|DQ_|DIM_)\w+/i);
  if (objet) return refus(`objet non autorisé : ${objet[0]}`);

  const sources = [...sansLitteraux.matchAll(/\b(?:FROM|JOIN)\s+([\[\]\w.]+)/gi)].map((m) =>
    m[1].replace(/[\[\]]/g, '').split('.').pop().toUpperCase());
  if (sources.length === 0) return refus('aucune vue interrogée');
  const autres = sources.filter((s) => !VUES.includes(s));
  if (autres.length) return refus(`seules les vues ${VUES.join(' et ')} sont autorisées (reçu : ${autres.join(', ')})`);

  // Limitation du nombre de lignes
  const limit = sansLitteraux.match(/\bLIMIT\s+(\d+)\s*$/i);
  if (limit) sql = sql.replace(/\bLIMIT\s+\d+\s*$/i, '').trim();
  const top = sansLitteraux.match(/^SELECT\s+(?:DISTINCT\s+)?TOP\s*\(?\s*(\d+)/i);
  if (top) {
    if (Number(top[1]) > MAX_LIGNES) sql = sql.replace(/(\bTOP\s*\(?\s*)\d+/i, `$1${MAX_LIGNES}`);
  } else {
    const n = Math.min(limit ? Number(limit[1]) : MAX_LIGNES, MAX_LIGNES);
    sql = sql.replace(/^SELECT\s+(DISTINCT\s+)?/i, (m, d) => `SELECT ${d ? 'DISTINCT ' : ''}TOP ${n} `);
  }
  return { ok: true, requete: sql, vues: [...new Set(sources)].join(';') };
}

// Hors n8n (tests Node) : export de la fonction
if (typeof $input === 'undefined') {
  module.exports = { validerRequete };
  return;
}

// Dans n8n : une requête en entrée (champ « requete » transmis par l'outil de l'agent)
return $input.all().map((item) => ({ json: validerRequete(item.json.requete) }));
