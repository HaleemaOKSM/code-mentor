import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {createPacer} from './pacing.js';
import {createClassroom} from './classroom.js';

const $ = id => document.getElementById(id);
const viewport = $('viewport');
const scene = new THREE.Scene();
scene.background = new THREE.Color(0xa9b2ab);

const renderer = new THREE.WebGLRenderer({antialias:true});
renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.65));
renderer.outputColorSpace=THREE.SRGBColorSpace;
renderer.toneMapping=THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure=1.05;
renderer.shadowMap.enabled=true;
renderer.shadowMap.type=THREE.PCFSoftShadowMap;
viewport.appendChild(renderer.domElement);
const camera=new THREE.PerspectiveCamera(36,1,.025,80);
const controls=new OrbitControls(camera,renderer.domElement);
controls.enableDamping=true; controls.dampingFactor=.09;
controls.maxPolarAngle=Math.PI*.49;
controls.minAzimuthAngle=-.72;controls.maxAzimuthAngle=.72;
controls.minDistance=.25; controls.maxDistance=8.5;
scene.add(new THREE.HemisphereLight(0xe9f7ff,0x8e8272,1.55));
function light(color,intensity,x,y,z){
 const l=new THREE.DirectionalLight(color,intensity); l.position.set(x,y,z); scene.add(l); return l;
}
const key=light(0xffe8d5,2.3,-3,4,3);
key.castShadow=true; key.shadow.mapSize.set(1024,1024);
Object.assign(key.shadow.camera,{left:-5,right:5,top:5,bottom:-5,near:.2,far:14});key.shadow.bias=-.0005;
light(0xd6e5ff,1.0,3,3,2);light(0xf3e4cb,1.15,0,3,-1.8);
const room=createClassroom(scene);


const clock=new THREE.Clock(),loader=new GLTFLoader();
const files = {
    original: 'mentor_female.glb',
    male: 'mentor_male.glb'
};
const cache=new Map();
const buttons = {
    original: $('mentor-original'),
    male: $('mentor-male')
};
let current=null,selected='original',requestId=0,mode='full',state='idle',elapsed=0,allowWalk=false;
const height=1.7;
const labels = {
    original: 'Mentor féminin',
    male: 'Mentor masculin'
};
const presets={idle:['Idle','Idle'],thinking:['Thinking','Thinking'],speaking:['Explaining','TalkingDemo']};
export function view(which=mode){
 mode=which;
 const mobile=window.innerWidth<=760;
 const distance=which==='face'?height*.63:(mobile?5.8:6.15);
 const y=which==='face'?height*.86:(mobile?1.02:1.13);
 const halfH=distance*Math.tan(THREE.MathUtils.degToRad(camera.fov/2));
 const panel=document.querySelector('.chat').getBoundingClientRect();
 const shift=(mobile?0:halfH*camera.aspect*(panel.width+24)/viewport.clientWidth*.72)+(which==='face'?(current?.group.position.x||0):0);
 const vertical=mobile?halfH*.35:0;
 controls.target.set(shift,y-vertical,0);
 camera.position.set(shift,y-vertical+(which==='face'?height*.065:1.38),distance);
 controls.update();
 $('full').classList.toggle('selected',which==='full');$('face').classList.toggle('selected',which==='face');$('face').setAttribute('aria-pressed',String(which==='face'));
}
function resize(){
 const w=viewport.clientWidth,h=viewport.clientHeight;if(!w||!h)return;
 renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();view();
}
new ResizeObserver(resize).observe(viewport);resize();
$('full').onclick=()=>view('full');$('face').onclick=()=>view('face');$('reset-camera').onclick=()=>view('full');

function play(model,name,previous){
 const next=model.actions.get(name);if(!next)return previous;
 if(next===previous)return previous;
 previous?.stop();
 next.reset().setLoop(THREE.LoopRepeat,Infinity).setEffectiveWeight(1).play();
 return next;
}
function playBody(model,name){
 const next=model.actions.get(name);if(!next||next===model.bodyAction)return model.bodyAction;
 const old=model.bodyAction;
 next.reset().setLoop(THREE.LoopRepeat,Infinity).setEffectiveWeight(1).play();
 if(old)next.crossFadeFrom(old,.20,false);
 return next;
}

let gestureName=null,gestureUntil=0;
export function playGesture(name,seconds=3){
 gestureName=name;gestureUntil=performance.now()+seconds*1000;
}

export function avatarState(next,walk=false){
 if(next!==state&&current)current.pacer.stop();
 state=next;allowWalk=walk;
 if(!current)return;
 const [body,face]=presets[next]||presets.idle;
 if(next!=='speaking'||!current.walking) current.bodyAction=playBody(current,'Mentor_'+body);
 if(current.faceAction!==current.actions.get('Face_'+face)){
  current.faceAction?.stop();current.faceAction=null;
  for(const m of current.morphs)for(const i of m.face)m.mesh.morphTargetInfluences[i]=0;
  current.faceAction=play(current,'Face_'+face,null);
 }
 $('avatar-dot').className='ready';$('avatar-state').textContent={idle:'Mentor prêt',thinking:'Réflexion…',speaking:'Explication…'}[next];
}

function prepare(gltf){
 const root=gltf.scene;root.updateMatrixWorld(true);
 const morphs=[];
 root.traverse(o=>{
  if(!o.isMesh)return;
  o.castShadow=true;o.receiveShadow=true;if(o.isSkinnedMesh)o.frustumCulled=false;
  if(o.morphTargetDictionary&&o.morphTargetInfluences){
   const face=new Set(Object.entries(o.morphTargetDictionary).filter(([name])=>/^(viseme_|jaw|eye|mouth|brow|cheek|nose|tongue)/i.test(name)).map(([,i])=>i));
   morphs.push({mesh:o,face,baseline:[...o.morphTargetInfluences]});
  }
 });
 const bounds=new THREE.Box3().setFromObject(root,true),size=bounds.getSize(new THREE.Vector3()),center=bounds.getCenter(new THREE.Vector3());
 if(!Number.isFinite(size.y)||size.y<1e-6)throw new Error('Invalid avatar bounds');
 const group=new THREE.Group();group.name='Mentor model';
 const scale=height/size.y;group.scale.setScalar(scale);
 group.position.set(-center.x*scale,-bounds.min.y*scale+.004,-center.z*scale);
 group.add(root);
 const mixer=new THREE.AnimationMixer(root),actions=new Map();
 for(const clip of gltf.animations)actions.set(clip.name,mixer.clipAction(clip));
 const stage=new THREE.Group();stage.name='Mentor stage';stage.add(group);
 return {group:stage,mixer,actions,morphs,pacer:createPacer(),walking:false,bodyAction:null,faceAction:null};
}
function syncButtons(){
 for(const [key,button] of Object.entries(buttons))button.setAttribute('aria-pressed',String(selected===key));
}
export async function selectMentor(which){
 if(!files[which])return;
 const id=++requestId;
 if(current&&selected===which){$('loading').hidden=true;syncButtons();return;}
 const loading=$('loading');loading.hidden=false;loading.textContent='Chargement : '+labels[which]+'…';
 let model;
 try{
  model=cache.get(which);
  if(!model){
   const gltf=await loader.loadAsync(import.meta.env.BASE_URL+files[which],event=>{
    if(id===requestId&&event.total)loading.textContent='Chargement du mentor '+Math.round(event.loaded/event.total*100)+'%';
   });
   model=prepare(gltf);cache.set(which,model);
  }
  if(id!==requestId)return;
  if(current){current.mixer.stopAllAction();scene.remove(current.group);current.bodyAction=null;current.faceAction=null;current.walking=false;current.pacer.reset();current.group.position.x=0;current.group.rotation.y=0;}
  current=model;selected=which;scene.add(current.group);
  syncButtons();loading.hidden=true;avatarState(state,allowWalk);view();
  // Keep the same conversation, camera and voice state when swapping mentors.
 }catch(error){
  if(id!==requestId)return;
  console.warn('Unable to load',files[which],error);
  loading.hidden=false;
  loading.textContent=labels[which]+' indisponible. Place '+files[which]+' dans public et réessaie.';
  if(!current){$('avatar-dot').className='error';$('avatar-state').textContent='Avatar indisponible';}
  syncButtons();
 }
}
buttons.original.onclick=()=>selectMentor('original');
buttons.male.onclick=()=>selectMentor('male');
selectMentor('original');
function animate(){
 requestAnimationFrame(animate);const dt=Math.min(clock.getDelta(),.1);elapsed+=dt;
 if(current){
  const pointing=performance.now()<gestureUntil;
  const motion=current.pacer.update(dt,!pointing&&state==='speaking'&&allowWalk&&mode==='full'&&current.actions.has('Mentor_Walking'));  current.group.position.x=motion.x;current.group.rotation.y=motion.yaw;
  current.walking=motion.walking;
  if(state==='speaking')current.bodyAction=playBody(current,pointing?gestureName:motion.walking?'Mentor_Walking':'Mentor_Explaining');
    current.mixer.update(dt);
  for(const m of current.morphs)for(let i=0;i<m.baseline.length;i++)if(!m.face.has(i))m.mesh.morphTargetInfluences[i]=m.baseline[i];
 }
 room.userData.updateStudents?.(elapsed);
 controls.update();renderer.render(scene,camera);
}
animate();
