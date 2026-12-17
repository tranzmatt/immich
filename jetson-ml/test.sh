#!/bin/sh
set -eu
url=http://192.168.50.120:3003
curl -fsS --retry 15 --retry-connrefused --retry-delay 2 "$url/ping"
curl -fsS --max-time 300 -F 'entries={"clip":{"textual":{"modelName":"ViT-B-32__openai"}}}' -F 'text=a mountain lake' "$url/predict" | python3 -c 'import json,sys; data=json.load(sys.stdin); print(str(data)[:120]); assert "clip" in data'
# Test with a solid-color PPM so no library photos are needed.
python3 -c 'import sys; sys.stdout.buffer.write(b"P6\n320 240\n255\n"+bytes([35,90,120])*320*240)' | curl -fsS --max-time 300 -F 'entries={"clip":{"visual":{"modelName":"ViT-B-32__openai"}},"facial-recognition":{"detection":{"modelName":"buffalo_l"}}}' -F 'image=@-;filename=test.ppm' "$url/predict" | python3 -c 'import json,sys; data=json.load(sys.stdin); print(list(data)); assert "clip" in data and "facial-recognition" in data'
