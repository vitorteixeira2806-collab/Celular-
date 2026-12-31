cd "$(dirname "$0")"
ffmpeg -v error -y -i gac-historia-horizontal.mp4 -vf "hqdn3d=2:1.5:4:4,scale=1280:720:flags=lanczos" -c:v libx264 -preset medium -b:v 1500k -maxrate 2600k -bufsize 5200k -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -c:a aac -b:a 128k -movflags +faststart gac-historia-horizontal-whatsapp.mp4; ls -la *.mp4
