// 反応動画から元の曲を引いて、声だけを残す。使い方: node tools/react_voice.mjs 元.f32 反応.f32 出力.f32（deno run --allow-read --allow-write でも同じ）（どちらも 44100Hz・2ch・f32le）
// 後ろに「声の無い所」の始めと終わりの秒を書ける（無ければ 4.6 12.4）。完成版から土台の音を引いて、ナレーションだけを取り出す時にも使える
import fs from 'node:fs';
import process from 'node:process';
const SR = 44100, [fo, fr, out, from = 4.6, to = 12.4] = process.argv.slice(2);
const rd = p => { const b = fs.readFileSync(p); return new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + (b.byteLength & ~7))); };
const O = rd(fo), R = rd(fr), no = O.length >> 1, nr = R.length >> 1;
const mid = (X, n) => { const m = new Float32Array(n); for (let i = 0; i < n; i++) m[i] = (X[2 * i] + X[2 * i + 1]) / 2; return m; };
const mo = mid(O, no), mr = mid(R, nr), A = Math.round(from * SR), B = Math.round(to * SR); // 声の無い所（2つ目の音の秒）
const D = 8, dn = m => { const k = m.length / D | 0, y = new Float32Array(k); for (let i = 0; i < k; i++) { let s = 0; for (let j = 0; j < D; j++) s += m[i * D + j]; y[i] = s / D; } return y; };
const xc = (a, b, s, e, lag) => { let p = 0, x = 0, y = 0; for (let i = s; i < e; i++) { const j = i + lag; if (j < 0 || j >= a.length) continue; p += a[j] * b[i]; x += a[j] * a[j]; y += b[i] * b[i]; } return p / Math.sqrt(x * y + 1e-20); };
const lo = dn(mo), lr = dn(mr); let best = [-2, 0];
for (let l = -Math.round(1.5 * SR / D); l <= 1.5 * SR / D; l++) { const c = xc(lo, lr, A / D | 0, B / D | 0, l); if (c > best[0]) best = [c, l]; }
let fine = [-2, 0]; for (let l = best[1] * D - 16; l <= best[1] * D + 16; l++) { const c = xc(mo, mr, A, B, l); if (c > fine[0]) fine = [c, l]; }
const L = fine[1]; console.log(`曲のずれ：元 = 反応 + ${(L / SR).toFixed(4)}秒（似ぐあい ${fine[0].toFixed(4)}）`);
let dr = ''; for (let t = 0; t < Math.floor(nr / SR); t++) { let b = [-2, 0]; for (let l = L - 40; l <= L + 40; l++) { const c = xc(mo, mr, t * SR, Math.min(nr, (t + 1) * SR), l); if (c > b[0]) b = [c, l]; } dr += ` ${t}s:${b[1] - L}/${b[0].toFixed(3)}`; } console.log('1秒ごとのずれ/似ぐあい' + dr);
// 長さ65の小さなフィルターを、声の無い所で合わせて引く
const T = 65, H = 32, res = new Float32Array(R.length);
const solve = (M, v) => { const n = v.length; for (let i = 0; i < n; i++) { let p = i; for (let r = i + 1; r < n; r++) if (Math.abs(M[r][i]) > Math.abs(M[p][i])) p = r; [M[i], M[p]] = [M[p], M[i]]; [v[i], v[p]] = [v[p], v[i]]; for (let r = i + 1; r < n; r++) { const f = M[r][i] / M[i][i]; if (!f) continue; for (let c = i; c < n; c++) M[r][c] -= f * M[i][c]; v[r] -= f * v[i]; } } const x = new Float64Array(n); for (let i = n - 1; i >= 0; i--) { let s = v[i]; for (let c = i + 1; c < n; c++) s -= M[i][c] * x[c]; x[i] = s / M[i][i]; } return x; };
for (let ch = 0; ch < 2; ch++) {
  const g = i => { const j = i + L; return j >= 0 && j < no ? O[2 * j + ch] : 0; };
  const ac = new Float64Array(T), cc = new Float64Array(T);
  for (let i = A; i < B; i++) { const y = R[2 * i + ch], x0 = g(i); for (let k = 0; k < T; k++) { ac[k] += x0 * g(i - k); cc[k] += y * g(i - (k - H)); } }
  const M = Array.from({ length: T }, (_, r) => Float64Array.from({ length: T }, (_, c) => ac[Math.abs(r - c)] + (r === c ? ac[0] * 1e-6 : 0)));
  const w = solve(M, Float64Array.from(cc));
  for (let i = 0; i < nr; i++) { let s = 0; for (let k = 0; k < T; k++) s += w[k] * g(i - (k - H)); res[2 * i + ch] = R[2 * i + ch] - s; }
}
fs.writeFileSync(out, Buffer.from(res.buffer));
const db = (X, a, b, f) => { let s = 0; for (let i = a; i < b; i++) { const v = f(X, i); s += v * v; } return 10 * Math.log10(s / (b - a) + 1e-12); };
const M_ = (X, i) => (X[2 * i] + X[2 * i + 1]) / 2, S_ = (X, i) => (X[2 * i] - X[2 * i + 1]) / 2;
console.log(`声の無い所：反応 ${db(R, A, B, M_).toFixed(1)}dB → 引いた残り ${db(res, A, B, M_).toFixed(1)}dB`);
let s1 = ''; const h = Math.round(.05 * SR);
for (let i = 0; i + h <= nr; i += h) { const m = db(res, i, i + h, M_); if (m > -45) s1 += ` ${(i / SR).toFixed(2)}:${m.toFixed(0)}/${(db(res, i, i + h, S_) - m).toFixed(0)}`; }
console.log('残りが大きい所（秒:大きさdB/左右の差dB）' + s1);
