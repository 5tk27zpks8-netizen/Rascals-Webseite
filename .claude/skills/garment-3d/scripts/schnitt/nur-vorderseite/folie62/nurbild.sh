# nur neue Browserbilder (Modell unverändert)
. ./env.sh; V=$S/viewer/t_$KEY/g; (cd $S/viewer; NUR=$KEY OUT=$V/rascals-3d-ansicht.html python3 -I bau.py 1.11 0.62); cp $S/viewer/shot.js $V/; (cd $V; DSF=2 node shot.js $KEY 0,1,2,4,6); mkdir -p $1; for i in 0 1 2 4 6; do cp $V/w-$KEY-$i.png $1/browser-gross-$i.png; done; cp katalog-vorn.png $1/katalog.png; python3 -I ueb.py $1
