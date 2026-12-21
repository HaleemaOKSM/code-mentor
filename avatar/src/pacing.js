// Small bounded stage movement during long spoken explanations. No timer
// survives a state change; update runs on the same clock as the mixer.
export function createPacer(){
 let phase='waiting', elapsed=0, wait=5, x=0, yaw=0, target=.48, origin=0, startYaw=0;
 const smooth=t=>t*t*(3-2*t);
 function stop(){phase='waiting';elapsed=0;wait=5;return {x,yaw,walking:false};}
 function reset(){x=0;yaw=0;target=.48;return stop();}
 function update(dt,enabled){
  if(!enabled){stop();yaw*=Math.exp(-dt*12);return {x,yaw,walking:false};}
  elapsed+=dt;
  if(phase==='waiting'){
   yaw*=Math.exp(-dt*10);
   if(elapsed>=wait){origin=x;target=x>.1?-.48:.48;startYaw=yaw;phase='turn';elapsed=0;}
  }else if(phase==='turn'){
   const d=Math.sign(target-origin);yaw=startYaw+(d*Math.PI/2-startYaw)*smooth(Math.min(1,elapsed/.35));
   if(elapsed>=.35){phase='walk';elapsed=0;}
  }else if(phase==='walk'){
   const duration=Math.max(.7,Math.abs(target-origin)/.62);
   x=origin+(target-origin)*Math.min(1,elapsed/duration);
   if(elapsed>=duration){phase='return';elapsed=0;startYaw=yaw;}
  }else if(phase==='return'){
   yaw=startYaw*(1-smooth(Math.min(1,elapsed/.4)));
   if(elapsed>=.4){yaw=0;phase='waiting';elapsed=0;wait=10;}
  }
  return {x,yaw,walking:phase==='walk'};
 }
 return {update,reset,stop};
}
