. ./env.sh; unset ANGS GREY PRE
python3 textur.py > tex.log; python3 kragen_tex.py; bash fertig.sh $1;  python3 -I ueb.py $1; python3 vgl.py $1; echo FERTIG
