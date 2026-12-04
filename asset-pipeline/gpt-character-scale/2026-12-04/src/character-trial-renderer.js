/* Full-frame renderer for a non-production scale review.
 * Original sprite RGBA is retained; never split limbs or scale frame-by-frame.
 */
(function(global) {
  'use strict';
  function frameAt(clip, elapsedSec, mode='elena_reference') {
    const ds=mode==='source' && clip.sourceFrameDurationsMs ? clip.sourceFrameDurationsMs : clip.frameDurationsMs;
    const total=ds.reduce((a,b)=>a+b,0);
    let time=(Math.max(0,elapsedSec)*1000)%total;
    for(let i=0;i<ds.length;i++) { if(time<ds[i])return i; time-=ds[i]; }
    return 0;
  }
  function createRenderer(data, environment={}) {
    const images=new Map(), ImageClass=environment.Image||global.Image;
    const manifest=data.manifest;
    const loading=[];
    for(const [path,url] of Object.entries(data.images)) {
      const im=new ImageClass(); images.set(path,im);
      loading.push(new Promise((resolve,reject)=>{ im.onload=()=>resolve();im.onerror=()=>reject(Error('Image failed: '+path));im.src=url; }));
    }
    function draw(ctx,p) {
      const actor=manifest.actors[p.id];
      if(!actor) return {handled:false};
      let action=p.action||'idle';
      let reason=null;
      if(action==='walk' && !p.allowKnownDefects && actor.blockedDirections.walk.includes(p.direction)) {
        action='static';reason='known_source_silhouette_drift';
      }
      if(!actor.clips[action+'_'+p.direction]) {action='static';reason='walk_source_missing';}
      const clip=actor.clips[action+'_'+p.direction];
      if(!clip)return {handled:false};
      const path=clip.sheet==='static'?actor.staticSheet:actor.atlas, img=images.get(path);
      if(!img || !img.width) return {handled:false,loading:true};
      const frame=p.frameIndex===undefined?frameAt(clip,p.elapsedSec||0,p.sourceTimingMode):Math.max(0,Math.min(clip.frameCount-1,p.frameIndex));
      const srcX=clip.columns[frame]*96,srcY=clip.row*96;
      const size=p.drawSize===undefined?18:p.drawSize;
      const offset=p.originOffsetY===undefined?0.6:p.originOffsetY;
      const dx=p.x-size/2,dy=p.y+offset-size;
      const m=ctx.getTransform(),scale=Math.hypot(m.a,m.b)||1;
      const x=Math.round(dx*scale)/scale,y=Math.round(dy*scale)/scale,snappedSize=Math.round(size*scale)/scale;
      ctx.save();
      if(p.drawShadow!==false) {
        ctx.fillStyle='rgba(18,9,6,0.24)';ctx.beginPath();ctx.ellipse(p.x,p.y+0.6,4.6*(size/18),1.9*(size/18),0,0,Math.PI*2);ctx.fill();
        ctx.fillStyle='rgba(12,6,4,0.35)';ctx.beginPath();ctx.ellipse(p.x,p.y+0.6,3.0*(size/18),1.25*(size/18),0,0,Math.PI*2);ctx.fill();
      }
      ctx.imageSmoothingEnabled=p.sampler!=='nearest';
      if(ctx.imageSmoothingEnabled)ctx.imageSmoothingQuality='high';
      ctx.drawImage(img,srcX+0.2,srcY+0.2,95.6,95.6,x,y,snappedSize,snappedSize);
      ctx.restore();
      return {handled:true,id:p.id,action,direction:p.direction,frameIndex:frame,
        sourceUrl:path,headTopOffset:Math.round(size*0.94),staticOnly:action==='static',
        fallbackReason:reason,drawSize:size,userApproved:false};
    }
    return {ready:Promise.all(loading),draw,manifest,images,frameAt};
  }
  global.CharacterTrial={createRenderer,frameAt};
  if(typeof module!=='undefined'&&module.exports)module.exports=global.CharacterTrial;
})(globalThis);
