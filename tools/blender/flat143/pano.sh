# pano.sh [от до] — снять панорамы партиями, почистить, удалить тяжёлые EXR. Готовые точки пропускает.
S="$LOCALAPPDATA/Temp/claude/a53113075618bc64/8d8e6510-dfd2-400e-86f3-b0a13d0ea987/scratchpad"; F="$(cygpath -m "$S/f143")"; export PYTHONIOENCODING=utf-8 WB=5200; mkdir -p "$F/kv"
I="$(cygpath -m "$PWD")/assets-inbox/polyhaven_ext"; L="C:/Users/USER/Documents/Kalit Blender/live"; R="powershell -NoProfile -ExecutionPolicy Bypass -File tools/blender/run.ps1"
n=$(python -c "import json;print(len(json.load(open('$F/nd.json'))))"); a=${1:-0}; b=${2:-$n}
for ((s=a; s<b; s+=8)); do
  J=$(python -c "
import json,os
N=json.load(open('$F/nd.json'));print(';'.join('pano,%s,%s,%s,0|5120x2560|44|$F/kv/%02d.exr'%(*N[i],i) for i in range($s,min($s+8,$b)) if not os.path.exists('$F/kv/%02d_d.png'%i)))")
  [ -z "$J" ] && continue
  $R tools/blender/kalit_render.py "$F/pano.log" "blend=$F/flat.blend" "hdr=$L/sky_2k.hdr" "back=$I/buikslotermeerplein_8k.hdr" rot=170 sky=4.5 sun=20 sun_dir=16,300 spots=9 led=20 ev=1.3 wb=5200 raw=1 zmap=1 noise=.05 persist=1 "jobs=$J" >/dev/null
  f=$(ls "$F"/kv/*.exr | grep -v _z | paste -sd';'); grep -a "^RENDER" "$F/pano.log" | awk '{printf "%s ",$(NF-1)}'
  bash "$S/ap/dn.sh" kvd "$f" 1.3 | grep -a rror; bash "$S/ap/dn.sh" kvz "$f" 0 depth16=1 | grep -a rror
  python -c "
import glob,os
for p in glob.glob('$F/kv/*.exr'):
    q=p.replace('_z.exr','.exr')[:-4]
    if os.path.exists(q+'.png') and os.path.exists(q+'_d.png'): os.remove(p)"
  echo "$(date +%H:%M) готово $(ls "$F"/kv/*_d.png | wc -l) из $n"
done
