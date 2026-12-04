// Package the user-supplied quest engine without rewriting its rules.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const {stripTypeScriptTypes}=require('node:module');
const sourcePath=path.resolve(process.argv[2]||path.join(__dirname,'../project/src/game/questEventEngine.ts'));
const raw=fs.readFileSync(sourcePath,'utf8');
const erased=stripTypeScriptTypes(raw,{mode:'strip'}).replace(/^import[^;]*;\s*/gm,'');
const names=[...erased.matchAll(/^export\s+(?:async\s+)?(?:const|function|class)\s+(\w+)/gm)].map(m=>m[1]);
const sha=crypto.createHash('sha256').update(raw).digest('hex');
const output=`/* Actual source questEventEngine.ts; SHA-256 ${sha}. Types/imports/exports only erased. */\nwindow.SOURCE_QUEST_ENGINE=(()=>{\n${erased.replace(/^export /gm,'')}\nreturn {${names.join(',')},sourceSha256:${JSON.stringify(sha)}};\n})();\n`;
fs.writeFileSync(path.join(__dirname,'source-quest-engine.js'),output);
fs.writeFileSync(path.join(__dirname,'source-quest-engine-provenance.json'),JSON.stringify({source:'project/src/game/questEventEngine.ts',sourceSha256:sha,transformation:'Node stripTypeScriptTypes; type-only import removed; exports exposed in an IIFE; function bodies unchanged',exportedFunctions:names},null,2));
console.log(JSON.stringify({sourceSha256:sha,exports:names.length}));
