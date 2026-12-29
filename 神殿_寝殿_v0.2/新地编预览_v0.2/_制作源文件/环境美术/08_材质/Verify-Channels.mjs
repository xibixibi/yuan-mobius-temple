// Independent read-only verification. Node 22+, zlib, no WIC or colour management.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { inflateSync, crc32 } from 'node:zlib';
import { createHash } from 'node:crypto';
import assert from 'node:assert/strict';

const folder = path.dirname(fileURLToPath(import.meta.url));
const unity = path.resolve(folder, '../../Unity试走工程');
const cache = path.join(unity, 'Build/MaterialsCache');
const out = path.join(unity, 'Assets/Environment/Surfaces');
const json = name => JSON.parse(fs.readFileSync(path.join(folder, name), 'utf8'));
const sha = file => createHash('sha256').update(fs.readFileSync(file)).digest('hex');
const measurements = json('Measurements.json');

function paeth(a,b,c) {
    const p=a+b-c, da=Math.abs(p-a), db=Math.abs(p-b), dc=Math.abs(p-c);
    return da<=db && da<=dc ? a : db<=dc ? b : c;
}
function png(file, [w,h], packed=false) {
    const f=fs.readFileSync(file);
    assert.equal(f.readUint32BE(0),0x89504e47);
    assert.equal(f.readUint32BE(4),0x0d0a1a0a);
    assert.equal(f.readUint32BE(16),w);
    assert.equal(f.readUint32BE(20),h);
    const b=f[24]/8, components=({0:1,2:3,4:2,6:4})[f[25]], step=b*components;
    assert((b===1 || b===2) && components && f[28]===0);
    if(packed) assert(b===1 && components===4);
    const idat=[];
    for(let p=8;p<f.length;) {
        const n=f.readUint32BE(p), tag=f.toString('ascii',p+4,p+8);
        assert.equal(crc32(f.subarray(p+4,p+8+n)), f.readUint32BE(p+8+n));
        if(packed) assert(['IHDR','IDAT','IEND'].includes(tag));
        if(tag==='IDAT') idat.push(f.subarray(p+8,p+8+n));
        p+=12+n;
    }
    const stride=step*w;
    const raw=inflateSync(Buffer.concat(idat),{maxOutputLength:h*(stride+1)});
    assert.equal(raw.length,h*(stride+1));
    const pixels=Buffer.alloc(h*stride);
    for(let y=0;y<h;y++) {
        const row=y*(stride+1), filter=raw[row];
        assert(filter<=4);
        for(let i=0;i<stride;i++) {
            const j=y*stride+i;
            const l=i>=step ? pixels[j-step] : 0, u=y ? pixels[j-stride] : 0;
            const d=y && i>=step ? pixels[j-stride-step] : 0;
            const delta=filter===0 ? 0 : filter===1 ? l : filter===2 ? u :
                filter===3 ? (l+u)>>1 : paeth(l,u,d);
            pixels[j]=raw[row+1+i]+delta;
        }
    }
    return (i,c=0) => b===1 ? pixels[i*step+c] : Math.round(pixels.readUInt16BE(i*step+c*2)/257);
}

let total=0;
const sources=json('Sources.json');
assert.equal(sources.length,measurements.length);
for(const {key,maps} of sources) {
    if (['../../../..','../../../../..'].some(p=>fs.existsSync(path.resolve(folder,p,'环境暂停.flag'))))
        throw Error('环境暂停.flag');
    const report=measurements.find(x=>x.key===key);
    const {pixels}=report;
    const source={};
    for(const [name,info] of Object.entries(maps)) {
        const file=path.join(cache, path.basename(new URL(info.url).pathname));
        assert.equal(sha(file),info.sha256);
        if(name!=='Diffuse') source[name]=png(file,pixels);
    }
    const jpg=path.join(out,key+'_Albedo.jpg'), nra=path.join(out,key+'_NRA.png');
    assert.equal(sha(jpg),maps.Diffuse.sha256);
    assert.equal(sha(jpg),report.albedoSha256);
    assert.equal(sha(nra),report.nraSha256);
    assert.equal(fs.statSync(jpg).size+fs.statSync(nra).size,report.pairBytes);
    assert(report.pairBytes<=18000000);
    const got=png(nra,pixels,true), count=pixels[0]*pixels[1];
    for(let i=0;i<count;i++) {
        if(got(i,0)!==source.nor_gl(i,0) || got(i,1)!==source.nor_gl(i,1) ||
           got(i,2)!==source.Rough(i) || got(i,3)!==(source.AO ? source.AO(i) : 255))
            throw Error(key+' pixel '+i);
    }
    total+=count;
    console.log(key, count, 'pixels OK');
}
console.log(total,'pixels,',total*4,'samples checked');
