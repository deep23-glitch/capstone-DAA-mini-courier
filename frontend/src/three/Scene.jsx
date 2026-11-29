import React, {useRef, useMemo} from 'react';
import {Canvas, useFrame} from '@react-three/fiber';
import {RoundedBox, Line, Float, OrbitControls, Stars} from '@react-three/drei';
import * as THREE from 'three';

function Van(){
 const group=useRef(); useFrame((s)=>{if(group.current) group.current.position.y=0.12+Math.sin(s.clock.elapsedTime*1.3)*0.04});
 return <group ref={group} rotation={[0,-0.55,0]} position={[0,.12,0]} scale={1.35}>
  <RoundedBox args={[2.2,.9,1.03]} radius={.13} position={[-.24,.85,0]}><meshStandardMaterial color="#dceaff" metalness={.35} roughness={.27}/></RoundedBox>
  <RoundedBox args={[.92,.65,1.02]} radius={.13} position={[1.11,.68,0]}><meshStandardMaterial color="#d5e5fa" metalness={.3} roughness={.3}/></RoundedBox>
  <RoundedBox args={[.75,.42,.98]} radius={.08} position={[.99,1.17,0]}><meshStandardMaterial color="#d7e8fc" metalness={.2} roughness={.3}/></RoundedBox>
  <mesh position={[1.385,1.19,0]} rotation={[0,0,-.14]}><boxGeometry args={[.025,.32,.82]}/><meshStandardMaterial color="#193c56" metalness={.7} roughness={.15}/></mesh>
  <mesh position={[1.03,1.18,.502]}><boxGeometry args={[.52,.28,.015]}/><meshStandardMaterial color="#16435a" metalness={.65} roughness={.2}/></mesh>
  <mesh position={[-.25,.9,.522]}><boxGeometry args={[1.5,.045,.012]}/><meshBasicMaterial color="#36dafa"/></mesh>
  <mesh position={[-.35,1.15,.53]}><boxGeometry args={[.52,.2,.014]}/><meshBasicMaterial color="#073e5a"/></mesh>
  {[[-.85,.32,.55],[-.85,.32,-.55],[1.03,.32,.55],[1.03,.32,-.55]].map((p,i)=><group position={p} key={i}><mesh rotation={[Math.PI/2,0,0]}><cylinderGeometry args={[.27,.27,.16,24]}/><meshStandardMaterial color="#101923" roughness={.7}/></mesh><mesh rotation={[Math.PI/2,0,0]} position={[0,0,.09]}><cylinderGeometry args={[.12,.12,.17,20]}/><meshStandardMaterial color="#7995ad" metalness={.8} roughness={.2}/></mesh></group>)}
  {[.34,-.34].map((z,i)=><mesh key={i} position={[1.58,.68,z]}><boxGeometry args={[.03,.12,.2]}/><meshBasicMaterial color="#a3f5ff"/></mesh>)}
 </group>
}
function Box({position,scale=1}){return <Float speed={1.4} floatIntensity={.35} rotationIntensity={.1}><group position={position} scale={scale}><RoundedBox args={[.65,.62,.65]} radius={.05}><meshStandardMaterial color="#9b79e8" metalness={.25} roughness={.4}/></RoundedBox><mesh position={[0,0,.33]}><boxGeometry args={[.11,.62,.01]}/><meshStandardMaterial color="#decfff"/></mesh><mesh position={[0,.315,0]}><boxGeometry args={[.11,.01,.65]}/><meshStandardMaterial color="#decfff"/></mesh></group></Float>}
function Pin({position,color='#37e1ff'}){return <Float speed={1.8} floatIntensity={.3}><group position={position}><mesh><octahedronGeometry args={[.18,0]}/><meshStandardMaterial color={color} emissive={color} emissiveIntensity={1.4}/></mesh><mesh position={[0,-.35,0]}><cylinderGeometry args={[.013,.013,.5,8]}/><meshBasicMaterial color={color}/></mesh></group></Float>}
function MovingLight({points}){ const ref=useRef(); const curve=useMemo(()=>new THREE.CatmullRomCurve3(points.map(p=>new THREE.Vector3(...p)),false,"catmullrom",0),[points]); useFrame(({clock})=>{if(ref.current) ref.current.position.copy(curve.getPoint((clock.elapsedTime*.045)%1))}); return <mesh ref={ref}><sphereGeometry args={[.09,12,12]}/><meshBasicMaterial color="#c9ffff"/></mesh> }
function World(){
 const pts=useMemo(()=>[[-5,.04,2.2],[-3.7,.04,2.2],[-3.1,.04,1.25],[-1.8,.04,1.25],[-1,.04,0],[.3,.04,0],[1.3,.04,-1.1],[3,.04,-1.1],[3.7,.04,-2.1],[5,.04,-2.1]],[]);
 return <><color attach="background" args={['#071726']}/><ambientLight intensity={1.1}/><directionalLight position={[3,8,5]} intensity={2.2}/><pointLight color="#06d8f9" position={[-3,3,3]} intensity={15}/><pointLight color="#7757ff" position={[3,2,-3]} intensity={15}/><Stars radius={50} depth={30} count={250} factor={2} fade speed={.5}/><gridHelper args={[30,30,'#1d647a','#15384d']} position={[0,-.02,0]}/><mesh rotation={[-Math.PI/2,0,0]} position={[0,-.04,0]}><planeGeometry args={[30,30]}/><meshStandardMaterial color="#091b2a" transparent opacity={.8}/></mesh><Line points={pts} color="#24d8fb" lineWidth={3}/><Line points={pts.map(([x,y,z])=>[x,y+.01,z])} color="#8df5ff" lineWidth={1}/><MovingLight points={pts}/><Van/><Box position={[-3,1.6,-1]} scale={.8}/><Box position={[2.9,1.5,1.4]} scale={.65}/><Pin position={[-3.1,1,1.25]}/><Pin position={[3.7,1,-2.1]} color="#a38bff"/><OrbitControls enableZoom={false} enablePan={false} autoRotate autoRotateSpeed={.25} minPolarAngle={.7} maxPolarAngle={1.25}/></>
}
export default function Scene(){return <Canvas dpr={[1,1.5]} camera={{position:[6,5,8],fov:42}} gl={{antialias:true,alpha:false}}><World/></Canvas>}
