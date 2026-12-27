// Лаванда и злаки: настоящая геометрия, цвет снят с панорам (tools/blender/walk_plants_bake.py). Рисуются каждый кадр поверх готовой улицы и качаются на ветру.
import * as T from 'three';
const VS = `in vec4 tint;out vec3 col;uniform float time,wind;
void main(){vec4 p=modelMatrix*vec4(position,1.);vec3 o=modelMatrix[3].xyz;float h=max(p.y-o.y,0.),b=wind*h*h*.75/(.35+h);
p.x+=b*(sin(time*1.3+o.x*1.1+o.z)+.45*sin(time*2.9+p.x*5.+p.y*3.));p.z+=b*.7*(sin(time*1.7+o.z*1.6+o.x)+.4*sin(time*3.4+p.z*6.));col=tint.rgb;gl_Position=projectionMatrix*viewMatrix*p;}`;
export function plants(scene) {
  const group = new T.Group(), mat = new T.ShaderMaterial({ glslVersion: T.GLSL3, side: T.DoubleSide, uniforms: { time: { value: 0 }, wind: { value: 0 } }, vertexShader: VS, fragmentShader: 'precision highp float;in vec3 col;out vec4 o;void main(){o=vec4(col,1.);}' });
  scene.add(group); let job = 0;
  const clear = () => { for (const m of group.children) m.geometry.dispose(); group.clear(); };
  async function set(q, on) {
    const me = ++job; clear(); if (!on) return; const r = await fetch(q + 'plants.bin.gz').catch(() => null); if (!r?.ok || !globalThis.DecompressionStream) return;
    const b = await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(); if (me !== job) return;
    const n = new DataView(b).getUint32(4, true), h = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 8, n))), at = 8 + n, K = {};
    for (const [k, d] of Object.entries(h.kinds)) K[k] = { pos: new T.BufferAttribute(new Float32Array(b, at + d.v, d.n * 3), 3), ix: new T.BufferAttribute(new Uint32Array(b, at + d.i, d.ni), 1), n: d.n };
    for (const i of h.items) { const k = K[i.k], g = new T.BufferGeometry(); g.setAttribute('position', k.pos); g.setAttribute('tint', new T.BufferAttribute(new Uint8Array(b, at + i.c, k.n * 4), 4, true)); g.setIndex(k.ix); k.ball ??= (g.computeBoundingSphere(), g.boundingSphere.radius *= 1.1, g.boundingSphere); g.boundingSphere = k.ball;
      const m = new T.Mesh(g, mat); m.matrixAutoUpdate = false; m.matrix.fromArray(i.m); m.matrixWorldNeedsUpdate = true; group.add(m); }
  }
  return { group, set, tick(time, wind) { mat.uniforms.time.value = time; mat.uniforms.wind.value = wind; } };
}
