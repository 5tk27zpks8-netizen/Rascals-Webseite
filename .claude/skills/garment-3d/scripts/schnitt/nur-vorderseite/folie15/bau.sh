export ORT=1.36 TEE_FLACH=0.45 S=/tmp/claude-0/s/711765397658/scratchpad T=/home/user/Rascals-Webseite/teamshop-3d NAME=oversize-tonintong KEY=oversize
bash fertig.sh $1 && bash pruef.sh $1; python3 -I nah.py $1; cp n.png $1/nah-aufgehellt.png; python3 -I q15.py $1; cp q.png $1/uebersicht.png; echo FERTIG
