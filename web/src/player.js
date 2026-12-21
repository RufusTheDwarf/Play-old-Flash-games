// SPDX-License-Identifier: GPL-3.0-or-later
let runtime;
function engine(){
  if(!runtime) runtime=new Promise((resolve,reject)=>{
    window.RufflePlayer=window.RufflePlayer||{};
    window.RufflePlayer.config={polyfills:false,allowScriptAccess:false,allowNetworking:"internal",openUrlMode:"deny",publicPath:"/ruffle/"};
    const script=document.createElement("script");script.src="/ruffle/ruffle.js";
    script.onload=()=>resolve(window.RufflePlayer.newest());script.onerror=()=>{script.remove();runtime=null;reject(Error("Ruffle unavailable"));};document.head.append(script);
  });
  return runtime;
}
export async function play(stage,bytes,name,quality){
  const source=await engine();
  if(!stage.isConnected)return false;
  const element=source.createPlayer();
  stage.replaceChildren(element);
  try {await element.ruffle().load({data:bytes,swfFileName:name,allowScriptAccess:false,allowNetworking:"internal",openUrlMode:"deny",quality,autoplay:"on"});}
  catch(e){element.remove();throw e;}
  if(!stage.isConnected){element.remove();return false;}
  element.focus({preventScroll:true});return element.ruffle();
}
