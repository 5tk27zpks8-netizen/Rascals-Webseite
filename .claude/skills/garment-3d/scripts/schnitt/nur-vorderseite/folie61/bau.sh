. ./env.sh; unset ANGS GREY PRE
bash fertig.sh $1; cp katalog-hinten.png $1/; python3 -I ueb.py $1; echo FERTIG
