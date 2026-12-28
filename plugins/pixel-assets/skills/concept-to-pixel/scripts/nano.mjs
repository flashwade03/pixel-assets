// 시안을 주문한다(나노바나나). 돈이 드니 먼저 허락받는다
// node nano.mjs <pro|3|모델 이름> <저장할 이름> <주문 글 파일> [--ref 그림]… [--ar 1:1] [--size 1K]
// 열쇠는 환경 변수 GEMINI_API_KEY에서 읽는다. 없으면 나가는 길목(프록시)이 붙여 준다고 보고 그냥 보낸다
import fs from 'fs';
const A = process.argv.slice(2), take = k => { const v = []; for (let i; (i = A.indexOf(k)) >= 0;) v.push(A.splice(i, 2)[1]); return v; };
const refs = take('--ref'), ar = take('--ar')[0], size = take('--size')[0], [who, out, pf] = A, M = { pro: 'gemini-3-pro-image', 3: 'gemini-nano-banana-3' }, WON = { 'gemini-3-pro-image': 0.134, 'gemini-nano-banana-3': 0.0336 };
const model = M[who] || who, BASE = process.env.NANO_BASE || 'https://generativelanguage.googleapis.com', mime = b => (b[0] === 0x89 ? 'image/png' : b[0] === 0xff ? 'image/jpeg' : 'image/webp');
const parts = [{ text: fs.readFileSync(pf, 'utf8') }, ...refs.map(f => { const b = fs.readFileSync(f); return { inlineData: { mimeType: mime(b), data: b.toString('base64') } }; })];
const cfg = { responseModalities: ['TEXT', 'IMAGE'] }; if (ar || size) cfg.imageConfig = { ...(ar ? { aspectRatio: ar } : {}), ...(size ? { imageSize: size } : {}) };
const t0 = Date.now(), r = await fetch(`${BASE}/v1beta/models/${model}:generateContent`, { method: 'POST', headers: { 'content-type': 'application/json', ...(process.env.GEMINI_API_KEY ? { 'x-goog-api-key': process.env.GEMINI_API_KEY } : {}) }, body: JSON.stringify({ contents: [{ role: 'user', parts }], generationConfig: cfg }), signal: AbortSignal.timeout(100000) });
const s = await r.text(), sec = ((Date.now() - t0) / 1000).toFixed(1) + '초'; let j; try { j = JSON.parse(s); } catch (e) { console.log(model, r.status, sec, s.slice(0, 400)); process.exit(1); }
if (!r.ok) { console.log(model, r.status, sec, (j.error && j.error.message || s).slice(0, 400)); process.exit(1); }
// 생각하는 동안 그린 밑그림(thought)은 버리고 마지막 답만 쓴다
const P = (j.candidates || []).flatMap(c => (c.content && c.content.parts) || []).filter(p => !p.thought); let n = 0;
for (const p of P) { const d = p.inlineData || p.inline_data; if (d) { const b = Buffer.from(d.data, 'base64'), m = mime(b), f = out + (n ? '_' + n : '') + '.' + { 'image/png': 'png', 'image/jpeg': 'jpg', 'image/webp': 'webp' }[m]; fs.writeFileSync(f, b); n++; console.log(model, sec, f, (b.length / 1024 | 0) + 'KB', m === 'image/png' ? (b[25] === 6 || b[25] === 4 ? '투명 칸 있음' : '투명 칸 없음') : ''); } else if (p.text) console.log('글:', p.text.slice(0, 200)); }
if (!n) { console.log('그림이 오지 않았다', JSON.stringify(j).slice(0, 500)); process.exit(1); }
console.log('어림 값', WON[model] ? '$' + (WON[model] * n).toFixed(3) : '모름', JSON.stringify(j.usageMetadata || {}).slice(0, 200));
