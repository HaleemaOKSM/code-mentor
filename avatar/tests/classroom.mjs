import assert from 'node:assert/strict';
import * as THREE from 'three';
import {createClassroom} from '../src/classroom.js';
// Validate geometry and scene construction without requiring a GPU/DOM.
const noOp=()=>{};
const ctx={fillRect:noOp,strokeRect:noOp,beginPath:noOp,moveTo:noOp,lineTo:noOp,stroke:noOp,fillText:noOp,createLinearGradient:()=>({addColorStop:noOp})};
globalThis.document={createElement:()=>({width:0,height:0,getContext:()=>ctx})};
const scene=new THREE.Scene();
const room=createClassroom(scene);
assert.equal(room.parent,scene);
const counts={meshes:0,vertices:0};
room.traverse(o=>{if(o.isMesh){counts.meshes++;counts.vertices+=o.geometry.attributes.position.count;assert.ok(Number.isFinite(o.position.x));}});
for(const name of ['Oak plank floor','Back plaster wall','Programming display','Desk monitor','Oak desk top'])assert.ok(room.getObjectByName(name),name);
assert.ok(counts.meshes>100);
for(let i=1;i<=4;i++){assert.ok(room.getObjectByName('Student desk '+i));assert.ok(room.getObjectByName('Student chair seat '+i));assert.ok(room.getObjectByName('Seated student '+i));}
assert.equal(room.getObjectByName('Student seating').children.length,4);
console.log('PASS: original classroom geometry constructed:',counts);
