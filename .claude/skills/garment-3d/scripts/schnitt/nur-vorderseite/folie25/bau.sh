. ./env.sh; unset ANGS GREY PRE
python3 form.py > form.log 2>&1; bash fertig.sh $1;  python3 -I ueb.py $1; echo FERTIG
