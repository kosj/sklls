// 테스트용 가짜 손 인식(직접 작성): 가짜 카메라 화면 왼쪽 위 픽셀에 칠한 '손가락 펴짐 정도'(0~1)를 읽어
// 그만큼 접힌/펴진 자세 사이를 보간한 손 관절 좌표를 돌려준다. 손가락이 실제처럼 서서히 움직이는 전환을 흉내낸다.
//   x=0~3 검지, 4~7 중지, 8~11 약지, 12~15 새끼 (빨강 채널 = 펴짐 정도), x=40~47 자홍 = 카메라 프레임 표시
// 실제 MediaPipe처럼 인식기를 만들 때마다 전역 ModuleFactory(wasm 로더가 만든다)를 쓰고 지운다.
// 그래서 워커가 로더를 한 번만 실행해 두면 두 번째 인식기(GPU→CPU 전환, 모델 바꾸기)에서 'ModuleFactory not set.'으로 실패한다.
const COST_MS = __COST__;
const LOADER = 'data:text/javascript,' + encodeURIComponent('var ModuleFactory = async () => ({});');
export const FilesetResolver = { forVisionTasks: async () => ({ wasmLoaderPath: LOADER, wasmBinaryPath: '' }) };
const BASES = [[-3, 9], [-1, 10], [1, 9.6], [3, 8.5]];
function hand3d(e) {
  const pts = Array.from({ length: 21 }, () => ({ x: 0, y: 0, z: 0 }));
  pts[1] = { x: -3, y: 2, z: 0 }; pts[2] = { x: -4.5, y: 4, z: 0 }; pts[3] = { x: -5.5, y: 6, z: 0 }; pts[4] = { x: -6, y: 8, z: 0 };
  const L = (a, b, k) => ({ x: a.x + (b.x - a.x) * k, y: a.y + (b.y - a.y) * k, z: a.z + (b.z - a.z) * k });
  [[5, 6, 7, 8], [9, 10, 11, 12], [13, 14, 15, 16], [17, 18, 19, 20]].forEach(([m, p, d, t], i) => {
    const [bx, by] = BASES[i]; pts[m] = { x: bx, y: by, z: 0 };
    const F = { p: { x: bx, y: by + 2.5, z: -3 }, d: { x: bx, y: by + 0.5, z: -4.5 }, t: { x: bx, y: by - 2, z: -3 } };
    const E = { p: { x: bx * 1.15, y: by + 4, z: 0 }, d: { x: bx * 1.25, y: by + 6.5, z: 0 }, t: { x: bx * 1.3, y: by + 8.5, z: 0 } };
    pts[p] = L(F.p, E.p, e[i]); pts[d] = L(F.d, E.d, e[i]); pts[t] = L(F.t, E.t, e[i]);
  });
  return pts;
}
let oc = null, ox = null;
function read(src) {
  if (!oc) { oc = new OffscreenCanvas(48, 4); ox = oc.getContext('2d', { willReadFrequently: true }); }
  ox.clearRect(0, 0, 48, 4); ox.drawImage(src, 0, 0, 48, 4, 0, 0, 48, 4);
  const d = ox.getImageData(0, 0, 48, 4).data, px = (x) => [d[(48 + x) * 4], d[(48 + x) * 4 + 1], d[(48 + x) * 4 + 2]];
  const m = px(44);
  let ts = 0; [25, 29, 33, 37].forEach((x, i) => { ts += Math.round((px(x)[1] - 2) / 4) << (6 * i); });
  return { marker: m[0] > 200 && m[1] < 60 && m[2] > 200, e: [1, 5, 9, 13].map((x) => px(x)[0] / 255), present: px(20)[1] > 200, ts };
}
export class HandLandmarker {
  static async createFromOptions(fs, o) {
    // 로더 주소가 남아 있으면 라이브러리가 스스로 로더를 다시 불러온다(실제: importScripts 또는 script 태그)
    if (fs && fs.wasmLoaderPath && !self.ModuleFactory) self.ModuleFactory = async () => ({});
    if (!self.ModuleFactory) throw new Error('ModuleFactory not set.');
    await self.ModuleFactory({});
    self.ModuleFactory = self.Module = undefined;
    const h = new HandLandmarker(); h.o = { ...o }; return h;
  }
  async setOptions(o) { Object.assign(this.o, o); }
  close() {}
  detectForVideo(src) {
    const t0 = performance.now(); while (performance.now() - t0 < COST_MS) {}
    const out = { landmarks: [], worldLandmarks: [] };
    const w = src.videoWidth || src.width, h = src.videoHeight || src.height, aspect = w / h;
    const c = read(src);
    const e = c.marker ? (c.present ? c.e : null) : [1, 1, 1, 1];
    if (!e) return out;
    const w3 = hand3d(e);
    out.worldLandmarks.push(w3);
    const lm = w3.map((p) => ({ x: 0.5 + (p.x * 0.012) / aspect, y: 0.45 - p.y * 0.012 + 0.108, z: p.z * 0.012 }));
    lm[4] = { x: 1 - c.ts, y: 0.5, z: 0 }; // 시험용: 엄지 끝 x에 그 프레임을 칠한 시각을 숨겨 둔다(엄지는 분류에 안 쓴다)
    out.landmarks.push(lm);
    return out;
  }
}
