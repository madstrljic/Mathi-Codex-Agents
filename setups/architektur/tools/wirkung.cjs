#!/usr/bin/env node
'use strict';

// Nur Git-Objekte und ein explizit gewählter Compiler. Kein Checkout oder Projekt-Build.
const {execFileSync} = require('node:child_process');
const {createHash} = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const index = 'architektur/wirkung.json';
const source = /\.(?:[cm]?[jt]s|[jt]sx)$/i;
const tsTranslation = /^\s*(?:<\?xml\s[^?]*\?>\s*)?<!DOCTYPE\s+TS\s*>\s*<TS(?:\s[^>]*)?>.*<\/TS\s*>\s*$/s;
const route = 'Offene Kanten, Zuordnung und Standards am Original mit Eigentümer und Implementierer prüfen. Beleg samt Stand zurückgeben. Kein Votum.';
const sorted = set => [...set].sort();
const isObject = x => x && typeof x === 'object' && !Array.isArray(x);
const strings = xs => Array.isArray(xs) && xs.every(x => typeof x === 'string' && x.length);
const decode = bytes => new TextDecoder('utf-8', {fatal: true}).decode(bytes);
const sha256 = value => createHash('sha256').update(value).digest('hex');

function outsideProject(file) {
  const rel = path.relative(fs.realpathSync('.'), file);
  return path.isAbsolute(rel) || rel.startsWith('..' + path.sep);
}

function compiler() {
  const name = process.env.ARCH_TYPESCRIPT || '';
  if (!path.isAbsolute(name)) throw Error('ARCH_TYPESCRIPT fehlt oder ist nicht absolut');
  const real = fs.realpathSync(name);
  if (!outsideProject(real) || !real.endsWith('.js') || !fs.statSync(real).isFile()) {
    throw Error('ARCH_TYPESCRIPT muss eine vertrauenswürdige JS-Datei außerhalb des Projekts sein');
  }
  return require(real);
}

function externalGit() {
  const windows = process.platform === 'win32';
  for (const dir of (process.env.PATH || '').split(path.delimiter)) {
    if (!path.isAbsolute(dir) || (windows && path.parse(dir).root.length === 1)) continue;
    const file = path.join(dir, windows ? 'git.exe' : 'git');
    if (!outsideProject(file) || !fs.existsSync(file)) continue;
    try {
      const real = fs.realpathSync(file);
      fs.accessSync(real, fs.constants.X_OK);
      if (outsideProject(real) && fs.statSync(real).isFile()) return real;
    } catch (error) {
      if (!['EACCES', 'ENOENT', 'EPERM'].includes(error.code)) throw error;
    }
  }
  throw Error('Git über absoluten PATH-Eintrag außerhalb des Projekts erforderlich');
}

let gitPath;
const gitEnv = Object.fromEntries(Object.entries(process.env).filter(([key]) => !/^GIT_/i.test(key)));

function git(args, input) {
  // Ältere Git-Versionen kennen --no-lazy-fetch noch nicht. Auch dort bleibt jeder Transport gesperrt.
  gitPath ??= externalGit();
  return execFileSync(gitPath, ['--no-replace-objects', '-c', 'core.fsmonitor=false', ...args], {
    env: {...gitEnv, GIT_NO_LAZY_FETCH: '1', GIT_ALLOW_PROTOCOL: '', GIT_OPTIONAL_LOCKS: '0', GIT_TERMINAL_PROMPT: '0'},
    input, maxBuffer: 256 * 1024 * 1024, stdio: ['pipe', 'pipe', 'pipe']
  });
}

function snapshot(commit) {
  if (!/^(?:[\da-f]{40}|[\da-f]{64})$/.test(commit) ||
      decode(git(['cat-file', '-t', commit])).trim() !== 'commit') {
    throw Error('Vollständige Commit-ID benötigt für ' + commit);
  }
  const tree = new Map(), blobs = new Map(), gaps = new Map(), unreadable = new Set();
  for (const row of decode(git(['ls-tree', '-rz', '--full-tree', commit])).split('\0')) {
    if (!row) continue;
    const pos = row.indexOf('\t');
    const entry = row.slice(0, pos), file = row.slice(pos + 1);
    tree.set(file, entry);
    if (entry.startsWith('100')) blobs.set(file, entry.split(' ')[2]);
  }
  function read(files, transform = decode) {
    const names = [...files].filter(file => blobs.has(file) && !unreadable.has(file));
    const contents = new Map();
    if (!names.length) return contents;
    // Ein großer Bestand kann den Git-Puffer sprengen, obwohl jede einzelne Datei hineinpasst.
    if (names.length === 1) {
      consume(names, transform, contents);
      return contents;
    }
    const sizes = decode(git(['cat-file', '--batch-check=%(objectsize)'], request(names))).trimEnd().split('\n');
    if (sizes.length !== names.length) throw Error(commit + ' unvollständige Git-Größenangaben');
    let first = 0, bytes = 0;
    for (const [i, size] of sizes.entries()) {
      const missing = size === blobs.get(names[i]) + ' missing';
      if (!missing && !/^\d+$/.test(size)) throw Error(commit + ' ungültige Git-Größe für ' + names[i]);
      const cost = 96 + (missing ? 0 : Number(size)); // inkl. SHA-256-Kopf und Zeilenenden
      if (i > first && bytes + cost > 32 * 1024 * 1024) {
        consume(names.slice(first, i), transform, contents);
        first = i;
        bytes = 0;
      }
      bytes += cost;
    }
    consume(names.slice(first), transform, contents);
    return contents;
  }
  function request(names) {
    return names.map(file => blobs.get(file) + '\n').join('');
  }
  function consume(names, transform, contents) {
    const batch = git(['cat-file', '--batch'], request(names));
    let offset = 0;
    for (const file of names) {
      const start = batch.indexOf(10, offset) + 1;
      const [oid, type, length] = batch.toString('ascii', offset, start - 1).split(' ');
      if (oid === blobs.get(file) && type === 'missing') {
        gaps.set(file + ' Git-Objekt fehlt', 'git');
        unreadable.add(file);
        offset = start;
        continue;
      }
      if (oid !== blobs.get(file) || type !== 'blob' || !/^\d+$/.test(length)) {
        throw Error(commit + ' ungültige Git-Antwort für ' + file);
      }
      offset = start + Number(length) + 1;
      if (batch[offset - 1] !== 10) throw Error(commit + ' unvollständiges Git-Objekt für ' + file);
      try {
        contents.set(file, transform(batch.subarray(start, offset - 1)));
      } catch (error) {
        if (error.code !== 'ERR_ENCODING_INVALID_ENCODED_DATA') throw error;
        gaps.set(file + ' kein UTF-8', 'encoding');
        unreadable.add(file);
      }
    }
  }
  return {commit, tree, blobs, read, gaps};
}

// Nur stabile fachliche Kanten kommen aus der Projektakte.
function mapping(ts, snap, gaps, rejectDuplicateKeys = false) {
  const raw = snap.read([index]).get(index);
  const empty = {requirements: {}, parents: {}, symbols: {}, files: {}};
  let data;
  try {
    data = JSON.parse(raw);
  } catch {
    gaps.set(index + ' fehlt oder enthält ungültiges JSON', 'mapping');
  }
  if (data?.version !== 1 || !['requirements', 'parents', 'symbols', 'files'].every(k => isObject(data[k]))) {
    gaps.set(index + ' Schema v1 erforderlich', 'mapping');
    return empty;
  }
  let duplicate = false;
  function duplicates(node) {
    if (ts.isObjectLiteralExpression(node)) {
      const names = new Set();
      for (const prop of node.properties) {
        if (names.has(prop.name.text)) {
          duplicate = true;
          gaps.set(index + ' doppelter Schlüssel ' + prop.name.text, 'mapping');
        }
        names.add(prop.name.text);
      }
    }
    ts.forEachChild(node, duplicates);
  }
  duplicates(ts.parseJsonText(index, raw));
  if (duplicate && rejectDuplicateKeys) return empty;
  const {requirements, parents, files, symbols} = data;
  const refs = snap.read(new Set(Object.values(requirements).map(r => r?.ref)));
  for (const [id, r] of Object.entries(requirements)) {
    if (!isObject(r) || !strings(r.requires) || typeof r.owner !== 'string' || typeof r.ref !== 'string') {
      gaps.set(index + ' ungültige Anforderung ' + id, 'mapping');
      delete requirements[id];
      continue;
    }
    if (!Object.hasOwn(parents, r.owner)) gaps.set(id + ' unbekannter Eigentümer ' + r.owner, 'mapping');
    if (r.transitions !== undefined) {
      const valid = Array.isArray(r.transitions) && r.transitions.length && r.transitions.every(t =>
        isObject(t) && ['from', 'event', 'to'].every(k => typeof t[k] === 'string' && t[k].trim()) &&
        strings(t.guards) && t.guards.every(g => r.requires.includes(g) && Object.hasOwn(requirements, g)) &&
        strings(t.steps) && t.steps.length && t.steps.every(step => step.trim()));
      if (!valid) gaps.set(id + ' Übergang oder Vorbedingung ungeklärt', 'mapping');
    }
    const lines = refs.get(r.ref)?.split('\n') || [];
    r.line = lines.findIndex(line => line.split(/[^\p{L}\p{N}_.-]+/u).includes(id)) + 1;
    if (!r.line) gaps.set(r.ref + ' Beleg fehlt für ' + id, 'evidence');
  }
  for (const [id, parent] of Object.entries(parents)) {
    if (!id || (parent !== null && typeof parent !== 'string')) {
      gaps.set(index + ' ungültiger Bereich ' + id, 'mapping');
      delete parents[id];
    }
  }
  for (const entries of [files, symbols]) {
    for (const [key, ids] of Object.entries(entries)) {
      if (!strings(ids) || !ids.length) {
        gaps.set(index + ' Zuordnung fehlt ' + key, 'assignment');
        delete entries[key];
      } else {
        for (const id of ids) if (!Object.hasOwn(requirements, id)) gaps.set(key + ' unbekannte ID ' + id, 'assignment');
      }
    }
  }
  return data;
}

// Der längste Weg ordnet auch bei unterschiedlich langen Pfaden jedes Kind vor allen Eltern ein.
function depths(label, links, gaps) {
  const done = new Map(), active = new Set();
  function visit(id) {
    if (done.has(id)) return done.get(id);
    if (active.has(id) || !links.has(id)) {
      gaps.set(label + (active.has(id) ? ' Zyklus bei ' : ' unbekannt ') + id, 'mapping');
      return NaN;
    }
    active.add(id);
    let depth = 1;
    for (const target of links.get(id)) depth = Math.max(depth, 1 + visit(target));
    active.delete(id);
    done.set(id, depth);
    return depth;
  }
  for (const id of links.keys()) visit(id);
  return done;
}

function areas({parents, requirements, relations = []}, gaps) {
  const up = new Map(), neighbors = new Map(), links = new Map();
  for (const [id, parent] of Object.entries(parents)) {
    up.set(id, new Set(parent === null ? [] : [parent]));
    neighbors.set(id, new Set());
  }
  const kinds = new Set(['contains', 'reports_to', 'uses', 'reads', 'writes', 'triggers', 'observes']);
  if (!Array.isArray(relations)) {
    gaps.set(index + ' relations muss ein Array sein', 'mapping');
    relations = [];
  }
  for (const [i, relation] of relations.entries()) {
    const {from, kind, to} = relation || {};
    if (!kinds.has(kind) || !up.has(from) || !up.has(to)) {
      gaps.set(index + ' relations[' + i + '] unbekannte Art oder Bereichs-ID ' + JSON.stringify(relation), 'mapping');
      continue;
    }
    links.set(JSON.stringify([from, kind, to]), {from, kind, to});
    if (kind === 'contains') up.get(to).add(from);
    else if (kind === 'reports_to') up.get(from).add(to);
    else {
      neighbors.get(from).add(to);
      neighbors.get(to).add(from);
    }
  }
  depths('requires', new Map(Object.entries(requirements).map(([id, r]) => [id, r.requires])), gaps);
  return {up, neighbors, links, depth: depths('parents', up, gaps)};
}

const symbolFile = key => key.slice(0, Math.max(0, key.lastIndexOf('#')));

function sourceTexts(snap, map, paths) {
  // Eingebettete Werkzeuge bleiben im Lieferdiff, aber außerhalb des Produktgraphen.
  const embedded = snap.blobs.has('agentenkatalog.json') && snap.blobs.has('.agentenkatalog/manifest.lock.json');
  const texts = snap.read([...paths].filter(file => source.test(file) && !(embedded && file.startsWith('.agentenkatalog/'))));
  // Qt-Übersetzungen bleiben Git-Dateien, sind aber keine TypeScript-Module.
  for (const [file, text] of texts) {
    if (!/\.ts$/i.test(file) || !tsTranslation.test(text)) continue;
    if (!Object.hasOwn(map.files, file)) snap.gaps.set(file + ' ohne Zuordnung', 'assignment');
    texts.delete(file);
  }
  return texts;
}

function declarations(ts, statement) {
  if (!ts.isVariableStatement(statement)) {
    return statement.name && ts.isIdentifier(statement.name) && !ts.isImportEqualsDeclaration(statement) ? [statement] : [];
  }
  const nodes = statement.declarationList.declarations;
  if (nodes.every(n => ts.isIdentifier(n.name))) return nodes;
  const bindings = [];
  function collect(node) {
    if (ts.isIdentifier(node.name)) bindings.push(node);
    else if (ts.isBindingPattern(node.name)) {
      for (const element of node.name.elements) if (ts.isBindingElement(element)) collect(element);
    }
  }
  for (const node of nodes) collect(node);
  return bindings;
}

function syntaxErrors(sf, file, gaps) {
  for (const err of sf.parseDiagnostics) {
    gaps.set(file + ':' + (sf.getLineAndCharacterOfPosition(err.start).line + 1) + ' Syntax TS' + err.code, 'syntax');
  }
  return sf.parseDiagnostics.length;
}

function locations(ts, snap, query) {
  const {commit, gaps} = snap;
  const map = mapping(ts, snap, gaps, true);
  const known = (ids = []) => ids.filter(id => Object.hasOwn(map.requirements, id));
  const wanted = new Set(Object.keys(map.symbols).filter(key => query === undefined || symbolFile(key) === query));
  const paths = new Set(query === undefined ? [...wanted].map(symbolFile) : [query]);
  const texts = sourceTexts(snap, map, paths);
  const symbols = {}, methods = {}, files = {};
  if (query !== undefined && !texts.has(query)) gaps.set(query + ' keine lesbare JS/TS-Quelle', 'query');
  for (const [file, text] of texts) {
    if (Object.hasOwn(map.files, file)) files[file] = known(map.files[file]);
    const sf = ts.createSourceFile('/' + file, text, ts.ScriptTarget.Latest, true);
    if (syntaxErrors(sf, file, gaps)) continue;
    const line = pos => sf.getLineAndCharacterOfPosition(pos).line + 1;
    function location(node, name, ids = []) {
      return {file, name, start: line(node.getStart(sf)), end: line(node.end - 1), ids};
    }
    function unique(nodes, prefix, candidates) {
      const found = new Map();
      for (const node of nodes) {
        if (!node.name) continue;
        const name = ts.isComputedPropertyName(node.name) ? node.name.expression : node.name;
        if (!ts.isIdentifier(node.name) && !ts.isStringLiteralLike(name)) continue;
        if (candidates && !candidates.has(name.text)) continue;
        const key = prefix + name.text;
        if (query === undefined && !wanted.has(key)) continue;
        if (found.has(key) || Object.hasOwn(map.files, key)) {
          gaps.set(key + ' mehrdeutig', 'ambiguous');
          found.set(key, null);
        } else found.set(key, node);
      }
      return found;
    }
    const nodes = sf.statements.flatMap(s => declarations(ts, s));
    for (const [key, node] of unique(nodes, file + '#')) {
      wanted.delete(key);
      if (!node) continue;
      const name = node.name.text;
      symbols[key] = location(node, name, known(map.symbols[key]));
      if (query === undefined || !ts.isClassDeclaration(node)) continue;
      const candidates = new Set(node.members.filter(m => ts.isMethodDeclaration(m) && ts.isIdentifier(m.name) && m.body)
        .map(m => m.name.text));
      for (const [method, m] of unique(node.members, key + '.', candidates)) {
        if (m) methods[method] = location(m, name + '.' + m.name.text);
      }
    }
  }
  for (const key of wanted) gaps.set(key + ' Deklaration fehlt', 'declaration');
  return {commit, symbols, methods: query === undefined ? undefined : methods, files, gaps: sorted(gaps.keys())};
}

// Keine Standardbibliothek, tsconfig, Plugins oder Moduldateien vom Host.
function graph(ts, snap, gaps, map, bindingsOnly, changed) {
  const hashSymbols = bindingsOnly || map.fingerprints !== undefined;
  const paths = bindingsOnly ? new Set(Object.keys(map.symbols).map(symbolFile)) : snap.blobs.keys();
  const texts = sourceTexts(snap, map, paths);
  const options = {noLib: true, types: [], allowJs: true, target: ts.ScriptTarget.Latest,
    moduleResolution: ts.ModuleResolutionKind.Bundler, module: ts.ModuleKind.ESNext};
  const host = {
    fileExists: name => texts.has(name.slice(1)),
    readFile: name => texts.get(name.slice(1)),
    getSourceFile(name) {
      const text = this.readFile(name);
      return text === undefined ? undefined : ts.createSourceFile(name, text, options.target, true);
    },
    getCurrentDirectory: () => '/', getDefaultLibFileName: () => '', getNewLine: () => '\n',
    useCaseSensitiveFileNames: () => true, getCanonicalFileName: name => name
  };
  const roots = [...texts.keys()].map(file => '/' + file);
  const program = bindingsOnly ? null : ts.createProgram(roots, options, host);
  const checker = program?.getTypeChecker();
  const defs = new Map(), names = new Map(), rest = new Map(), edges = [];
  const mutations = new Set(['push', 'pop', 'shift', 'unshift', 'splice', 'sort', 'reverse',
    'copyWithin', 'fill', 'set', 'add', 'delete', 'clear']);
  const line = node => node.getSourceFile().getLineAndCharacterOfPosition(node.getStart()).line + 1;
  // Im Kurzlauf je eine Datei parsen und nur die gebundenen Hashes behalten.
  function* sources() {
    if (program) yield* program.getSourceFiles();
    else for (const name of roots) yield host.getSourceFile(name);
  }
  for (const sf of sources()) {
    const file = sf.fileName.slice(1);
    syntaxErrors(sf, file, gaps);
    let other = '', imports = '';
    for (const s of sf.statements) {
      if (checker && (ts.isImportDeclaration(s) || ts.isExportDeclaration(s))) {
        const spec = s.moduleSpecifier;
        if (spec?.text?.startsWith('.')) {
          if (!checker.getSymbolAtLocation(spec)) gaps.set(file + ':' + line(s) + ' Modul fehlt ' + spec.text, 'module');
          for (const binding of s.importClause?.namedBindings?.elements || []) {
            const alias = checker.getSymbolAtLocation(binding.name);
            if (alias?.flags & ts.SymbolFlags.Alias && !checker.getAliasedSymbol(alias).declarations) {
              gaps.set(file + ':' + line(binding) + ' Import offen ' + binding.getText(), 'import');
            }
          }
        }
        if (s.importClause) {
          imports += s.getFullText();
          continue;
        }
      }
      const nodes = declarations(ts, s);
      const pattern = ts.isVariableStatement(s) && s.declarationList.declarations.some(n => !ts.isIdentifier(n.name));
      if (!bindingsOnly && (!nodes.length || pattern)) other += s.getFullText();
      for (const n of nodes) {
        const key = file + '#' + n.name.text;
        if (pattern && !Object.hasOwn(map.symbols, key)) continue;
        const bound = hashSymbols && Object.hasOwn(map.symbols, key);
        if (bindingsOnly && !bound) continue;
        const ambiguous = defs.has(key);
        if (ambiguous) gaps.set(key + ' mehrdeutig', 'ambiguous');
        const fingerprint = bound && !ambiguous && !sf.parseDiagnostics.length ? sha256(s.getText(sf)) : null;
        if (bindingsOnly) {
          defs.set(key, {fingerprint});
          continue;
        }
        const kind = ts.isFunctionDeclaration(n) || (n.initializer &&
          (ts.isArrowFunction(n.initializer) || ts.isFunctionExpression(n.initializer))) ?
          'function' : ts.isVariableDeclaration(n) || ts.isBindingElement(n) ? 'state' : 'declaration';
        names.set(n, key);
        defs.set(key, {file, line: ambiguous ? null : line(n), pos: n.pos, prefix: other.length,
          kind, text: s.getFullText(), fingerprint});
      }
    }
    if (!bindingsOnly) rest.set(file, {other: other + sf.endOfFileToken.getFullText(), imports});
  }
  if (bindingsOnly) return {defs};
  function access(node) {
    let n = ts.isPropertyAccessExpression(node.parent) && node.parent.name === node ? node.parent : node;
    while ((ts.isPropertyAccessExpression(n.parent) || ts.isElementAccessExpression(n.parent) ||
        ts.isParenthesizedExpression(n.parent)) && n.parent.expression === n) n = n.parent;
    const p = n.parent;
    if (ts.isCallExpression(p) && p.expression === n) {
      if (!ts.isPropertyAccessExpression(n) || n.name === node) return 'call';
      if (mutations.has(n.name.text)) return 'read/write';
    }
    if (ts.isBinaryExpression(p) && p.left === n && ts.isAssignmentOperator(p.operatorToken.kind)) {
      return p.operatorToken.kind === ts.SyntaxKind.EqualsToken ? 'write' : 'read/write';
    }
    if (ts.isDeleteExpression(p)) return 'write';
    if ((ts.isPrefixUnaryExpression(p) || ts.isPostfixUnaryExpression(p)) &&
        [ts.SyntaxKind.PlusPlusToken, ts.SyntaxKind.MinusMinusToken].includes(p.operator)) return 'read/write';
    return 'read';
  }
  for (const sf of program.getSourceFiles()) {
    const file = sf.fileName.slice(1);
    function walk(node, from, condition) {
      from = names.get(node) || from;
      if (ts.isCallExpression(node) && (ts.isElementAccessExpression(node.expression) ||
          node.expression.kind === ts.SyntaxKind.ImportKeyword)) {
        gaps.set(file + ':' + line(node) + ' dynamischer Aufruf', 'dynamic');
      }
      if (ts.isIdentifier(node) && !(names.has(node.parent) && node.parent.name === node)) {
        let symbol = ts.isShorthandPropertyAssignment(node.parent) ?
          checker.getShorthandAssignmentValueSymbol(node.parent) : checker.getSymbolAtLocation(node);
        if (symbol?.flags & ts.SymbolFlags.Alias) symbol = checker.getAliasedSymbol(symbol);
        const to = names.get(symbol?.valueDeclaration || symbol?.declarations?.[0]);
        if (to && to !== from) edges.push({from, to, kind: access(node), line: line(node), condition});
      }
      const test = ts.isIfStatement(node) || ts.isWhileStatement(node) || ts.isDoStatement(node) ?
        node.expression : ts.isConditionalExpression(node) || ts.isForStatement(node) ? node.condition : null;
      ts.forEachChild(node, child => {
        let guard = condition;
        if (test) {
          const negative = child === node.elseStatement || child === node.whenFalse;
          guard = negative ? '!(' + test.getText() + ')' : test.getText();
        }
        walk(child, from, guard);
      });
    }
    // Nur bereits laufzeitwirksame, lokal aufgelöste Reexports kommen für eine Eingrenzung infrage.
    const groups = [], fixed = [];
    let cursor = 0, safe = !sf.parseDiagnostics.length;
    for (const s of sf.statements) {
      if (ts.isImportDeclaration(s)) continue;
      if (!ts.isExportDeclaration(s)) {
        walk(s, file);
        continue;
      }
      if (!changed.has(file)) continue;
      const clause = s.exportClause, spec = s.moduleSpecifier;
      if (!clause) safe = false; // Ein Sternexport kann durch einen neuen Namen verdeckt werden.
      if (!clause || !ts.isNamedExports(clause) || !spec?.text?.startsWith('.')) continue;
      const members = [];
      for (const item of clause.elements) {
        const alias = checker.getSymbolAtLocation(item.name);
        const symbol = alias?.flags & ts.SymbolFlags.Alias ? checker.getAliasedSymbol(alias) : null;
        if (!symbol?.declarations?.length) {
          gaps.set(file + ':' + line(item) + ' Reexport offen ' + item.getText(), 'export');
          continue;
        }
        const target = symbol.declarations.length === 1 && names.get(symbol.declarations[0]);
        if (!target || alias.declarations?.length !== 1 || alias.declarations[0] !== item) continue;
        members.push({name: item.name.text, text: item.getText(), target,
          runtime: !item.isTypeOnly && !!(symbol.flags & ts.SymbolFlags.Value)});
      }
      if (members.length !== clause.elements.length || s.isTypeOnly || s.attributes || !members.some(m => m.runtime)) continue;
      fixed.push(sf.text.slice(cursor, clause.getStart()));
      cursor = clause.end;
      groups.push(members);
    }
    if (safe && groups.length) {
      fixed.push(sf.text.slice(cursor));
      rest.get(file).exports = {fixed, groups};
    }
  }
  return {defs, rest, edges};
}

function bindings(snap, map, defs, gaps, bindingsOnly) {
  const {symbols, files, fingerprints} = map;
  const check = fingerprints !== undefined;
  const actual = bindingsOnly || check ? snap.read(Object.keys(files), sha256) : new Map();
  for (const file of Object.keys(files)) {
    if (!snap.blobs.has(file)) gaps.set(file + ' Datei fehlt', 'git');
    if (file === index) {
      if (bindingsOnly || check) gaps.set(index + ' Selbstbezug', 'fingerprint');
      actual.delete(file);
    }
  }
  for (const key of Object.keys(symbols)) {
    const def = defs.get(key);
    if (!def) gaps.set(key + ' Deklaration fehlt', 'declaration');
    if (Object.hasOwn(files, key)) {
      gaps.set(key + ' Datei und Symbol mehrdeutig', 'ambiguous');
      actual.delete(key);
    } else if (def?.fingerprint) actual.set(key, def.fingerprint);
  }
  if (check) {
    if (!isObject(fingerprints)) gaps.set(index + ' fingerprints muss ein Objekt sein', 'fingerprint');
    const pins = isObject(fingerprints) ? fingerprints : {};
    for (const key of [...Object.keys(symbols), ...Object.keys(files)]) {
      if (!Object.hasOwn(pins, key)) gaps.set(key + ' Fingerabdruck fehlt', 'fingerprint');
      else if (typeof pins[key] !== 'string' || !/^[0-9a-f]{64}$/.test(pins[key])) {
        gaps.set(key + ' Fingerabdruck ungültig', 'fingerprint');
      } else if (actual.has(key) && pins[key] !== actual.get(key)) gaps.set(key + ' Fingerabdruck veraltet', 'fingerprint');
    }
    for (const key of Object.keys(pins)) {
      if (!Object.hasOwn(symbols, key) && !Object.hasOwn(files, key)) gaps.set(key + ' Fingerabdruck ohne Zuordnung', 'fingerprint');
    }
  }
  return Object.fromEntries(actual);
}

function inspect(ts, snap, bindingsOnly, changed) {
  const {gaps} = snap;
  const map = mapping(ts, snap, gaps);
  const code = graph(ts, snap, gaps, map, bindingsOnly, changed);
  const fingerprints = bindings(snap, map, code.defs, gaps, bindingsOnly);
  return {...snap, ...code, map, areas: areas(map, gaps), gaps, fingerprints};
}

function addedExports(before, after) {
  if (!before || !after || before.fixed.length !== after.fixed.length ||
      before.fixed.some((part, i) => part !== after.fixed[i])) return null;
  const added = new Set();
  for (const [i, old] of before.groups.entries()) {
    let pos = 0;
    const seen = new Set();
    for (const member of after.groups[i]) {
      if (seen.has(member.name)) return null;
      seen.add(member.name);
      if (member.text === old[pos]?.text && member.target === old[pos].target) pos++;
      else added.add(member.target);
    }
    if (pos !== old.length) return null;
  }
  return added.size ? added : null;
}

function report(current, other, diff, query, isTarget) {
  const {commit, gaps, defs, rest, tree, blobs, map} = current;
  const {symbols, files, requirements, parents} = map;
  const seeds = new Set(), ids = new Set(), affected = new Set();
  const {up, neighbors, links, depth} = current.areas;
  const changed = new Set(diff.filter(file => tree.has(file)));
  function select(id) {
    if (Object.hasOwn(requirements, id)) ids.add(id);
  }
  for (const file of changed) {
    if (!blobs.has(file)) gaps.set(file + ' kein regulärer Blob', 'git');
    if (file === index) {
      // Auch Umhängen und Entfernen von Zuordnungen ohne Codeänderung prüfen.
      for (const [id, r] of Object.entries(requirements)) {
        if (JSON.stringify(r) !== JSON.stringify(other.map.requirements[id])) select(id);
      }
      for (const [area, paths] of up) {
        const previous = other.areas.up.get(area);
        if (!previous || parents[area] !== other.map.parents[area] ||
            paths.size !== previous.size || [...paths].some(p => !previous.has(p))) affected.add(area);
      }
      for (const [key, {from, kind, to}] of links) {
        if (other.areas.links.has(key)) continue;
        if (kind !== 'contains') affected.add(from);
        if (kind !== 'reports_to') affected.add(to);
      }
      for (const section of ['files', 'symbols']) {
        for (const [key, values] of Object.entries(map[section])) {
          if (JSON.stringify(values) !== JSON.stringify(other.map[section][key]) ||
              map.fingerprints?.[key] !== other.map.fingerprints?.[key]) seeds.add(key);
        }
        for (const key of Object.keys(other.map[section])) {
          if (!Object.hasOwn(map[section], key) && (defs.has(key) || blobs.has(key))) seeds.add(key);
        }
      }
      continue;
    }
    const refs = Object.entries(requirements).filter(([, r]) => r.ref === file);
    for (const [id] of refs) select(id);
    if (Object.hasOwn(files, file)) seeds.add(file);
    if (!rest.has(file)) {
      if (!refs.length) seeds.add(file);
      continue;
    }
    const here = rest.get(file), there = other.rest.get(file);
    const moduleChanged = there ? here.other !== there.other : !!here.other.trim();
    const importsChanged = here.imports !== (there?.imports || '');
    const modeChanged = other.tree.has(file) && tree.get(file).slice(0, 6) !== other.tree.get(file).slice(0, 6);
    if (moduleChanged || modeChanged) seeds.add(file);
    if (moduleChanged && !modeChanged && there) {
      const additions = isTarget ? addedExports(there.exports, here.exports) : addedExports(here.exports, there.exports);
      if (additions) {
        for (const key of additions) if (defs.has(key)) seeds.add(key);
        continue;
      }
    }
    let known = false;
    const shared = [];
    for (const [key, def] of defs) {
      if (def.file !== file) continue;
      known = true;
      const previous = other.defs.get(key);
      if (moduleChanged || importsChanged || def.text !== previous?.text) seeds.add(key);
      // Bei identischem Resttext trennt ein verschobener Schnitt andere freie Anweisungen ab.
      if (previous && previous.prefix !== def.prefix) {
        seeds.add(file);
        seeds.add(key);
      }
      if (previous) shared.push([key, previous.pos]);
    }
    // Gleicher Text kann in anderer Reihenfolge wirken. Nur gemeinsame Namen
    // vergleichen und beide Seiten jeder Vertauschung markieren.
    let latest = -1, earliest = Infinity;
    for (const [key, pos] of shared) {
      if (pos < latest) seeds.add(key);
      latest = Math.max(latest, pos);
    }
    for (const [key, pos] of shared.reverse()) {
      if (pos > earliest) seeds.add(key);
      earliest = Math.min(earliest, pos);
    }
    if (!known) seeds.add(file);
  }
  if (query) {
    if (Object.hasOwn(requirements, query)) select(query);
    else if (rest.has(query)) {
      const keys = [...defs.keys()].filter(key => defs.get(key).file === query);
      keys.forEach(key => seeds.add(key));
      if (!keys.length || Object.hasOwn(files, query)) seeds.add(query);
    }
    else if (defs.has(query) || blobs.has(query)) seeds.add(query);
    else gaps.set(query + ' Suchziel fehlt', 'query');
  }
  // Ein geändertes Lastenheft oder eine Suche erfasst auch die abgeleiteten Kriterien.
  const children = new Map();
  for (const [id, req] of Object.entries(requirements)) {
    for (const dep of req.requires) {
      if (!children.has(dep)) children.set(dep, []);
      children.get(dep).push(id);
    }
  }
  for (const id of ids) for (const child of children.get(id) || []) ids.add(child);
  for (const section of [files, symbols]) {
    for (const [key, values] of Object.entries(section)) if (values.some(id => ids.has(id))) seeds.add(key);
  }

  // Aufrufer rückwärts, aufgerufene Hilfen vorwärts bis zu ihren Schreibwirkungen.
  const next = new Map(), prev = new Map();
  for (const e of current.edges) {
    if (!next.has(e.from)) next.set(e.from, []);
    if (!prev.has(e.to)) prev.set(e.to, []);
    next.get(e.from).push(e);
    prev.get(e.to).push(e);
  }
  // Ein Pfad kann beliebig oft zwischen Code, fachlichen Beziehungen und
  // abgeleiteten Kriterien wechseln. Jede Knotenart wird nur einmal besucht.
  const byArea = new Map(), bindings = new Map();
  function addTo(index, key, value) {
    if (!index.has(key)) index.set(key, []);
    index.get(key).push(value);
  }
  for (const [id, r] of Object.entries(requirements)) addTo(byArea, r.owner, id);
  for (const section of [files, symbols]) {
    for (const [key, values] of Object.entries(section)) {
      for (const id of values) addTo(bindings, id, key);
    }
  }
  const impact = new Set(), context = new Set(), pending = [];
  function visit(seen, key) {
    if (seen.has(key)) return;
    seen.add(key);
    pending.push([seen, key]);
  }
  // Ein zusätzlicher Kriteriumsverweis erschließt auch seine Bindungen.
  // Eine reine Bereichszuordnung belegt für sich keinen geänderten Aufruf.
  const located = new Set(ids);
  for (const key of seeds) for (const id of assigned(key)) located.add(id);
  function locate(id) {
    visit(ids, id);
    if (located.has(id)) return;
    located.add(id);
    for (const key of bindings.get(id) || []) visit(impact, key);
  }
  function assigned(key) {
    const file = defs.get(key)?.file || key;
    return Object.hasOwn(symbols, key) ? symbols[key] : Object.hasOwn(files, file) ? files[file] : [];
  }
  for (const key of seeds) visit(impact, key);
  for (const id of ids) pending.push([ids, id]);
  for (const area of affected) {
    pending.push([affected, area]);
    for (const id of byArea.get(area) || []) visit(ids, id);
  }
  for (const [kind, key] of pending) {
    if (kind === impact) {
      for (const e of prev.get(key) || []) visit(impact, e.from);
      visit(context, key);
    } else if (kind === context) {
      for (const id of assigned(key)) if (Object.hasOwn(requirements, id)) visit(ids, id);
      for (const e of next.get(key) || []) {
        if (e.kind.includes('write') || defs.get(e.to)?.kind === 'state') visit(impact, e.to);
        visit(context, e.to);
      }
    } else if (kind === ids) {
      visit(affected, requirements[key].owner);
      for (const child of children.get(key) || []) locate(child);
    } else {
      for (const area of neighbors.get(key) || []) {
        if (affected.has(area)) continue;
        visit(affected, area);
        for (const id of byArea.get(area) || []) visit(ids, id);
      }
    }
  }
  const owned = [], paths = [];
  for (const key of sorted(context)) {
    const def = defs.get(key), assignments = assigned(key);
    if (!assignments.length) gaps.set(key + ' ohne Zuordnung', 'assignment');
    if (def) owned.push([key, {kind: def.kind, line: def.line, ids: assignments}]);
    else paths.push([key, assignments]);
  }
  // Voraussetzungen und Eltern sind Prüfkontext. Sie ziehen für sich allein
  // keine unbeteiligten Geschwister in den Lieferumfang.
  const participants = new Set(affected);
  for (const id of ids) {
    requirements[id].requires.forEach(select);
    participants.add(requirements[id].owner);
  }
  const groups = new Map();
  for (const area of participants) {
    for (const parent of up.get(area) || []) participants.add(parent);
    const d = depth.get(area);
    if (!d) continue;
    if (!groups.has(d)) groups.set(d, new Set());
    groups.get(d).add(area);
  }
  const relations = [...links.values()].filter(({from, kind, to}) =>
    kind === 'contains' ? participants.has(to) : kind === 'reports_to' ? participants.has(from) : affected.has(from));
  const levels = [...groups.keys()].sort((a, b) => b - a).map(depth => sorted(groups.get(depth)));
  return {commit, seeds: sorted(seeds), symbols: Object.fromEntries(owned), files: Object.fromEntries(paths),
    edges: current.edges.filter(e => context.has(e.from) && context.has(e.to)),
    requirements: Object.fromEntries(sorted(ids).map(id => [id, requirements[id]])),
    parents: Object.fromEntries(levels.flat().map(id => [id, parents[id]])), levels,
    relations: map.relations === undefined ? undefined : relations, gaps: sorted(gaps.keys())};
}

function summary(view, kinds) {
  const {commit, levels, seeds, symbols, files, edges, requirements, gaps} = view;
  const edgeKinds = {}, byKind = {}, examples = [];
  for (const {kind} of edges) edgeKinds[kind] = (edgeKinds[kind] || 0) + 1;
  for (const message of gaps) {
    const kind = kinds.get(message);
    if (!byKind[kind] && examples.length < 5) {
      examples.push(message.length > 200 ? message.slice(0, 199) + '…' : message);
    }
    byKind[kind] = (byKind[kind] || 0) + 1;
  }
  return {commit, levels, ids: Object.keys(requirements),
    counts: {seeds: seeds.length, symbols: Object.keys(symbols).length, files: Object.keys(files).length,
      edges: edges.length, edgeKinds, relations: view.relations?.length},
    gaps: {total: gaps.length, byKind, examples, omitted: gaps.length - examples.length}};
}

function main(args) {
  const compact = args[0] === '--kurz';
  const locate = args[0] === '--stellen';
  if (compact || locate) args = args.slice(1);
  const bindingsOnly = args[0] === '--bindings';
  if (args.length < 2 || args.length > (bindingsOnly ? 2 : 3) || ((compact || locate) && bindingsOnly) ||
      decode(git(['rev-parse', '--show-prefix'])).trim()) {
    throw Error('Aus der Git-Wurzel aufrufen mit [--kurz] B I [ID|Pfad#Name|Pfad], --stellen B I [Pfad] oder --bindings I');
  }
  const [basis, target, query] = args;
  const ts = compiler();
  if (bindingsOnly) {
    const {commit, fingerprints, gaps} = inspect(ts, snapshot(target), true);
    console.log(JSON.stringify({commit, fingerprints, gaps: sorted(gaps.keys())}));
    process.exitCode = gaps.size ? 1 : 0;
    return;
  }
  const base = snapshot(basis), end = target === basis ? base : snapshot(target);
  if (locate) {
    const B = locations(ts, base, query), I = base === end ? B : locations(ts, end, query);
    console.log(JSON.stringify({typescript: ts.version, B, I}));
    process.exitCode = B.gaps.length || I.gaps.length ? 1 : 0;
    return;
  }
  const diff = base === end ? [] : sorted(new Set([...base.tree.keys(), ...end.tree.keys()]))
    .filter(k => base.tree.get(k) !== end.tree.get(k));
  const changed = new Set(diff);
  const b = inspect(ts, base, false, changed);
  const i = base === end ? b : inspect(ts, end, false, changed);
  if (b.map.fingerprints !== undefined && i.map.fingerprints === undefined) {
    i.gaps.set(index + ' fingerprints entfernt', 'fingerprint');
  }
  const B = report(b, i, diff, query, false), I = b === i ? B : report(i, b, diff, query, true);
  const scope = 'Statische TS/JS-Teilansicht. Laufzeitbindungen, fremde Sprachen und externe Verbraucher manuell klären.';
  if (compact) {
    console.log(JSON.stringify({typescript: ts.version, diff: diff.length,
      B: summary(B, b.gaps), I: summary(I, i.gaps), scope,
      route: 'Für alle Pfade, Kanten und Lücken denselben Lauf ohne --kurz prüfen. ' + route}));
  } else console.log(JSON.stringify({typescript: ts.version, diff, B, I, scope, route}, null, 2));
  process.exitCode = B.gaps.length || I.gaps.length ? 1 : 0;
}

try {
  main(process.argv.slice(2));
} catch (error) {
  console.log(JSON.stringify({error: error.message, route}));
  process.exitCode = 2;
}
