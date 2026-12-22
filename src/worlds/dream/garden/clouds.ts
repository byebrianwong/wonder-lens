import * as THREE from 'three';
import { haloTexture, moonTexture } from './textures';

/*
 * The huge moon over the treetop, and `worldLight`, which finds the world's sky dome and sun in the scene so a
 * scene's sky can follow the lighting. The clouds on the sky are in nightSky.ts, and the sea of cloud round the
 * crown is the engine's volumetric cloud layer (engine/Atmosphere.ts), placed by `CLOUD_SEA` in layout.ts.
 */

export interface WorldLight {
  sky: { topColor: { value: THREE.Color }; midColor: { value: THREE.Color }; bottomColor: { value: THREE.Color }; sunDir: { value: THREE.Vector3 }; sunColor: { value: THREE.Color }; moonDir?: { value: THREE.Vector3 } } | null;
  sun: THREE.DirectionalLight | null;
  fog: THREE.FogExp2 | null;
}

/** The world's sky dome uniforms (found by their names), its sun and its fog. */
export function worldLight(scene: THREE.Scene): WorldLight {
  let sky: WorldLight['sky'] = null, sun: THREE.DirectionalLight | null = null;
  for (const o of scene.children) {
    const m = (o as THREE.Mesh).material as THREE.ShaderMaterial | undefined;
    if (m && (m as THREE.ShaderMaterial).uniforms?.starAmount && m.uniforms.midColor) sky = m.uniforms as unknown as WorldLight['sky'];
    if ((o as THREE.DirectionalLight).isDirectionalLight) sun = o as THREE.DirectionalLight;
  }
  return { sky, sun, fog: scene.fog instanceof THREE.FogExp2 ? scene.fog : null };
}

/**
 * A huge moon: a painted disc with a soft halo, kept far away in the moon's direction so it never gets
 * nearer. It is drawn behind everything near and in front of the sky; `opacity` fades it.
 */
export function buildMoon(radiusDeg: number) {
  const group = new THREE.Group();
  const D = 1100;
  const size = 2 * D * Math.tan(THREE.MathUtils.degToRad(radiusDeg));
  const discMat = new THREE.MeshBasicMaterial({ map: moonTexture(), color: new THREE.Color(1.16, 1.14, 1.06), transparent: true, depthWrite: false, fog: false });
  const haloMat = new THREE.MeshBasicMaterial({ map: haloTexture(), color: new THREE.Color(0.2, 0.25, 0.37), transparent: true, depthWrite: false, fog: false, blending: THREE.AdditiveBlending });
  const disc = new THREE.Mesh(new THREE.PlaneGeometry(size, size), discMat);
  const halo = new THREE.Mesh(new THREE.PlaneGeometry(size * 4.2, size * 4.2), haloMat);
  halo.position.z = -1;
  group.add(halo, disc);
  group.renderOrder = -900;
  disc.renderOrder = -899; halo.renderOrder = -900;
  const dir = new THREE.Vector3();
  return {
    group,
    set opacity(v: number) { discMat.opacity = v; haloMat.opacity = v * 0.8; group.visible = v > 0.005; },
    /** place it from the camera along the moon's direction */
    update(camPos: THREE.Vector3, moonDir: THREE.Vector3) {
      dir.copy(moonDir).normalize();
      group.position.copy(camPos).addScaledVector(dir, D);
      group.lookAt(camPos);
    },
  };
}
