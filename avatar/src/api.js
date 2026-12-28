// const SYSTEM = 'You are a friendly human-like AI programming mentor. Help beginners and engineering students understand programming. Answer in the same language as the learner, clearly and concisely. Explain the reasoning and use short examples with fenced code blocks when helpful. Do not claim you ran code or accessed tools unless you actually did. Keep verbal explanations easy to listen to.';
// async function request(path, options={}) {
//   const response=await fetch('/ollama/api/'+path,options);
//   if(!response.ok){let message='Ollama returned HTTP '+response.status;try{const data=await response.json();if(data.error)message=data.error;}catch{}throw new Error(message);}
//   return response.json();
// }
// export async function models(){const data=await request('tags');return (data.models||[]).map(m=>m.name).filter(Boolean);}
// export async function answer(model,history,signal){
//   const data=await request('chat',{method:'POST',headers:{'Content-Type':'application/json'},signal,
//     body:JSON.stringify({model,stream:false,messages:[{role:'system',content:SYSTEM},...history],options:{temperature:.4,num_predict:420}})});
//   const output=data.message?.content?.trim();if(!output)throw new Error('The model returned an empty answer. Try again.');return output;
// }
// export function speechText(text){return text.replace(/```[\s\S]*?```/g,' The code example is displayed in the chat. ').replace(/\[([^\]]+)\]\([^)]+\)/g,'$1').replace(/[#*_~`]/g,'').trim();}
// export function speechChunks(text){const result=[];let rest=speechText(text);while(rest.length>200){let cut=rest.lastIndexOf(' ',200);if(cut<30)cut=200;result.push(rest.slice(0,cut));rest=rest.slice(cut).trim();}if(rest)result.push(rest);return result;}
