#!/usr/bin/env node
// Read-only Registry diagnostic. No dependencies. Node.js >= 18.
// Usage: node registry_input_inventory.mjs examples/registry/global_spec.json
import fs from 'node:fs';
import { pathToFileURL } from 'node:url';

export function audit(s) {
  const c = s.rules.data_provider_backend.constants;
  const m = s.models, values = m.OwnerValues.fields, req = m.OwnerRequest.fields;
  const pos = c.OWNER_FORM_POSITION_MARK.value, rows = c.OWNER_FORM_FIELDS.value;
  const esc = x => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  function leaves(t, p, seen = []) {
    t = t.split(' = ')[0].trim().replace(/\s*\|\s*None$/, '');
    const tuple = t.match(/^tuple\[(.+),\s*\.\.\.\]$/);
    if (tuple) return leaves(tuple[1], p + '.' + pos, seen);
    const d = m[t];
    if (!d || d.kind === 'enum') return [p];
    if (seen.includes(t)) throw Error('Recursive model: ' + t);
    if (d.kind === 'discriminated_union')
      return [...new Set(d.variants.flatMap(v => leaves(v, p, [...seen, t])))];
    if (d.fields) return Object.entries(d.fields).flatMap(([k, v]) => leaves(v, p + '.' + k, [...seen, t]));
    throw Error('Unsupported model: ' + t);
  }
  const paths = Object.entries(values).flatMap(([k, t]) => leaves(t, k));
  const codecs = new Set(rows.map(x => x.carrier + ':' + x.name));
  const notes = s.notes.map((n, index) => ({n, index}));
  const orch = notes.filter(x => /^(OwnerActionStep\.run|OwnerRequestStep\.run): \[ORCHESTRATION\]/.test(x.n));
  const key = Object.keys(values).sort((a, b) => b.length - a.length).map(esc).join('|');
  const direct = new RegExp(`\\b(?:values['’]|their)\\s+(${key})\\b(?: facts)?((?:\\s*(?:,\\s*|\\band\\s+)\\s*(?:${key})\\b(?: facts)?)*)`, 'g');
  const tail = new RegExp(`\\b(?:${key})\\b`, 'g');
  const control = new Map(c.OWNER_ACTION_CONTROLS.value.map(x => [x.action, x.control]));
  const actions = c.OWNER_ACTIONS.value.map(a => {
    const refs = [], root = new Set();
    for (const e of orch) {
      for (const f of e.n.split(/;\s*(?:and\s+)?(?:for|For)\s+the\s+/)) {
        const marker = f.match(/\b([A-Z][A-Z_]+) member of = models\.OwnerAction\b/);
        if (!marker || marker[1] !== a.action.toUpperCase()) continue;
        const input = f.slice(f.indexOf(marker[0]) + marker[0].length)
          .split(/,?\s+and (?:answer|answering|when it answers)|,\s+and,\s+when it answers/)[0];
        let hits = [];
        for (const match of input.matchAll(direct)) {
          hits.push(match[1]);
          for (const t of match[2].matchAll(tail)) hits.push(t[0]);
        }
        for (const x of input.matchAll(new RegExp(`\\bread_date_text answers for its (${key})\\b`, 'g'))) hits.push(x[1]);
        hits = [...new Set(hits)];
        hits.forEach(x => root.add(x));
        refs.push({note_index: e.index, evidence: e.n, roots: hits});
      }
    }
    return {action: a.action, control: control.get(a.action) || null,
      roots: [...root],
      extraction_status: refs.length ? (root.size ? 'candidate_fields' : 'no_fields_recognized') : 'no_orchestration_clause_recognized',
      fields: [...root].flatMap(k => leaves(values[k], k)).map(path => ({
        path, codec: codecs.has('values:' + path), source: 'unresolved'
      })), refs};
  });
  const confirmed = c.CONFIRMED_OWNER_ACTIONS.value;
  return {
    schema_version: 'registry_input_inventory.prototype.v1',
    limitations: [
      'Registry-specific diagnostic over assembled global_spec.json; not a normative closure or a complete coverage proof.',
      'Orchestration prose extraction is heuristic; unrecognized or absent clauses are not a pass.',
      'Expanding a consumed record produces candidate leaves, not proof that each is consumed, required, or user-entered.',
      'Union leaves are combined for inventory only; variant conditions are not checked.',
      'Request envelope, confirmation-stage forwarding, field codec types, rendering, and provenance are not verified.',
      'No source classification is inferred. Source unresolved does not mean a source is absent.'
    ],
    action_count: actions.length, codec_count: rows.length, value_leaf_count: paths.length,
    candidate_pair_count: actions.reduce((n, a) => n + a.fields.length, 0),
    missing_value_codecs: paths.filter(p => !codecs.has('values:' + p)),
    unknown_codec_paths: rows.filter(x => x.carrier === 'values' ? !paths.includes(x.name) : !Object.hasOwn(req, x.name)),
    value_leaf_paths: paths,
    actions,
    confirmation_mapping: confirmed,
    confirmation_candidates: confirmed.map(x => ({...x,
      fields: actions.find(a => a.action === x.owner_action)?.fields.map(f => f.path) ?? [],
      status: 'needs_stage_and_source_resolution'})),
    renderer_evidence: notes.filter(x => x.n.startsWith('_render_owner_page: [BEHAVIOR]')),
  };
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  if (process.argv.length !== 3) {
    console.error('Usage: node registry_input_inventory.mjs path/to/global_spec.json');
    process.exitCode = 2;
  } else {
    try {
      console.log(JSON.stringify(audit(JSON.parse(fs.readFileSync(process.argv[2], 'utf8'))), null, 2));
    } catch (e) {
      console.error(e.message); process.exitCode = 2;
    }
  }
}
