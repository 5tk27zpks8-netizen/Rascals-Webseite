// Drehung in 5-Grad-Schritten am Ärmel prüfen (springt der Abschluss?)
const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:500,height:500}});await p.goto('file://'+process.cwd()+'/rascals-3d-ansicht.html#noaa');await p.waitForTimeout(7000);
await p.mouse.move(400,250);await p.mouse.down();for(let i=0;i<8;i++){await p.mouse.move(400-(i+1)*22,250);await p.waitForTimeout(1800);await p.screenshot({path:`dreh-${i}.png`})}await p.mouse.up();await b.close()})()
