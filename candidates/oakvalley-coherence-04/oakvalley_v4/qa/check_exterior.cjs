const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'../..'),candidate=path.resolve(__dirname,'..');
const hostPath=path.join(root,'world_candidate/test_runtime_node.cjs'),mod={exports:{}};
new Function('require','module','exports','__dirname','__filename',fs.readFileSync(hostPath,'utf8'))(require,mod,mod.exports,candidate,hostPath);
const h=mod.exports;
(async()=>{const b=JSON.parse(fs.readFileSync(path.join(candidate,'exterior-preview-bundle.json')));const e=await h.boot(b);const r=b.regions.oakvalley_village;
const points=Object.entries(r.interactions).map(([id,i])=>{const p=h.findInteractionPoint(e,id);assert.ok(p,'Interaction '+id);return {id,...p};});
const targets=[...h.configuredWaypoints(r),...points];for(const p of e.api.exportDocument().portals){const pt=h.portalPoint(e,p.id);assert.ok(pt,p.id);targets.push({id:'portal:'+p.id,...pt});}
const nav=h.connectivity(e,targets);console.log(JSON.stringify({passed:nav.passed,unreachable:nav.unreachable,targets:targets.length,errors:e.api.validate()}));if(!nav.passed)process.exitCode=1;
})();