set -e; cd /tmp/claude-0/s/180113839707/scratchpad/gac/v2
n=$(ls frames/*.jpg | wc -l); [ "$n" = 3510 ] || { echo "faltam quadros: $n/3510"; exit 1; }
V="scale=out_color_matrix=bt709:out_range=tv,format=yuv420p"; C="-colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv"
ffmpeg -v error -y -framerate 30 -start_number 0 -i frames/%05d.jpg -i ../audio/mix2.wav -t 117 -vf "$V" -c:v libx264 -preset medium -crf 19 -maxrate 9M -bufsize 18M -profile:v high $C -c:a aac -b:a 256k -movflags +faststart -map 0:v -map 1:a gac-historia-vertical.mp4
ls -la gac-historia-vertical.mp4; ffprobe -v error -show_entries stream=codec_name,width,height,nb_frames,duration -of csv gac-historia-vertical.mp4
