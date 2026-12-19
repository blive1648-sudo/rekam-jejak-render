#!/usr/bin/env python3
"""Render one frame segment of an episode scene to MP4.

Usage: render.py <segment> <frame_from> <frame_to>
Env: HTML (scene path), SCALE (internal render scale, default 1),
     OUTW (output width, default 1080), BITRATE, SEGDIR (default seg),
     CHROMIUM_PATH (optional executable override).
Scene contract: window.ready (Promise), window.renderAt(tSeconds) drawing to
canvas#c (WebGL) plus a second overlay canvas (2D text).
"""
import asyncio, base64, os, pathlib, sys, time
from playwright.async_api import async_playwright

JS = """async ([fa, fb, W, H, BR]) => {
  const { Muxer, ArrayBufferTarget } = window.Mp4Muxer;
  const muxer = new Muxer({ target: new ArrayBufferTarget(),
    video: { codec: 'avc', width: W, height: H, frameRate: 30 },
    fastStart: 'in-memory', firstTimestampBehavior: 'offset' });
  const enc = new VideoEncoder({ output: (ch, meta) => muxer.addVideoChunk(ch, meta),
    error: e => { throw e; } });
  enc.configure({ codec: 'avc1.640028', width: W, height: H, bitrate: BR, framerate: 30 });
  const c = document.getElementById('c');
  const overlay = document.querySelectorAll('canvas')[1];
  const oc = document.createElement('canvas'); oc.width = W; oc.height = H;
  const x = oc.getContext('2d');
  for (let i = fa; i < fb; i++) {
    window.renderAt(i / 30);
    x.imageSmoothingEnabled = true; x.imageSmoothingQuality = 'high';
    x.drawImage(c, 0, 0, W, H);
    if (overlay) x.drawImage(overlay, 0, 0, W, H);
    const f = new VideoFrame(oc, { timestamp: Math.round(i * 1e6 / 30), duration: 33333 });
    enc.encode(f, { keyFrame: (i - fa) % 60 === 0 }); f.close();
    while (enc.encodeQueueSize > 4) await new Promise(r => setTimeout(r, 5));
  }
  await enc.flush(); muxer.finalize();
  const buf = new Uint8Array(muxer.target.buffer);
  let s = ''; const CH = 32768;
  for (let i = 0; i < buf.length; i += CH)
    s += String.fromCharCode.apply(null, buf.subarray(i, i + CH));
  return btoa(s);
}"""

async def main():
    seg, fa, fb = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    segdir = os.environ.get('SEGDIR', 'seg')
    os.makedirs(segdir, exist_ok=True)
    out = f'{segdir}/{seg:02d}.mp4'
    if os.path.exists(out):
        print('skip', out, flush=True); return
    t0 = time.time()
    launch = {'args': ['--no-sandbox', '--ignore-gpu-blocklist',
                       '--use-gl=angle', '--use-angle=swiftshader',
                       '--enable-unsafe-swiftshader', '--allow-file-access-from-files']}
    if os.environ.get('CHROMIUM_PATH'):
        launch['executable_path'] = os.environ['CHROMIUM_PATH']
    async with async_playwright() as p:
        b = await p.chromium.launch(**launch)
        pg = await b.new_page(viewport={'width': 1080, 'height': 1920})
        html = pathlib.Path(os.environ['HTML']).resolve()
        url = html.as_uri() + '?render=1&scale=' + os.environ.get('SCALE', '1')
        await pg.goto(url, timeout=120000)
        await pg.evaluate('window.ready')
        await pg.wait_for_timeout(400)
        muxer = pathlib.Path(__file__).parent.parent / 'node_modules/mp4-muxer/build/mp4-muxer.js'
        await pg.add_script_tag(path=str(muxer))
        W = int(os.environ.get('OUTW', '1080')); H = int(W * 16 / 9)
        BR = int(os.environ.get('BITRATE', '9000000'))
        b64 = await pg.evaluate(JS, [fa, fb, W, H, BR])
        pathlib.Path(out).write_bytes(base64.b64decode(b64))
        print('done', seg, fb - fa, 'frames', round(time.time() - t0), 's',
              os.path.getsize(out), 'bytes', flush=True)
        await b.close()

asyncio.run(main())
