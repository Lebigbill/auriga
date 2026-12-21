// node lod.js pos.bin idx.bin nverts ratio1 ratio2 ... -> écrit lod_<i>.bin (Uint32)
const { MeshoptSimplifier } = require('meshoptimizer'); const fs = require('fs');
(async () => {
  await MeshoptSimplifier.ready;
  const [, , pf, ifn, ...ratios] = process.argv;
  const pos = new Float32Array(fs.readFileSync(pf).buffer.slice(0)), idx = new Uint32Array(fs.readFileSync(ifn).buffer.slice(0));
  ratios.forEach((r, i) => {
    const target = Math.floor(idx.length * +r / 3) * 3;
    const [out, err] = MeshoptSimplifier.simplify(idx, pos, 3, target, 0.05, []);
    fs.writeFileSync('lod_' + i + '.bin', Buffer.from(out.buffer)); console.log('lod', i, out.length / 3, 'tris, err', err.toFixed(4));
  });
})();
