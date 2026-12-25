// Never infer No for a historical listing or an omitted field. Older listings called the
// icon 'thumbnail'; keep reading their approved artwork without changing its ownership.
export function unpack(row) {
  const description=typeof row.description==='string'?row.description.replace(/(?:^|\n)(?:[ \t]*(?:made|created) (?:with|using) generative ai[.!]?[ \t]*\n?)+$/i,'').trimEnd():row.description;
  return { ...row, description, icon: row.icon ?? row.thumbnail,
    usesAI: typeof row.usesAI === 'boolean' ? row.usesAI : null };
}

export function submission({ disclosure, title, description, category, icon, download }) {
  if (!['Yes', 'No'].includes(disclosure)) throw Error('Choose Yes or No for generative AI.');
  return { title, description, category, icon, download, usesAI: disclosure === 'Yes' };
}
