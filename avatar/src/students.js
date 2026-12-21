import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';

// Original seated characters and furniture, no downloaded character assets.
export function createStudents(room, wood) {
 const classGroup=new THREE.Group(); classGroup.name='Student seating';room.add(classGroup);
 const mat=(color,roughness=.84,metalness=0)=>new THREE.MeshStandardMaterial({color,roughness,metalness});
 const metal=mat(0x354044,.5,.5), chair=mat(0x42595c), laptop=mat(0x28333b,.45,.35), paper=mat(0xeee5ce);
 const sphere=new THREE.SphereGeometry(1,20,14);
 function mesh(parent,name,geo,material,x,y,z){
  const o=new THREE.Mesh(geo,material);o.name=name;o.position.set(x,y,z);
  o.castShadow=true;o.receiveShadow=true;parent.add(o);return o;
 }
 function box(p,n,x,y,z,w,h,d,m,r=.012){
  return mesh(p,n,new RoundedBoxGeometry(w,h,d,2,Math.min(r,w/3,h/3,d/3)),m,x,y,z);
 }
 function oval(p,n,x,y,z,sx,sy,sz,m){
  const o=mesh(p,n,sphere,m,x,y,z);o.scale.set(sx,sy,sz);return o;
 }
 function limb(p,n,a,b,r1,r2,m){
  const v=new THREE.Vector3(...a),w=new THREE.Vector3(...b),delta=w.clone().sub(v),mid=v.clone().add(w).multiplyScalar(.5);
  const o=mesh(p,n,new THREE.CylinderGeometry(r2,r1,delta.length(),14),m,mid.x,mid.y,mid.z);
  o.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),delta.normalize());return o;
 }
 const designs=[
  {x:-1.22,z:1.43,shirt:0x51677e,skin:0xb67d56,hair:0x342720,pants:0x333b46,style:'short'},
  {x:1.22,z:1.43,shirt:0x9c684e,skin:0xe1b391,hair:0x493126,pants:0x3b4244,style:'bun'},
  {x:-1.22,z:2.60,shirt:0x687c60,skin:0xe2b992,hair:0x302721,pants:0x2d3441,style:'long'},
  {x:1.22,z:2.60,shirt:0x82738d,skin:0x8d5c3c,hair:0x231c19,pants:0x383a46,style:'short'},
 ];
 const heads=[];
 designs.forEach((d,i)=>{
  const station=new THREE.Group();station.name='Student station '+(i+1);station.position.set(d.x,0,d.z);classGroup.add(station);
  // Desks are closer to the teacher (negative Z); chairs face the board.
  box(station,'Student desk '+(i+1),0,.76,-.53,1.07,.055,.56,wood,.018);
  for(const x of [-.46,.46])for(const z of [-.75,-.31])box(station,'Desk leg',x,.365,z,.032,.73,.032,metal,.004);
  box(station,'Desk modesty panel',0,.57,-.77,.9,.24,.025,wood);
  box(station,'Student chair seat '+(i+1),0,.445,.04,.46,.065,.43,chair,.04);
  box(station,'Student chair back',0,.78,.24,.44,.37,.065,chair,.035);
  for(const x of [-.18,.18])for(const z of [-.13,.18])box(station,'Chair leg',x,.22,z,.024,.44,.024,metal,.004);
  box(station,'Chair back post',-.17,.62,.245,.025,.33,.025,metal);
  box(station,'Chair back post',.17,.62,.245,.025,.33,.025,metal);
  // Laptop base + angled screen, facing the seated learner.
  box(station,'Laptop keyboard',.04,.797,-.5,.33,.022,.24,laptop);
  const screen=box(station,'Laptop display',.04,.912,-.615,.33,.225,.018,laptop);
  screen.rotation.x=-.18;
  const display=box(station,'Laptop screen',.04,.912,-.601,.303,.199,.005,mat(0x233c4a,.6));
  display.rotation.x=-.18;
  for(let j=0;j<5;j++)box(station,'Code line',-.045+(j%2)*.027,.958-j*.023,-.59+j*.004,.12-(j%3)*.018,.005,.002,mat(j%2?0x8cbfc7:0xd9ce99));
  box(station,'Notebook',-.36,.796,-.46,.18,.018,.23,paper,.004);
  box(station,'Pen',-.36,.81,-.44,.012,.01,.16,metal,.003);
  const skin=mat(d.skin,.72),hair=mat(d.hair),shirt=mat(d.shirt),pants=mat(d.pants),shoe=mat(0x303234);
  const student=new THREE.Group();student.name='Seated student '+(i+1);station.add(student);
  oval(student,'Seated hips',0,.55,.04,.185,.13,.14,pants);
  oval(student,'Shirt torso',0,.82,-.015,.20,.28,.13,shirt);
  oval(student,'Upper back',0,.99,-.018,.225,.12,.115,shirt);
  // Legs bend naturally at the knee underneath the desk.
  for(const s of [-1,1]){
   const hip=[s*.105,.55,.02],knee=[s*.115,.48,-.34],ankle=[s*.12,.12,-.36];
   limb(student,'Thigh',hip,knee,.086,.069,pants);
   oval(student,'Knee',...knee,.07,.071,.07,pants);
   limb(student,'Lower leg',knee,ankle,.067,.044,pants);
   oval(student,'Shoe',s*.12,.07,-.41,.065,.055,.115,shoe);
   const shoulder=[s*.19,1.0,-.015],elbow=[s*.24,.80,-.20],wrist=[s*.12,.82,-.43];
   oval(student,'Shoulder',...shoulder,.074,.09,.076,shirt);
   limb(student,'Sleeve',shoulder,elbow,.066,.052,shirt);
   oval(student,'Elbow',...elbow,.052,.055,.052,shirt);
   limb(student,'Forearm',elbow,wrist,.05,.032,skin);
   oval(student,'Hand',s*.12,.82,-.46,.041,.021,.062,skin);
  }
  limb(student,'Neck',[0,1.015,-.035],[0,1.14,-.055],.054,.052,skin);
  const head=new THREE.Group();head.name='Student head';head.position.set(0,1.16,-.067);student.add(head);heads.push(head);
  oval(head,'Head',0,.10,0,.104,.142,.105,skin);
  oval(head,'Jaw',0,.036,-.025,.087,.074,.084,skin);
  for(const s of [-1,1]){
   oval(head,'Ear',s*.10,.085,.002,.021,.036,.023,skin);
   oval(head,'Eye',s*.041,.116,-.094,.017,.011,.009,mat(0x54453c));
  }
  oval(head,'Nose',0,.088,-.103,.023,.029,.026,skin);
  oval(head,'Hair cap',0,.153,.026,.109,.11,.105,hair);
  oval(head,'Back hair',0,.077,.065,.102,.11,.062,hair);
  if(d.style==='bun') oval(head,'Hair bun',0,.16,.12,.064,.06,.055,hair);
  if(d.style==='long') oval(head,'Long hair',0,-.005,.071,.105,.19,.06,hair);
 });
 return {group:classGroup,update(t){
  heads.forEach((h,i)=>{h.rotation.y=Math.sin(t*.47+i*1.9)*.035;h.rotation.x=Math.sin(t*.6+i)*.025;});
 }};
}
