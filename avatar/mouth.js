import * as THREE from 'three';

// Keep the lips, teeth and tongue on one curved surface. Each strip shares
// both corners so a consonant closes the lips without swapping meshes.
export function createMouth(head, human, lip = 0x4e2633, depth) {
  const segments = 24;
  const colors = [lip, 0xffe6d9, 0x451826, 0xef787d, lip];
  const geometry = new THREE.BufferGeometry();
  const position = new THREE.BufferAttribute(new Float32Array((segments + 1) * 10 * 3), 3);
  position.setUsage(THREE.DynamicDrawUsage);
  const indices = [], tint = [];
  for (let band = 0; band < colors.length; band++) {
    const color = new THREE.Color(colors[band]);
    for (let j = 0; j <= segments; j++) {
      const index = 2 * (band * (segments + 1) + j);
      const shade = 1 - .42 * (2 * j / segments - 1) ** 2;
      for (const light of [shade, shade * .73]) {
        tint.push(color.r * light, color.g * light, color.b * light);
      }
      if (j < segments) indices.push(index, index + 1, index + 2, index + 1, index + 3, index + 2);
    }
  }
  geometry.setIndex(indices);
  geometry.setAttribute('position', position);
  geometry.setAttribute('color', new THREE.Float32BufferAttribute(tint, 3));
  const mesh = new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({vertexColors: true}));
  mesh.frustumCulled = false;
  head.add(mesh);

  const rows = new Float32Array(6);
  return function shape(open, width, joy, teeth) {
    const aperture = open * (human ? .14 : .17) * (1 - .74 * teeth);
    const lift = (.057 + joy * .028) * (1 - open * .78);
    for (let j = 0; j <= segments; j++) {
      const u = 2 * j / segments - 1;
      const x = u * (human ? .205 : .16) * width * (1 + .17 * joy);
      const taper = (1 - u * u) ** .66;
      const seam = (human ? -.188 : -.081) + lift * u * u;
      const edge = (human ? .023 : .012) * taper;
      rows[1] = seam + (.004 + .29 * aperture) * taper;
      rows[0] = rows[1] + edge * (human ? .87 + .28 * Math.sin(5 * Math.abs(u)) : 1);
      rows[4] = seam - (.004 + .71 * aperture) * taper;
      rows[5] = rows[4] - edge;
      rows[2] = rows[1] - (human ? Math.min(.032, aperture * (.34 + teeth * .5)) * taper : 0);
      rows[3] = rows[4] + aperture * .29 * (1 - teeth) * Math.max(0, 1 - 1.65 * u * u);
      for (let band = 0; band < colors.length; band++) {
        const index = 2 * (band * (segments + 1) + j);
        for (let side = 0; side < 2; side++) {
          const y = rows[band + side];
          const z = human ? depth(x,y) + .009
                          : .936 + .16 * (y + .08) - .55 * x * x;
          position.setXYZ(index + side, x, y, z);
        }
      }
    }
    position.needsUpdate = true;
  };
}
