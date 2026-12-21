import * as THREE from 'three';
import {createStudents} from './students.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

// Original, procedural 3D room. No external backgrounds or furniture assets.
export function createClassroom(scene) {
  const room = new THREE.Group();
  room.name = 'Programming classroom';
  scene.add(room);
  let seed=8342;
  const rand=()=>{seed=(seed*1664525+1013904223)>>>0;return seed/4294967296;};
  const material=(color,roughness=.75,metalness=0)=>new THREE.MeshStandardMaterial({color,roughness,metalness});
  const wall=material(0xd6d5cb,.97), accent=material(0x334343,.86);
  const trim=material(0x282c2a,.72), metal=material(0x323b3b,.48,.5);
  const cream=material(0xd4d2c9,.8), dark=material(0x172021,.68);
  const fabric=material(0x455a56,.94), paper=material(0xdcd6bf,.88);
  function canvasTexture(w,h,draw) {
    const c=document.createElement('canvas');c.width=w;c.height=h;
    draw(c.getContext('2d'),w,h);
    const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;
    return t;
  }
  const woodTex=canvasTexture(1024,1024,(ctx,w,h)=>{
    ctx.fillStyle='#ae8860';ctx.fillRect(0,0,w,h);
    for(let i=0;i<1650;i++){
      let y=rand()*h,alpha=.018+rand()*.12;
      ctx.strokeStyle=rand()>.45?'rgba(75,42,18,'+alpha+')':'rgba(243,217,165,'+alpha+')';
      ctx.lineWidth=.35+rand()*2;ctx.beginPath();ctx.moveTo(0,y);
      for(let x=0;x<=w;x+=24)ctx.lineTo(x,y+Math.sin(x*.008+i)*3+Math.sin(x*.021+i*.3)*1.8);
      ctx.stroke();
    }
  });
  const wood=new THREE.MeshStandardMaterial({map:woodTex,roughness:.56,color:0xd6cbb9});
  const floorTex=canvasTexture(1024,1024,(ctx,w,h)=>{
    const colors=['#927b62','#a28c73','#8e7860','#ab957a','#968068','#a99074','#a58e73'];
    for(let j=0;j<8;j++){
      let y=j*128;
      for(let k=-1;k<3;k++){
        let x=k*520+(j%3)*163;
        ctx.fillStyle=colors[Math.floor(rand()*colors.length)];ctx.fillRect(x,y,520,128);
        for(let i=0;i<115;i++){
          ctx.strokeStyle=rand()>.5?'rgba(60,40,22,.16)':'rgba(255,236,202,.10)';
          let yy=y+rand()*128;
          ctx.beginPath();ctx.moveTo(x,yy);ctx.lineTo(x+520,yy+rand()*3-1.5);ctx.stroke();
        }
        ctx.strokeStyle='#645442';ctx.lineWidth=2;ctx.strokeRect(x,y,520,128);
      }
    }
  });
  floorTex.wrapS=floorTex.wrapT=THREE.RepeatWrapping;floorTex.repeat.set(3,3);
  const floorMat=new THREE.MeshStandardMaterial({map:floorTex,roughness:.82});
  function box(name,x,y,z,w,h,d,mat,round=0) {
    const geo=round?new RoundedBoxGeometry(w,h,d,2,Math.min(round,w/3,h/3,d/3)):new THREE.BoxGeometry(w,h,d);
    const o=new THREE.Mesh(geo,mat);o.name=name;o.position.set(x,y,z);
    o.castShadow=true;o.receiveShadow=true;room.add(o);return o;
  }
  function cylinder(name,x,y,z,rTop,rBottom,h,mat) {
    const o=new THREE.Mesh(new THREE.CylinderGeometry(rTop,rBottom,h,28),mat);
    o.name=name;o.position.set(x,y,z);o.castShadow=true;o.receiveShadow=true;room.add(o);return o;
  }
  function screen(name,x,y,z,w,h,texture) {
    box(name+' housing',x,y,z,w+.045,h+.045,.055,dark,.012);
    const screen=new THREE.Mesh(new THREE.PlaneGeometry(w,h),new THREE.MeshBasicMaterial({map:texture,toneMapped:false}));
    screen.name=name;screen.position.set(x,y,z+.029);room.add(screen);
  }
  const floor=new THREE.Mesh(new THREE.PlaneGeometry(12,12),floorMat);
  floor.name='Oak plank floor';floor.rotation.x=-Math.PI/2;floor.position.set(0,0,1);floor.receiveShadow=true;room.add(floor);
  box('Back plaster wall',0,1.65,-2.55,7.2,3.3,.15,wall);
  box('Left wall',-3.55,1.65,1.05,.15,3.3,7.4,wall);
  box('Right wall',3.55,1.65,1.05,.15,3.3,7.4,wall);
  box('Back baseboard',0,.055,-2.455,7,.11,.035,trim);
  box('Left baseboard',-3.46,.055,-.02,.035,.11,5,trim);
  box('Right baseboard',3.46,.055,-.02,.035,.11,5,trim);
  // Warm oak panel accents and slim architectural battens behind screen.
  box('Teaching wall',1.23,1.65,-2.445,3.85,3.3,.04,accent);
  for(let i=0;i<9;i++)box('Oak wall batten',-3.11+i*.102,1.65,-2.425,.043,3.28,.045,wood);
  // Daylight window with original skyline and faint reflection texture.
  const daylight=canvasTexture(768,512,(c,w,h)=>{
    const g=c.createLinearGradient(0,0,0,h);g.addColorStop(0,'#b4c8d3');g.addColorStop(.63,'#e5e9e8');g.addColorStop(1,'#c7d0c8');c.fillStyle=g;c.fillRect(0,0,w,h);
    for(let i=0;i<15;i++){let x=i*57-18;let bh=26+rand()*90;c.fillStyle=i%2?'#9aa8a7':'#a9b4b5';c.fillRect(x,h-bh,39+rand()*26,bh);}
    c.fillStyle='rgba(255,255,255,.18)';c.fillRect(0,0,w,10);
  });
  box('Window recess',-1.78,2.03,-2.44,1.91,1.34,.045,dark);
  const glass=new THREE.Mesh(new THREE.PlaneGeometry(1.82,1.24),new THREE.MeshBasicMaterial({map:daylight,toneMapped:false}));
  glass.position.set(-1.78,2.03,-2.405);room.add(glass);
  for(const x of [-2.72,-1.78,-.84])box('Window vertical frame',x,2.03,-2.375,.055,1.34,.05,trim);
  for(const y of [1.38,2.03,2.68])box('Window horizontal frame',-1.78,y,-2.375,1.94,.055,.05,trim);
  box('Window sill',-1.78,1.35,-2.31,1.98,.055,.24,wood);
  // Programming display, authored content as a procedural canvas texture.
  const boardTexture=canvasTexture(1280,800,(c,w,h)=>{
    c.fillStyle='#12232a';c.fillRect(0,0,w,h);
    c.fillStyle='#20373e';c.fillRect(0,0,w,88);
    c.font='600 31px sans-serif';c.fillStyle='#b7d5cb';c.fillText('PYTHON  /  FUNCTIONS',42,55);
    const lines=[
      ['#8ba9b0','# A function makes code reusable'],
      ['#9db6ee','def greet(name):'],
      ['#e4cd91','    return f"Hello, {name}!"'],
      ['#89aeb2',''],
      ['#dce6e4','message = greet("Student")'],
      ['#9cd2b8','print(message)'],
      ['#89aeb2',''],
      ['#88b2ac','> Hello, Student!']
    ];
    c.font='34px monospace';
    lines.forEach(([color,text],i)=>{const y=158+i*70;c.fillStyle='#4a646c';c.fillText(String(i+1).padStart(2,'0'),35,y);c.fillStyle=color;c.fillText(text,112,y);});
  });
  screen('Programming display',1.05,1.91,-2.365,2.05,1.28,boardTexture);
  box('Display ledge',1.05,1.22,-2.29,2.2,.055,.19,wood,.008);
  box('Under-screen light',1.05,1.17,-2.365,1.85,.023,.025,new THREE.MeshBasicMaterial({color:0xd7b88d}));
  // Workstation left: detailed desk, screen, keyboard, mouse and chair.
  const deskX=-1.61,deskZ=-1.35;
  box('Oak desk top',deskX,.755,deskZ,1.50,.060,.66,wood,.017);
  for(const x of [-2.24,-.98])for(const z of [-1.60,-1.10])
    box('Desk steel leg',x,.36,z,.042,.72,.042,metal,.004);
  box('Desk cross brace',deskX,.2,-1.62,1.27,.035,.035,metal);
  const monitorTexture=canvasTexture(800,480,(c,w,h)=>{
    c.fillStyle='#151f27';c.fillRect(0,0,w,h);c.fillStyle='#25343f';c.fillRect(0,0,176,h);c.fillRect(176,0,624,38);
    c.fillStyle='#cbd7db';c.font='22px monospace';c.fillText('main.py',201,27);
    c.font='20px monospace';['EXPLORER','  mentor','   main.py','   utils.py','   README.md'].forEach((v,i)=>c.fillText(v,14,65+i*36));
    const palette=['#85c5a8','#95b4e0','#deb890','#d2dce0'];
    for(let i=0;i<11;i++){c.fillStyle='#557383';c.fillText(String(i+1),194,78+i*32);c.fillStyle=palette[i%4];c.fillRect(235+(i%3)*22,60+i*32,60+rand()*270,5);}
  });
  screen('Desk monitor',deskX,.755+.31,deskZ-.18,.60,.36,monitorTexture);
  box('Monitor neck',deskX,.83,deskZ-.17,.055,.14,.045,metal,.006);
  box('Monitor base',deskX,.795,deskZ-.17,.24,.025,.14,dark,.01);
  box('Keyboard',deskX,.801,deskZ+.14,.43,.025,.135,dark,.008);
  for(let i=0;i<13;i++)for(let j=0;j<4;j++)
    box('Keyboard key',deskX-.185+i*.0295,.817,deskZ+.091+j*.028,.022,.006,.020,cream,.002);
  box('Mouse',deskX+.37,.805,deskZ+.15,.082,.038,.11,dark,.014);
  box('Notebook',deskX-.50,.801,deskZ+.12,.18,.026,.23,material(0x596f69),.004);
  box('Notebook pages',deskX-.50,.816,deskZ+.12,.17,.012,.21,paper);
  // chair is tucked under the desk so it cannot intersect the avatar.
  const chairX=-1.85,chairZ=-.78;
  box('Chair seat',chairX,.45,chairZ,.42,.09,.43,fabric,.048);
  box('Chair back',chairX,.79,chairZ+.19,.42,.44,.07,fabric,.045);
  cylinder('Chair stem',chairX,.25,chairZ,.034,.034,.35,metal);
  for(let i=0;i<5;i++){const a=i*Math.PI*2/5;const leg=box('Chair spoke',chairX+Math.sin(a)*.105,.06,chairZ+Math.cos(a)*.105,.035,.035,.25,metal);leg.rotation.y=a;cylinder('Caster',chairX+Math.sin(a)*.22,.043,chairZ+Math.cos(a)*.22,.04,.04,.035,dark);}
  // Open shelving at right, with individual books and ceramic plant.
  const shelfX=2.70,shelfZ=-1.91;
  for(const x of [shelfX-.46,shelfX+.46])box('Shelf side',x,.94,shelfZ,.045,1.88,.40,wood);
  for(const y of [.08,.59,1.11,1.64,1.86])box('Shelf board',shelfX,y,shelfZ,.96,.045,.40,wood);
  const colors=[0x536e76,0xe2ceac,0xa15d48,0x35474e,0x8d9980];
  for(let j=0;j<3;j++){
    let x=shelfX-.37;
    for(let i=0;i<6;i++){
      const w=.058+rand()*.055,h=.27+rand()*.12;
      box('Book spine',x+w/2,[.102,.612,1.132][j]+h/2,shelfZ+.035,w,h,.21,material(colors[(i+j)%colors.length]),.003);
      x+=w+.016;
    }
  }
  function plant(x,y,z,size){
    const pot=material(0xc4b6a1,.7);cylinder('Ceramic planter',x,y+size*.15,z,size*.23,size*.17,size*.30,pot);
    cylinder('Soil',x,y+size*.304,z,size*.18,size*.18,.012,material(0x312d25));
    const greens=[0x375c45,0x527145,0x6d8755,0x456f50].map(c=>material(c,.65));
    for(let i=0;i<13;i++){
      const a=i*2.39996,spread=size*(.12+rand()*.27),rise=size*(.29+rand()*.42);
      const leaf=new THREE.Mesh(new THREE.SphereGeometry(1,12,8),greens[i%4]);leaf.scale.set(size*.085,size*.23,size*.026);
      leaf.position.set(x+Math.cos(a)*spread,y+size*.30+rise,z+Math.sin(a)*spread);
      leaf.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),new THREE.Vector3(Math.cos(a)*.9,.9,Math.sin(a)*.9).normalize());
      leaf.castShadow=true;room.add(leaf);
    }
  }
  plant(-2.91,0,-1.82,.75);
  plant(shelfX,1.89,shelfZ,.39);
  // Ceiling-mounted pendant visible above the desk, without a ceiling blocking light.
  box('Pendant stem',-1.6,2.85,-1.25,.025,.61,.025,metal);
  const shade=cylinder('Pendant shade',-1.6,2.53,-1.25,.105,.29,.16,trim);
  cylinder('Lamp diffuser',-1.6,2.447,-1.25,.245,.245,.012,new THREE.MeshBasicMaterial({color:0xffe6b9}));
  const students=createStudents(room,wood);
  room.userData.updateStudents=students.update;
  return room;
}
