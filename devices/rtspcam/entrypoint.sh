#!/bin/sh
set -e

# 1) RTSP server (anonymous publish/read, mediamtx default config)
/opt/mediamtx/mediamtx /opt/mediamtx/mediamtx.yml &
sleep 2

# 2) publish a continuous low-res test feed to the camera channel
ffmpeg -nostdin -loglevel error -re \
  -f lavfi -i "testsrc=size=320x240:rate=5" \
  -vf "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='LAB-CAM ch01 %{localtime}':x=6:y=6:fontsize=12:fontcolor=white:box=1:boxcolor=black@0.5" \
  -c:v libx264 -preset ultrafast -tune zerolatency -pix_fmt yuv420p -g 10 \
  -f rtsp rtsp://127.0.0.1:8554/cam/ch01 &

# 3) web admin in the foreground (keeps the container alive)
exec python /app/app.py
