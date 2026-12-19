#!/usr/bin/env python3
"""Split an episode's frames into matrix segments; emit GitHub Actions output.
Usage: plan.py <episode> <segments>  ->  matrix={"include":[...]} on stdout
"""
import json, pathlib, sys

episode, n = sys.argv[1], max(1, int(sys.argv[2]))
meta = json.loads(pathlib.Path(f'episodes/{episode}/episode.json').read_text())
total = int(meta['totalFrames'])
n = min(n, total)
bounds = [round(i * total / n) for i in range(n + 1)]
include = [{'seg': i, 'from': bounds[i], 'to': bounds[i + 1]} for i in range(n)]
print('matrix=' + json.dumps({'include': include}))
print(f'total_frames={total}')
